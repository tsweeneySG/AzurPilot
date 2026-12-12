"""Daily quick-battle scheduling: config ranks, delay, carousel fallback."""

import unittest

from module.daily.remain import (
    daily_quick_active_ids,
    daily_quick_emergency_open,
    daily_quick_items,
    daily_quick_schedule,
    empty_daily_index,
    supply_line_disruption_index,
)


def _config(**overrides):
    values = {
        'Daily_EscortMission': 'first',
        'Daily_AdvanceMission': 'first',
        'Daily_FierceAssault': 'first',
        'Daily_SupplyLineDisruption': 'second',
        'Daily_TacticalTraining': 'second',
        'Daily_ModuleDevelopment': 'first',
        'Daily_EmergencyModuleDevelopment': 'first',
    }
    values.update(overrides)

    class Config:
        Daily_UseDailySkip = True

        def task_delay(self, **kwargs):
            self.delays.append(kwargs)

    cfg = Config()
    cfg.delays = []
    for name, value in values.items():
        setattr(cfg, name, value)
    return cfg


class TestDailyQuickItems(unittest.TestCase):
    def test_ranks_and_skips(self):
        items = daily_quick_items(_config(
            Daily_EscortMission='skip',
            Daily_TacticalTraining='third',
            Daily_ModuleDevelopment='second',
            Daily_EmergencyModuleDevelopment='skip',
        ))
        by_id = {row['id']: row['rank'] for row in items}
        self.assertNotIn(201, by_id)
        self.assertNotIn(801, by_id)
        self.assertEqual(by_id[301], 1)
        self.assertEqual(by_id[401], 1)
        self.assertEqual(by_id[501], 2)
        self.assertEqual(by_id[601], 3)
        self.assertEqual(by_id[701], 2)

    def test_all_skip_is_empty(self):
        items = daily_quick_items(_config(**{
            name: 'skip' for name in (
                'Daily_EscortMission',
                'Daily_AdvanceMission',
                'Daily_FierceAssault',
                'Daily_SupplyLineDisruption',
                'Daily_TacticalTraining',
                'Daily_ModuleDevelopment',
                'Daily_EmergencyModuleDevelopment',
            )
        }))
        self.assertEqual(items, [])


class TestDailyQuickSchedule(unittest.TestCase):
    def test_cleared_or_closed_waits_for_reset(self):
        rows = [
            {'id': 601, 'reason': 'done', 'remain': 0, 'open': True},
            {'id': 801, 'reason': 'closed', 'remain': 0, 'open': False},
            {'id': 701, 'reason': 'level', 'remain': 2, 'open': True},
        ]
        self.assertEqual(daily_quick_schedule(rows), (False, False))

    def test_no_quick_uses_carousel_and_half_delay(self):
        rows = [
            {'id': 701, 'reason': 'no_quick', 'remain': 2, 'open': True},
            {'id': 601, 'reason': 'done', 'remain': 0, 'open': True},
        ]
        self.assertEqual(daily_quick_schedule(rows), (True, True))
        self.assertEqual(daily_quick_active_ids(rows), {701})

    def test_unconfirmed_quick_does_not_reenter_carousel(self):
        rows = [
            {'id': 601, 'can_quick': True, 'remain': 3, 'open': True},
        ]
        self.assertEqual(daily_quick_schedule(rows, unconfirmed=True), (False, True))

    def test_emergency_open_flag(self):
        self.assertTrue(daily_quick_emergency_open([
            {'id': 801, 'open': True, 'reason': 'no_quick', 'remain': 1},
        ]))
        self.assertFalse(daily_quick_emergency_open([
            {'id': 801, 'open': False, 'reason': 'closed'},
        ]))

    def test_emergency_carousel_indexes(self):
        self.assertEqual(supply_line_disruption_index(False), 2)
        self.assertEqual(empty_daily_index(False), 4)
        self.assertEqual(supply_line_disruption_index(True), 6)
        self.assertIsNone(empty_daily_index(True))


class TestDailyBridgeRun(unittest.TestCase):
    def _daily(self, config):
        from module.daily.daily import Daily
        daily = Daily.__new__(Daily)
        daily.config = config
        daily._daily_poll_timeout = 0
        daily.carousel = 0

        def _carousel():
            daily.carousel += 1

        daily.daily_run = _carousel
        return daily

    def _patch(self, plan, battle=None, remains=None):
        from module.alas_bridge import actions
        orig = (
            actions.bridge_enabled,
            actions.daily_quick_plan,
            actions.daily_quick_battle,
            actions.get_task_remains,
        )
        actions.bridge_enabled = lambda config: True
        actions.daily_quick_plan = lambda config, items: plan
        actions.daily_quick_battle = battle or (lambda config, **kwargs: {'sent': True})
        actions.get_task_remains = remains or (lambda config: {'daily': []})
        return orig

    def _restore(self, orig):
        from module.alas_bridge import actions
        (
            actions.bridge_enabled,
            actions.daily_quick_plan,
            actions.daily_quick_battle,
            actions.get_task_remains,
        ) = orig

    def test_all_cleared_full_delay(self):
        cfg = _config()
        daily = self._daily(cfg)
        orig = self._patch({
            'items': [
                {'id': 701, 'reason': 'done', 'remain': 0, 'open': True, 'can_quick': False},
                {'id': 801, 'reason': 'closed', 'remain': 0, 'open': False, 'can_quick': False},
            ],
        })
        try:
            self.assertTrue(daily._daily_bridge_run())
        finally:
            self._restore(orig)
        self.assertEqual(daily.carousel, 0)
        self.assertEqual(cfg.delays, [{'server_update': True}])

    def test_no_quick_runs_carousel(self):
        cfg = _config()
        daily = self._daily(cfg)
        orig = self._patch({
            'items': [
                {'id': 701, 'reason': 'no_quick', 'remain': 2, 'open': True, 'can_quick': False},
                {'id': 801, 'reason': 'no_quick', 'remain': 1, 'open': True, 'can_quick': False},
            ],
        })
        try:
            self.assertTrue(daily._daily_bridge_run())
        finally:
            self._restore(orig)
        self.assertEqual(daily.carousel, 1)
        self.assertEqual(daily._bridge_active_ids, {701, 801})
        self.assertTrue(daily._bridge_emergency)
        self.assertEqual(cfg.delays, [{'server_update': True, 'half': True}])

    def test_confirmed_clear_drops_remain(self):
        cfg = _config(Daily_ModuleDevelopment='first')
        daily = self._daily(cfg)
        sent = []

        def battle(config, **kwargs):
            sent.append(kwargs)
            return {'sent': True}

        orig = self._patch(
            {'items': [{
                'id': 701,
                'stage_id': 7001,
                'remain': 2,
                'open': True,
                'can_quick': True,
            }]},
            battle=battle,
            remains=lambda config: {'daily': [{'id': 701, 'remain': 0}]},
        )
        try:
            self.assertTrue(daily._daily_bridge_run())
        finally:
            self._restore(orig)
        self.assertEqual(sent, [{
            'daily_level_id': 701,
            'stage_id': 7001,
            'cnt': 2,
        }])
        self.assertEqual(daily.carousel, 0)
        self.assertEqual(cfg.delays, [{'server_update': True}])

    def test_plan_miss_leaves_screenshot_path(self):
        cfg = _config()
        daily = self._daily(cfg)
        orig = self._patch(None)
        try:
            self.assertFalse(daily._daily_bridge_run())
        finally:
            self._restore(orig)
        self.assertEqual(cfg.delays, [])
        self.assertEqual(daily.carousel, 0)

    def test_dark_card_stays_active_when_bridge_has_remain(self):
        from module.daily.daily import Daily
        daily = Daily.__new__(Daily)
        daily.daily_current = 7
        daily.emergency_module_development = True
        daily._bridge_active_ids = set()
        daily._bridge_remain_rows = [{'id': 701, 'remain': 2}]
        self.assertTrue(daily._bridge_remain_active())
        daily._bridge_remain_rows = [{'id': 701, 'remain': 0}]
        self.assertFalse(daily._bridge_remain_active())
