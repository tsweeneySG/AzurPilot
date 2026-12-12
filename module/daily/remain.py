"""每日任务剩余次数：UI 索引与桥接 expedition_daily_template id 对齐。

快速战斗走 daily_quick_plan / daily_quick_battle，不靠轮播图识别。
"""

# daily_current -> pg.expedition_daily_template id
# Matches get_daily_stage_and_fleet ordering (JP carousel; CN/EN share the same maps here).
_DAILY_TEMPLATE_ID_NORMAL = {
    1: 601,  # Tactical Training
    2: 501,  # Supply Line Disruption
    3: 701,  # Module Development
    4: 101,  # Unavailable / empty slot
    5: 201,  # Escort Mission
    6: 301,  # Advance Mission
    7: 401,  # Fierce Assault
}
_DAILY_TEMPLATE_ID_EMERGENCY = {
    1: 801,  # Emergency Module Development
    2: 201,  # Escort Mission
    3: 301,  # Advance Mission
    4: 401,  # Fierce Assault
    5: 601,  # Tactical Training
    6: 501,  # Supply Line Disruption
    7: 701,  # Module Development
}


def daily_template_id(daily_current, emergency_module_development=False):
    """Map UI carousel index to expedition_daily_template id.

    Args:
        daily_current (int): 1-7 carousel index used by Daily.
        emergency_module_development (bool): Whether the emergency module slot is present.

    Returns:
        int or None: Template id, or None if index is unknown.
    """
    table = _DAILY_TEMPLATE_ID_EMERGENCY if emergency_module_development else _DAILY_TEMPLATE_ID_NORMAL
    return table.get(int(daily_current))


# config Daily_<Name> -> expedition_daily_template id
DAILY_QUICK_SPECS = (
    ('EscortMission', 201),
    ('AdvanceMission', 301),
    ('FierceAssault', 401),
    ('SupplyLineDisruption', 501),
    ('TacticalTraining', 601),
    ('ModuleDevelopment', 701),
    ('EmergencyModuleDevelopment', 801),
)
_DAILY_RANK = {
    'first': 1,
    'second': 2,
    'third': 3,
}


def supply_line_disruption_index(emergency_module_development=False):
    """Carousel index of Supply Line Disruption.

    Emergency weeks insert the limited module card at the front, so the
    submarine daily moves from 2 to 6.
    """
    if emergency_module_development:
        return 6
    return 2


def empty_daily_index(emergency_module_development=False):
    """Carousel slot that is not a stage.

    Returns:
        int or None: None when the emergency card fills every slot.
    """
    if emergency_module_development:
        return None
    return 4


def daily_quick_items(config):
    """Build daily_quick_plan items from Daily_* stage options.

    ``skip`` is omitted. ``first`` / ``second`` / ``third`` become rank 1–3.

    Returns:
        list[dict]: ``{'id', 'rank'}`` rows.
    """
    items = []
    for name, template_id in DAILY_QUICK_SPECS:
        stage = getattr(config, f'Daily_{name}', 'skip')
        rank = _DAILY_RANK.get(stage)
        if rank is None:
            continue
        items.append({'id': template_id, 'rank': rank})
    return items


def daily_quick_needs_carousel(rows):
    """True when a configured open stage is not in the server quick-clear set."""
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        if row.get('reason') != 'no_quick':
            continue
        try:
            remain = int(row.get('remain') or 0)
        except (TypeError, ValueError):
            continue
        if remain > 0:
            return True
    return False


def daily_quick_active_ids(rows):
    """Template ids the carousel must still open.

    These are the no_quick rows. A dark card must not be treated as closed
    while the plan says attempts remain.
    """
    ids = set()
    for row in rows or []:
        if not isinstance(row, dict) or row.get('reason') != 'no_quick':
            continue
        try:
            remain = int(row.get('remain') or 0)
            template_id = int(row.get('id'))
        except (TypeError, ValueError):
            continue
        if remain > 0:
            ids.add(template_id)
    return ids


def daily_quick_emergency_open(rows):
    """True when template 801 is inside its limit_period."""
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        try:
            template_id = int(row.get('id') or 0)
        except (TypeError, ValueError):
            continue
        if template_id == 801 and row.get('open'):
            return True
    return False


def daily_quick_schedule(rows, unconfirmed=False):
    """Decide the screenshot fallback and the next delay.

    Returns:
        tuple[bool, bool]: ``(run_carousel, half_delay)``.
        ``half_delay`` False waits until the next server reset.
    """
    if daily_quick_needs_carousel(rows):
        return True, True
    if unconfirmed:
        return False, True
    return False, False


def bridge_daily_remain_for_id(daily_rows, template_id):
    """Pick remain for one daily template from bridge get_task_remains().daily.

    Args:
        daily_rows (list): Rows like {id, used, remain, limit}.
        template_id (int): expedition_daily_template id.

    Returns:
        int or None: Remain count when the matching row exists, else None.
    """
    if not isinstance(daily_rows, list) or template_id is None:
        return None
    want = int(template_id)
    for row in daily_rows:
        if not isinstance(row, dict):
            continue
        try:
            if int(row.get('id')) != want:
                continue
        except (TypeError, ValueError):
            continue
        try:
            return max(0, int(row.get('remain') or 0))
        except (TypeError, ValueError):
            return None
    return None
