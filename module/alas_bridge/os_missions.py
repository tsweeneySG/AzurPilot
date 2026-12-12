"""Operation Siren daily handshake via the Sweeney bridge.

Pick / accept / submit / goto use WorldProxy GAME verbs instead of
MISSION_CHECKOUT and ZONE_* template scans. Screenshot path stays the caller
fallback when this returns None.
"""
from __future__ import annotations

import time
from typing import Optional

from module.alas_bridge.actions import (
    bridge_enabled,
    get_os_missions,
    msgbox_from_heartbeat,
    msgbox_yes,
    os_accept_daily,
    os_from_heartbeat,
    os_goto_task,
    os_goto_zone,
    os_submit_tasks,
    os_zone_maps,
)

TASK_SIREN = 5
TASK_MONTHLY = 7
STATE_ONGOING = 1
STATE_FINISHED = 2
OS_MAP_TYPES = ('task_chapter', 'complete_chapter', 'base_chapter')
# ALAS DIC_OS_MAP ports are 0-7; world_chapter_colormask / GetEntrance ports are 1-8.
_ALAS_PORT_MAX = 7
_GAME_PORT_MAX = 8


def alas_zone_to_game_entrance(zone_id) -> int:
    """ALAS 港口 ID (NY=0) 转为游戏 atlas entrance ID (NY=1)。战斗海域不变。"""
    zid = int(zone_id)
    if 0 <= zid <= _ALAS_PORT_MAX:
        return zid + 1
    return zid


def game_entrance_to_alas_zone(zone_id) -> int:
    """游戏 atlas entrance ID (NY=1) 转为 ALAS 港口 ID (NY=0)。战斗海域不变。"""
    zid = int(zone_id)
    if 1 <= zid <= _GAME_PORT_MAX:
        return zid - 1
    return zid


def is_siren(task: dict) -> bool:
    return bool(task.get('siren') or task.get('type') == TASK_SIREN)


def is_monthly(task: dict) -> bool:
    return bool(task.get('monthly') or task.get('type') == TASK_MONTHLY)


def is_archive(task: dict) -> bool:
    if task.get('archive') or task.get('collection'):
        return True
    kind = str(task.get('map_kind') or task.get('map_type') or '').lower()
    return 'archive' in kind


def pick_submit_ids(doing, skip_monthly: bool = True) -> list:
    ids = []
    for task in doing or []:
        if not isinstance(task, dict):
            continue
        if int(task.get('state') or 0) != STATE_FINISHED:
            continue
        if skip_monthly and is_monthly(task):
            continue
        tid = task.get('id')
        if tid is not None:
            ids.append(int(tid))
    return ids


def _entrance_set(skip_entrances) -> set:
    out = set()
    for item in skip_entrances or ():
        try:
            out.add(int(item))
        except (TypeError, ValueError):
            continue
    return out


def pick_next_goto(doing, skip_siren: bool = False, skip_monthly: bool = True,
                   skip_entrances=None):
    skip = _entrance_set(skip_entrances)
    ranked = []
    for task in doing or []:
        if not isinstance(task, dict):
            continue
        if int(task.get('state') or 0) != STATE_ONGOING:
            continue
        if skip_monthly and is_monthly(task):
            continue
        if skip_siren and is_siren(task):
            continue
        if not (task.get('following_entrance') or task.get('following_area')):
            continue
        entrance = task.get('following_entrance')
        if entrance is not None:
            try:
                if int(entrance) in skip:
                    continue
            except (TypeError, ValueError):
                pass
        ranked.append(task)
    if not ranked:
        return None
    ranked.sort(key=lambda t: (
        int(t.get('type') or 0),
        -int(t.get('priority') or 0),
        int(t.get('id') or 0),
    ))
    return ranked[0]


def _confirm_os_msgbox(config) -> bool:
    snap = msgbox_from_heartbeat(config, max_age=3.0)
    if not isinstance(snap, dict) or not snap.get('showing') or not snap.get('has_yes'):
        return False
    return msgbox_yes(config)


def wait_os_arrival(config, zone_id=None, timeout: float = 25.0,
                    require_in_map: bool = False) -> Optional[dict]:
    """Poll heartbeat until in-zone map, globe pin, or timeout."""
    deadline = time.time() + max(1.0, float(timeout))
    last = None
    while time.time() < deadline:
        _confirm_os_msgbox(config)
        last = os_from_heartbeat(config, max_age=3.0)
        if isinstance(last, dict):
            if last.get('in_map'):
                if zone_id is None:
                    return last
                got = last.get('zone_id')
                if got is None or int(got) == int(zone_id):
                    return last
            if (not require_in_map
                    and last.get('ui') in ('globe', 'overview')
                    and last.get('pinned')):
                return last
        time.sleep(0.4)
    return last if isinstance(last, dict) else None


ALAS_TYPE_TO_MAP = {
    'SAFE': 'complete_chapter',
    'DANGEROUS': 'base_chapter',
    'OBSCURE': 'teasure_chapter',
    'ABYSSAL': 'teasure_chapter',
    'STRONGHOLD': 'sairen_chapter',
    'ARCHIVE': 'task_chapter',
}


def map_types_for_alas(types) -> list:
    """Map ALAS globe types (SAFE/DANGEROUS/...) to World.ReplacementMapType."""
    if types is None:
        seq = ()
    elif isinstance(types, str):
        seq = (types,)
    else:
        seq = tuple(types)
    out = []
    seen = set()
    for item in seq:
        kind = ALAS_TYPE_TO_MAP.get(str(item).upper())
        if kind and kind not in seen:
            seen.add(kind)
            out.append(kind)
    if 'base_chapter' not in seen:
        out.append('base_chapter')
    return out


def peek_os_zone_has_safe(config, zone_id, *, alas_ids: bool = True) -> Optional[bool]:
    """
    True when the entrance already has a secured map (complete_chapter).

    Returns:
        True/False from the bridge.
        None: bridge off, or the running mod has no os_zone_maps verb.
    """
    if not bridge_enabled(config):
        return None
    zid = int(zone_id)
    game_id = alas_zone_to_game_entrance(zid) if alas_ids else zid
    result = os_zone_maps(config, game_id)
    if not isinstance(result, dict) or 'has_safe' not in result:
        return None
    return bool(result.get('has_safe'))


def _raise_os_ap_short(result):
    """
    桥接确认行动力不够进入海域。抛出后调用方不要再点星图。

    Raises:
        ActionPointLimit: 当前行动力低于进入消耗，且药剂不够补。
    """
    from module.logger import logger
    from module.os_handler.action_point import ActionPointLimit

    def _as_int(value):
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    current = _as_int(result.get('current') if isinstance(result, dict) else None)
    cost = _as_int(result.get('cost') if isinstance(result, dict) else None)
    logger.info(
        f'[大世界-行动点] 桥接行动力不足 current={current} cost={cost}，不回退星图点击'
    )
    raise ActionPointLimit(current=current, total=current, cost=cost)


def run_os_globe_goto(
        config, zone_id, types=None, timeout: float = 25.0, *,
        alas_ids: bool = True) -> Optional[bool]:
    """
    Transport to zone_id via OpTransport.

    行动力不够时桥接先用药剂。仍然不够则抛 ActionPointLimit，不回退截图点击。

    Args:
        alas_ids: True if zone_id is an ALAS DIC_OS_MAP id (NY=0).
            Heartbeat / following_entrance ids are game atlas ids (NY=1).

    Returns:
        True: arrived in-map at zone_id.
        False: already there.
        None: bridge off/miss — caller keeps globe clicks.

    Raises:
        ActionPointLimit: 药剂不够支付进入消耗。
    """
    if not bridge_enabled(config):
        return None
    from module.logger import logger
    zid = int(zone_id)
    game_id = alas_zone_to_game_entrance(zid) if alas_ids else zid
    prefer = map_types_for_alas(types)
    scene_tries = 0
    ap_tries = 0
    while True:
        result = os_goto_zone(config, game_id, map_types=prefer)
        if result is None:
            return None
        if result.get('pending_scene'):
            scene_tries += 1
            if scene_tries > 2:
                return None
            time.sleep(2.0)
            continue
        if result.get('pending_ap'):
            ap_tries += 1
            if ap_tries > 6:
                _raise_os_ap_short(result)
            logger.info(
                f"[大世界-行动点] 桥接使用行动力药剂 item={result.get('used_item')} "
                f"x{result.get('used_count')}，等待结算后再进入"
            )
            time.sleep(1.5)
            continue
        if result.get('ap_short'):
            _raise_os_ap_short(result)
        break
    already = bool(result.get('already_active'))
    # GetInMap flips true at SetInMap start; still wait for map chrome.
    # Heartbeat zone_id is the game atlas id.
    state = wait_os_arrival(
        config, zone_id=game_id, timeout=timeout, require_in_map=True)
    if not isinstance(state, dict) or not state.get('in_map'):
        return None
    got = state.get('zone_id')
    if got is not None and int(got) != int(game_id):
        return None
    return False if already else True


def _task_id_set(tasks) -> set:
    ids = set()
    for task in tasks or []:
        if not isinstance(task, dict):
            continue
        try:
            ids.add(int(task.get('id')))
        except (TypeError, ValueError):
            continue
    return ids


def _id_list(value) -> list:
    ids = []
    for item in value or []:
        try:
            ids.append(int(item))
        except (TypeError, ValueError):
            continue
    return ids


def has_unroutable_ongoing(doing, skip_siren: bool = False, skip_monthly: bool = True) -> bool:
    """进行中、且桥接没有目标海域/区域可跳转的任务。"""
    for task in doing or []:
        if not isinstance(task, dict):
            continue
        try:
            state = int(task.get('state') or 0)
        except (TypeError, ValueError):
            continue
        if state != STATE_ONGOING:
            continue
        if skip_monthly and is_monthly(task):
            continue
        if skip_siren and is_siren(task):
            continue
        if task.get('following_entrance') or task.get('following_area'):
            continue
        return True
    return False


def _wait_daily_in_doing(config, sent, timeout: float = 8.0) -> bool:
    """
    WORLD_TRIGGER_DAILY_TASK 发出后要等 33416 才进 doing。
    不等的话，空看板账号的下一次握手会当成「没有任务」并拖到次日。
    """
    from module.logger import logger

    want = set(sent)
    deadline = time.time() + max(0.0, float(timeout))
    while True:
        snap = get_os_missions(config)
        if isinstance(snap, dict) and snap.get('loaded') is not False:
            landed = want & _task_id_set(snap.get('doing'))
            if landed:
                logger.info(
                    f'[大世界处理-任务] 每日任务已进入进行中: {sorted(landed)}'
                )
                return True
        if time.time() >= deadline:
            logger.info(f'[大世界处理-任务] 每日接取未进入进行中 sent={sorted(want)}')
            return False
        time.sleep(0.4)


def run_os_accept_daily(config, skip_siren: bool = False, timeout: float = 8.0) -> Optional[bool]:
    """
    Accept daily OS missions without the overview UI.

    The game accept is a network command. This waits until at least one sent
    id is in the doing list before reporting success.

    Returns:
        True: accepted (now visible as ongoing) or nothing left to send.
        False: task cap (same as screenshot 'cannot accept more').
        None: bridge off/miss, or the accept never showed up in doing.
            Caller keeps the screenshot path.
    """
    if not bridge_enabled(config):
        return None
    from module.logger import logger
    sent = []
    for _ in range(4):
        result = os_accept_daily(config, skip_siren=skip_siren)
        if result is None:
            return None
        if result.get('pending_refresh'):
            time.sleep(1.2)
            continue
        if result.get('reason') == 'limit':
            return False
        sent = _id_list(result.get('sent'))
        break
    else:
        return True
    if not sent:
        logger.info('[大世界处理-任务] 每日接取没有可发送的任务')
        return True
    logger.info(f'[大世界处理-任务] 每日接取已发送 {sent}，等待进入进行中')
    if _wait_daily_in_doing(config, sent, timeout=timeout):
        return True
    return None


def run_os_mission_handshake(config, skip_siren: bool = False, timeout: float = 10.0,
                             goto: bool = True, skip_entrances=None):
    """
    Submit finished missions and jump to the next daily zone.

    Arrival is in-zone map only. Globe + pinned is not enough for AutoSearch.

    Returns:
        'pinned_at_mission_zone' | 'already_at_mission_zone' |
        'pinned_at_archive_zone' | False (no more tasks).
        None if the bridge cannot complete the handshake, or an ongoing
        mission has no entrance to jump to (caller uses the mission list).
    """
    if not bridge_enabled(config):
        return None
    snap = get_os_missions(config)
    if not isinstance(snap, dict) or snap.get('loaded') is False:
        return None
    submit_ids = pick_submit_ids(snap.get('doing'))
    if submit_ids:
        os_submit_tasks(config, ids=submit_ids)
        time.sleep(0.8)
        snap = get_os_missions(config) or snap
    if not goto:
        return False
    nxt = pick_next_goto(
        snap.get('doing'), skip_siren=skip_siren, skip_entrances=skip_entrances)
    if nxt is None:
        # 已接取但没有 following_entrance 的任务（常见于刚刷出的简单委托）
        # 不能当成「没有任务」。交给截图点任务列表。
        if has_unroutable_ongoing(snap.get('doing'), skip_siren=skip_siren):
            from module.logger import logger
            logger.info('[大世界处理-任务] 有进行中任务但没有目标海域，回退截图')
            return None
        return False
    jumped = os_goto_task(config, task_id=int(nxt['id']), skip_siren=skip_siren)
    if jumped is None:
        return None
    if jumped.get('pending_scene'):
        time.sleep(2.0)
        jumped = os_goto_task(config, task_id=int(nxt['id']), skip_siren=skip_siren)
        if jumped is None:
            return None
    zone_id = nxt.get('following_entrance') or jumped.get('following_entrance')
    state = wait_os_arrival(
        config, zone_id=zone_id, timeout=timeout, require_in_map=True)
    if not isinstance(state, dict):
        state = {}
    need_transport = not state.get('in_map')
    if zone_id is not None and state.get('in_map'):
        got = state.get('zone_id')
        if got is None or int(got) != int(zone_id):
            need_transport = True
    if need_transport and zone_id is not None:
        transported = os_goto_zone(config, int(zone_id), map_types=list(OS_MAP_TYPES))
        if transported is None and not jumped.get('already_in_zone'):
            return None
        time.sleep(0.6)
        state = wait_os_arrival(
            config, zone_id=zone_id, timeout=timeout, require_in_map=True) or state
    if not state.get('in_map'):
        extra = list(skip_entrances or [])
        if zone_id is not None:
            try:
                zid = int(zone_id)
            except (TypeError, ValueError):
                return False
            if zid not in extra:
                extra.append(zid)
                return run_os_mission_handshake(
                    config, skip_siren=skip_siren, timeout=timeout, goto=True,
                    skip_entrances=extra)
        return False
    if zone_id is not None:
        got = state.get('zone_id')
        if got is not None and int(got) != int(zone_id):
            extra = list(skip_entrances or [])
            try:
                extra.append(int(zone_id))
            except (TypeError, ValueError):
                return False
            return run_os_mission_handshake(
                config, skip_siren=skip_siren, timeout=timeout, goto=True,
                skip_entrances=extra)
    if is_archive(nxt) or jumped.get('archive'):
        return 'pinned_at_archive_zone'
    if jumped.get('already_in_zone'):
        return 'already_at_mission_zone'
    return 'pinned_at_mission_zone'
