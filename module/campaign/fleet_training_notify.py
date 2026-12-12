"""普通智能换船的培养、已确认换船通知，复用全局通知渠道。"""

from functools import wraps

import yaml

from module.logger import logger
from module.base.async_executor import async_executor
from module.notify import handle_notify, notify_webui
from module.notify.push_text import onepush_uses_english
from module.runtime.fleet_training import goals, identity, ships, state

# 中文标题到 OnePush 英文标题。启动器仍用调用方传入的中文。
TITLE_EN = {
    '培养检查结果': 'Training check',
    '培养目标达成': 'Goal reached',
    '换船完成': 'Swap complete',
    '换船失败': 'Swap failed',
    '培养检查失败': 'Training check failed',
    '培养换船失败': 'Training swap failed',
    '后宅安排失败': 'Dorm arrange failed',
    '装备更换失败': 'Gear swap failed',
    '培养完成，已停止练级': 'Training complete. Leveling stopped.',
}


def notification_enabled(config):
    return config.cross_get('FleetInfo.FleetTraining.Notify', False) is True


def notify_event(config, title, content, *, push_title=None, push_content=None):
    """捕获本次文案和正确的全局渠道，串行发送，失败不改变游戏流程。

    启动器始终使用 title/content。en-US 的 OnePush 使用 push_*，
    未提供时标题走 TITLE_EN，正文仍用 content。
    """
    try:
        if not notification_enabled(config):
            return False
        instance = config.config_name
        webui_title = f'[AzurPilot <{instance}>] {title}'
        webui_content = f'<{instance}> {config.task.command}\n{content}'
        if onepush_uses_english():
            shown = push_title if push_title is not None else TITLE_EN.get(title, title)
            shown_body = push_content if push_content is not None else content
        else:
            shown, shown_body = title, content
        onepush_title = f'[AzurPilot <{instance}>] {shown}'
        onepush_content = f'<{instance}> {config.task.command}\n{shown_body}'
        push_config = config.cross_get('Alas.Error.OnePushConfig', '')
    except Exception as exc:
        logger.warning(f'智能换船通知配置读取失败：{type(exc).__name__}')
        return False

    def send():
        try:
            parsed = {}
            for item in yaml.safe_load_all(push_config or ''):
                if not isinstance(item, dict):
                    raise ValueError('OnePush配置必须为对象')
                parsed.update(item)
            if parsed.get('provider'):
                if handle_notify(push_config, title=onepush_title, content=onepush_content):
                    logger.info(f'智能换船 OnePush 已发送：{webui_title}')
                else:
                    logger.warning(f'智能换船 OnePush 发送失败：{webui_title}')
            else:
                logger.warning('智能换船未配置有效 OnePush 渠道，请检查全局错误处理中的 OnePush 配置')
        except Exception as exc:
            # 异常可能包含 URL 或令牌，只记录类型，不能把渠道凭据写入日志。
            logger.warning(f'智能换船 OnePush 推送异常：{type(exc).__name__}')
        try:
            if not notify_webui(instance, title=webui_title, content=webui_content):
                logger.warning(f'智能换船启动器通知未送达：{webui_title}')
        except Exception as exc:
            logger.warning(f'智能换船启动器通知异常：{type(exc).__name__}')

    try:
        # 使用既有串行队列，三阶段不会因不同线程而倒序，任务结束也可沿用原有 flush。
        async_executor.submit(send)
        logger.info(f'智能换船通知已入队：{webui_title}')
        return True
    except Exception as exc:
        logger.warning(f'智能换船通知入队失败：{type(exc).__name__}')
        return False


def notify_failure(title, detail, *, push_detail=None):
    """仅补充失败通知，保留原异常对象及上层恢复；同一异常只通知一次。

    push_detail 是 en-US OnePush 的英文说明。省略时正文仍用中文 detail。
    """
    def decorate(method):
        @wraps(method)
        def wrapped(owner, *args, **kwargs):
            try:
                return method(owner, *args, **kwargs)
            except Exception as exc:
                from module.config.config import TaskEnd
                from module.exception import ScriptEnd
                if isinstance(exc, (TaskEnd, ScriptEnd)):
                    raise
                cause, seen, notified = exc, set(), False
                while cause is not None and id(cause) not in seen:
                    seen.add(id(cause))
                    notified |= getattr(cause, '_fleet_notice_sent', False) is True
                    cause = cause.__cause__ or cause.__context__
                config = getattr(owner, 'config', None)
                if config is None and args:
                    config = getattr(args[0], 'config', None)
                if config is not None and not notified:
                    reason = str(exc) if type(exc).__module__ == 'module.exception' else type(exc).__name__
                    push_body = None
                    if push_detail is not None:
                        push_body = f'{push_detail}\nReason: {reason}'
                    if notify_event(config, title, f'{detail}\n原因：{reason}', push_content=push_body):
                        exc._fleet_notice_sent = True
                raise
        return wrapped
    return decorate


def notify_training(config, rules, selected, changes=(), *, status='', event=None):
    if not notification_enabled(config):
        return False
    try:
        return _training_report(config, rules, selected, changes, status=status, event=event)
    except Exception as exc:
        logger.warning(f'智能换船通知内容生成失败：{type(exc).__name__}')
        return False


def _show_reading(value, unread):
    return str(value) if type(value) is int else unread


def _training_report(config, rules, selected, changes, *, status, event):
    result = config.cross_get('FleetInfo.FleetInfo.Result', {})
    saved = state(config)
    event = event or ('replaced' if changes else 'check')
    titles = {'check': '培养检查结果', 'graduated': '培养目标达成', 'replaced': '换船完成'}
    title = titles[event]
    push_title = TITLE_EN[title]
    lines = ['培养舰船（最近记录）']
    push_lines = ['Training ships (latest record)']
    targets = goals(config)
    if targets:
        lines.append('目标：' + '、'.join(f'{"实际等级" if metric == "level" else "好感"}≥{target}'
                                          for metric, target in targets.items()))
        push_lines.append('Goals: ' + ', '.join(
            f'{"level" if metric == "level" else "affinity"}≥{target}'
            for metric, target in targets.items()))
    for fleet in dict.fromkeys(selected.values()):
        for slot in rules[str(fleet)]['slots']:
            ship = ships(result, fleet).get(slot)
            if ship is None:
                continue
            name = identity(ship, result)
            record = saved['records'].get(name, {}) if name else saved.get('readings', {}).get(f'{fleet}:{slot}', {})
            if not name and (record.get('fleet') != fleet or record.get('slot') != slot
                             or record.get('name') != ship.get('name')):
                record = {}
            level = record.get('level', ship.get('level'))
            affinity, emotion = record.get('affinity'), ship.get('emotion')
            ship_name = ship.get("name") or "未确认舰名"
            lines.append(f'第{fleet}舰队{slot}位 {ship_name}：'
                         f'等级{_show_reading(level, "未读取")} / 好感{_show_reading(affinity, "未读取")} / '
                         f'心情{_show_reading(emotion, "未读取")}')
            en_name = ship.get("name") or "unconfirmed name"
            push_lines.append(
                f'Fleet {fleet} slot {slot} {en_name}: '
                f'level {_show_reading(level, "unread")} / '
                f'affinity {_show_reading(affinity, "unread")} / '
                f'mood {_show_reading(emotion, "unread")}'
            )
            if record.get('checked_at'):
                lines.append(f'核对时间：{record["checked_at"]}')
                push_lines.append(f'Checked: {record["checked_at"]}')
    if changes:
        lines.append('已更换舰船')
        push_lines.append('Ships replaced')
        for change in changes:
            source = (f'第{change["source"]}舰队' if change['source'] else
                      '指定替补' if change.get('candidate', {}).get('_favourite_only') is False else '常用')
            lines.append(f'第{change["fleet"]}舰队{change["slot"]}位：'
                         f'{change["outgoing"]} → {change["incoming"]}（来源：{source}）')
            source_en = f'fleet {change["source"]}' if change['source'] else 'favourites'
            push_lines.append(
                f'Fleet {change["fleet"]} slot {change["slot"]}: '
                f'{change["outgoing"]} → {change["incoming"]} (from {source_en})'
            )
    if status:
        lines.append(status)
        push_lines.append(TITLE_EN.get(status, status))
        title = status
        push_title = TITLE_EN.get(status, status)
    return notify_event(
        config, title, '\n'.join(lines),
        push_title=push_title, push_content='\n'.join(push_lines),
    )
