import unittest

from module.alas_bridge.os_missions import (
    is_archive,
    is_monthly,
    is_siren,
    pick_next_goto,
    pick_submit_ids,
    run_os_accept_daily,
    run_os_mission_handshake,
)


class TestOsMissionPick(unittest.TestCase):
    def test_skip_monthly_and_siren(self):
        doing = [
            {'id': 1, 'state': 1, 'type': 7, 'monthly': True, 'following_entrance': 10},
            {'id': 2, 'state': 1, 'type': 5, 'siren': True, 'following_entrance': 11},
            {'id': 3, 'state': 1, 'type': 0, 'priority': 2, 'following_entrance': 12},
            {'id': 4, 'state': 1, 'type': 0, 'priority': 9, 'following_entrance': 13},
        ]
        nxt = pick_next_goto(doing, skip_siren=True, skip_monthly=True)
        self.assertEqual(nxt['id'], 4)
        nxt = pick_next_goto(doing, skip_siren=False, skip_monthly=True)
        self.assertEqual(nxt['id'], 4)
        nxt = pick_next_goto(doing, skip_entrances={13})
        self.assertEqual(nxt['id'], 3)

    def test_submit_finished_skips_monthly(self):
        doing = [
            {'id': 7, 'state': 2, 'type': 7, 'monthly': True},
            {'id': 8, 'state': 2, 'type': 0},
            {'id': 9, 'state': 1, 'type': 0},
        ]
        self.assertEqual(pick_submit_ids(doing), [8])

    def test_archive_flags(self):
        self.assertTrue(is_archive({'collection': True}))
        self.assertTrue(is_archive({'map_kind': 'archive_chapter'}))
        self.assertFalse(is_archive({'type': 0}))
        self.assertTrue(is_siren({'type': 5}))
        self.assertTrue(is_monthly({'type': 7}))


class TestOsMissionHandshake(unittest.TestCase):
    def test_unloaded_world_falls_back(self):
        from module.alas_bridge import os_missions as om

        class Cfg:
            Optimization_SweeneyBridge = True

        orig = om.get_os_missions
        om.get_os_missions = lambda config, timeout=12.0: {'loaded': False, 'doing': []}
        try:
            self.assertIsNone(run_os_mission_handshake(Cfg()))
        finally:
            om.get_os_missions = orig

    def test_no_tasks_returns_false(self):
        from module.alas_bridge import os_missions as om

        class Cfg:
            Optimization_SweeneyBridge = True

        orig = om.get_os_missions
        om.get_os_missions = lambda config, timeout=12.0: {'loaded': True, 'doing': []}
        try:
            self.assertIs(run_os_mission_handshake(Cfg()), False)
        finally:
            om.get_os_missions = orig

    def test_goto_then_in_map(self):
        from module.alas_bridge import os_missions as om

        class Cfg:
            Optimization_SweeneyBridge = True

        orig_get = om.get_os_missions
        orig_goto = om.os_goto_task
        orig_wait = om.wait_os_arrival
        orig_submit = om.os_submit_tasks
        orig_zone = om.os_goto_zone
        om.get_os_missions = lambda config, timeout=12.0: {
            'loaded': True,
            'doing': [{
                'id': 3100, 'state': 1, 'type': 0, 'priority': 1,
                'following_entrance': 44,
            }],
        }
        om.os_submit_tasks = lambda *a, **k: {'sent': []}
        om.os_goto_task = lambda *a, **k: {
            'sent': True, 'task_id': 3100, 'following_entrance': 44,
        }
        om.wait_os_arrival = lambda *a, **k: {
            'in_map': True, 'zone_id': 44, 'ui': 'map',
        }
        om.os_goto_zone = lambda *a, **k: self.fail('should not transport')
        try:
            self.assertEqual(run_os_mission_handshake(Cfg()), 'pinned_at_mission_zone')
        finally:
            om.get_os_missions = orig_get
            om.os_goto_task = orig_goto
            om.wait_os_arrival = orig_wait
            om.os_submit_tasks = orig_submit
            om.os_goto_zone = orig_zone

    def test_already_in_zone(self):
        from module.alas_bridge import os_missions as om

        class Cfg:
            Optimization_SweeneyBridge = True

        orig_get = om.get_os_missions
        orig_goto = om.os_goto_task
        orig_wait = om.wait_os_arrival
        orig_submit = om.os_submit_tasks
        om.get_os_missions = lambda config, timeout=12.0: {
            'loaded': True,
            'doing': [{'id': 1, 'state': 1, 'type': 0, 'following_entrance': 8}],
        }
        om.os_submit_tasks = lambda *a, **k: {'sent': []}
        om.os_goto_task = lambda *a, **k: {
            'sent': False, 'already_in_zone': True, 'task_id': 1, 'following_entrance': 8,
        }
        om.wait_os_arrival = lambda *a, **k: {'in_map': True, 'zone_id': 8, 'ui': 'map'}
        try:
            self.assertEqual(run_os_mission_handshake(Cfg()), 'already_at_mission_zone')
        finally:
            om.get_os_missions = orig_get
            om.os_goto_task = orig_goto
            om.wait_os_arrival = orig_wait
            om.os_submit_tasks = orig_submit

    def test_handshake_globe_pin_is_not_arrival(self):
        from module.alas_bridge import os_missions as om

        class Cfg:
            Optimization_SweeneyBridge = True

        waits = []
        orig_get = om.get_os_missions
        orig_goto = om.os_goto_task
        orig_wait = om.wait_os_arrival
        orig_submit = om.os_submit_tasks
        orig_zone = om.os_goto_zone
        om.get_os_missions = lambda config, timeout=12.0: {
            'loaded': True,
            'doing': [{'id': 1, 'state': 1, 'type': 0, 'following_entrance': 64}],
        }
        om.os_submit_tasks = lambda *a, **k: {'sent': []}
        om.os_goto_task = lambda *a, **k: {
            'sent': True, 'task_id': 1, 'following_entrance': 64,
        }
        om.os_goto_zone = lambda *a, **k: {'sent': True, 'zone_id': 64}

        def wait(*a, **k):
            waits.append(k)
            return {'in_map': False, 'ui': 'globe', 'pinned': True, 'zone_id': 64}

        om.wait_os_arrival = wait
        try:
            self.assertIs(run_os_mission_handshake(Cfg()), False)
            self.assertTrue(any(w.get('require_in_map') for w in waits))
        finally:
            om.get_os_missions = orig_get
            om.os_goto_task = orig_goto
            om.wait_os_arrival = orig_wait
            om.os_submit_tasks = orig_submit
            om.os_goto_zone = orig_zone

    def test_handshake_skips_empty_entrance_then_next(self):
        from module.alas_bridge import os_missions as om

        class Cfg:
            Optimization_SweeneyBridge = True

        orig_get = om.get_os_missions
        orig_goto = om.os_goto_task
        orig_wait = om.wait_os_arrival
        orig_submit = om.os_submit_tasks
        orig_zone = om.os_goto_zone
        got_ids = []
        om.get_os_missions = lambda config, timeout=12.0: {
            'loaded': True,
            'doing': [
                {'id': 1, 'state': 1, 'type': 0, 'priority': 9, 'following_entrance': 64},
                {'id': 2, 'state': 1, 'type': 0, 'priority': 1, 'following_entrance': 12},
            ],
        }
        om.os_submit_tasks = lambda *a, **k: {'sent': []}

        def goto(config, task_id=None, **k):
            got_ids.append(int(task_id))
            return {
                'sent': True, 'task_id': int(task_id),
                'following_entrance': 64 if int(task_id) == 1 else 12,
            }

        om.os_goto_task = goto
        om.os_goto_zone = lambda *a, **k: {'sent': True}

        def wait(config, zone_id=None, **k):
            if zone_id is not None and int(zone_id) == 64:
                return {'in_map': False, 'ui': 'globe', 'pinned': True, 'zone_id': 64}
            return {'in_map': True, 'ui': 'map', 'zone_id': 12}

        om.wait_os_arrival = wait
        try:
            self.assertEqual(run_os_mission_handshake(Cfg()), 'pinned_at_mission_zone')
            self.assertEqual(got_ids, [1, 2])
        finally:
            om.get_os_missions = orig_get
            om.os_goto_task = orig_goto
            om.wait_os_arrival = orig_wait
            om.os_submit_tasks = orig_submit
            om.os_goto_zone = orig_zone

    def test_accept_limit_is_false(self):
        from module.alas_bridge import os_missions as om

        class Cfg:
            Optimization_SweeneyBridge = True

        orig = om.os_accept_daily
        orig_en = om.bridge_enabled
        om.bridge_enabled = lambda config: True
        om.os_accept_daily = lambda *a, **k: {'sent': [], 'reason': 'limit'}
        try:
            self.assertIs(run_os_accept_daily(Cfg()), False)
        finally:
            om.os_accept_daily = orig
            om.bridge_enabled = orig_en

    def test_accept_waits_until_task_is_ongoing(self):
        from module.alas_bridge import os_missions as om

        class Cfg:
            Optimization_SweeneyBridge = True

        snaps = [
            {'loaded': True, 'doing': []},
            {'loaded': True, 'doing': [{'id': 12, 'state': 1, 'following_entrance': 2}]},
        ]
        orig_accept = om.os_accept_daily
        orig_get = om.get_os_missions
        orig_en = om.bridge_enabled
        orig_sleep = om.time.sleep
        om.bridge_enabled = lambda config: True
        om.os_accept_daily = lambda *a, **k: {'sent': [12]}
        om.get_os_missions = lambda *a, **k: snaps.pop(0)
        om.time.sleep = lambda *a, **k: None
        try:
            self.assertIs(run_os_accept_daily(Cfg(), timeout=2.0), True)
            self.assertEqual(snaps, [])
        finally:
            om.os_accept_daily = orig_accept
            om.get_os_missions = orig_get
            om.bridge_enabled = orig_en
            om.time.sleep = orig_sleep

    def test_accept_that_never_lands_falls_back(self):
        from module.alas_bridge import os_missions as om

        class Cfg:
            Optimization_SweeneyBridge = True

        orig_accept = om.os_accept_daily
        orig_get = om.get_os_missions
        orig_en = om.bridge_enabled
        om.bridge_enabled = lambda config: True
        om.os_accept_daily = lambda *a, **k: {'sent': [12]}
        om.get_os_missions = lambda *a, **k: {'loaded': True, 'doing': []}
        try:
            self.assertIsNone(run_os_accept_daily(Cfg(), timeout=0))
        finally:
            om.os_accept_daily = orig_accept
            om.get_os_missions = orig_get
            om.bridge_enabled = orig_en

    def test_unroutable_ongoing_falls_back(self):
        from module.alas_bridge import os_missions as om

        class Cfg:
            Optimization_SweeneyBridge = True

        orig = om.get_os_missions
        om.get_os_missions = lambda config, timeout=12.0: {
            'loaded': True,
            'doing': [{'id': 9, 'state': 1, 'type': 0}],
        }
        try:
            self.assertIsNone(run_os_mission_handshake(Cfg()))
        finally:
            om.get_os_missions = orig

    def test_bridge_off_is_none(self):
        class Cfg:
            Optimization_SweeneyBridge = False

        self.assertIsNone(run_os_mission_handshake(Cfg()))
        self.assertIsNone(run_os_accept_daily(Cfg()))


class TestOsGlobeGoto(unittest.TestCase):
    def test_map_types_prefer_safe_then_base(self):
        from module.alas_bridge.os_missions import map_types_for_alas
        self.assertEqual(
            map_types_for_alas(('SAFE', 'DANGEROUS')),
            ['complete_chapter', 'base_chapter'],
        )
        self.assertEqual(
            map_types_for_alas('STRONGHOLD'),
            ['sairen_chapter', 'base_chapter'],
        )

    def test_port_alas_game_id_mapping(self):
        from module.alas_bridge.os_missions import (
            alas_zone_to_game_entrance, game_entrance_to_alas_zone)
        self.assertEqual(alas_zone_to_game_entrance(0), 1)  # NY City
        self.assertEqual(alas_zone_to_game_entrance(7), 8)  # Dakar
        self.assertEqual(alas_zone_to_game_entrance(13), 13)  # Caribbean C
        self.assertEqual(game_entrance_to_alas_zone(1), 0)
        self.assertEqual(game_entrance_to_alas_zone(8), 7)
        self.assertEqual(game_entrance_to_alas_zone(13), 13)

    def test_globe_goto_ny_sends_game_entrance_1(self):
        from module.alas_bridge import os_missions as om

        class Cfg:
            Optimization_SweeneyBridge = True

        sent = []
        orig_en = om.bridge_enabled
        orig_zone = om.os_goto_zone
        orig_wait = om.wait_os_arrival
        om.bridge_enabled = lambda config: True
        om.os_goto_zone = lambda config, zone_id, **k: (
            sent.append(int(zone_id)) or {'sent': True, 'zone_id': int(zone_id)})
        om.wait_os_arrival = lambda *a, **k: {'in_map': True, 'zone_id': 1, 'ui': 'map'}
        try:
            self.assertIs(om.run_os_globe_goto(Cfg(), 0), True)
            self.assertEqual(sent, [1])
        finally:
            om.bridge_enabled = orig_en
            om.os_goto_zone = orig_zone
            om.wait_os_arrival = orig_wait

    def test_globe_goto_waits_in_map(self):
        from module.alas_bridge import os_missions as om

        class Cfg:
            Optimization_SweeneyBridge = True

        orig_en = om.bridge_enabled
        orig_zone = om.os_goto_zone
        orig_wait = om.wait_os_arrival
        om.bridge_enabled = lambda config: True
        om.os_goto_zone = lambda *a, **k: {'sent': True, 'zone_id': 13}
        om.wait_os_arrival = lambda *a, **k: {'in_map': True, 'zone_id': 13, 'ui': 'map'}
        try:
            self.assertIs(om.run_os_globe_goto(Cfg(), 13, types=('SAFE', 'DANGEROUS')), True)
        finally:
            om.bridge_enabled = orig_en
            om.os_goto_zone = orig_zone
            om.wait_os_arrival = orig_wait

    def test_globe_goto_already_active_still_waits(self):
        from module.alas_bridge import os_missions as om

        class Cfg:
            Optimization_SweeneyBridge = True

        orig_en = om.bridge_enabled
        orig_zone = om.os_goto_zone
        orig_wait = om.wait_os_arrival
        waited = []
        om.bridge_enabled = lambda config: True
        om.os_goto_zone = lambda *a, **k: {
            'already_active': True, 'in_map': True, 'zone_id': 13}
        def wait(*a, **k):
            waited.append(True)
            return {'in_map': True, 'zone_id': 13, 'ui': 'map'}
        om.wait_os_arrival = wait
        try:
            self.assertIs(om.run_os_globe_goto(Cfg(), 13), False)
            self.assertTrue(waited)
        finally:
            om.bridge_enabled = orig_en
            om.os_goto_zone = orig_zone
            om.wait_os_arrival = orig_wait

    def test_globe_goto_retries_pending_ap_then_enters(self):
        from module.alas_bridge import os_missions as om

        class Cfg:
            Optimization_SweeneyBridge = True

        calls = {'n': 0}

        def zone(*_a, **_k):
            calls['n'] += 1
            if calls['n'] == 1:
                return {
                    'pending_ap': True,
                    'used_item': 251,
                    'used_count': 2,
                    'current': 10,
                    'cost': 40,
                    'zone_id': 13,
                }
            return {'sent': True, 'zone_id': 13}

        orig_en = om.bridge_enabled
        orig_zone = om.os_goto_zone
        orig_wait = om.wait_os_arrival
        orig_sleep = om.time.sleep
        om.bridge_enabled = lambda config: True
        om.os_goto_zone = zone
        om.wait_os_arrival = lambda *a, **k: {'in_map': True, 'zone_id': 13, 'ui': 'map'}
        om.time.sleep = lambda *_a, **_k: None
        try:
            self.assertIs(om.run_os_globe_goto(Cfg(), 13), True)
            self.assertEqual(calls['n'], 2)
        finally:
            om.bridge_enabled = orig_en
            om.os_goto_zone = orig_zone
            om.wait_os_arrival = orig_wait
            om.time.sleep = orig_sleep

    def test_globe_goto_ap_short_does_not_wait_for_arrival(self):
        from module.alas_bridge import os_missions as om
        from module.os_handler.action_point import ActionPointLimit

        class Cfg:
            Optimization_SweeneyBridge = True

        orig_en = om.bridge_enabled
        orig_zone = om.os_goto_zone
        orig_wait = om.wait_os_arrival
        om.bridge_enabled = lambda config: True
        om.os_goto_zone = lambda *a, **k: {'ap_short': True, 'current': 5, 'cost': 40}
        om.wait_os_arrival = lambda *a, **k: self.fail('should not wait for arrival')
        try:
            with self.assertRaises(ActionPointLimit) as caught:
                om.run_os_globe_goto(Cfg(), 13)
            self.assertEqual(caught.exception.current, 5)
            self.assertEqual(caught.exception.cost, 40)
        finally:
            om.bridge_enabled = orig_en
            om.os_goto_zone = orig_zone
            om.wait_os_arrival = orig_wait

    def test_globe_goto_globe_pin_is_not_arrival(self):
        from module.alas_bridge import os_missions as om

        class Cfg:
            Optimization_SweeneyBridge = True

        orig_en = om.bridge_enabled
        orig_zone = om.os_goto_zone
        orig_wait = om.wait_os_arrival
        om.bridge_enabled = lambda config: True
        om.os_goto_zone = lambda *a, **k: {'sent': True, 'zone_id': 1}
        om.wait_os_arrival = lambda *a, **k: {'in_map': False, 'ui': 'globe', 'pinned': True}
        try:
            self.assertIsNone(om.run_os_globe_goto(Cfg(), 1))
        finally:
            om.bridge_enabled = orig_en
            om.os_goto_zone = orig_zone
            om.wait_os_arrival = orig_wait

    def test_peek_safe_uses_complete_chapter_flag(self):
        from module.alas_bridge import os_missions as om

        class Cfg:
            Optimization_SweeneyBridge = True

        orig_en = om.bridge_enabled
        orig_maps = om.os_zone_maps
        om.bridge_enabled = lambda config: True
        om.os_zone_maps = lambda config, zone_id, timeout=12.0: {
            'zone_id': zone_id,
            'has_safe': zone_id == 12,
        }
        try:
            self.assertTrue(om.peek_os_zone_has_safe(Cfg(), 12))
            self.assertFalse(om.peek_os_zone_has_safe(Cfg(), 44))
        finally:
            om.bridge_enabled = orig_en
            om.os_zone_maps = orig_maps

    def test_peek_missing_verb_is_unknown(self):
        from module.alas_bridge import os_missions as om

        class Cfg:
            Optimization_SweeneyBridge = True

        orig_en = om.bridge_enabled
        orig_maps = om.os_zone_maps
        om.bridge_enabled = lambda config: True
        om.os_zone_maps = lambda *a, **k: None
        try:
            self.assertIsNone(om.peek_os_zone_has_safe(Cfg(), 12))
        finally:
            om.bridge_enabled = orig_en
            om.os_zone_maps = orig_maps


class TestOsCombatStatusSignature(unittest.TestCase):
    def test_accepts_auto_and_submarine_from_parent_combat(self):
        import inspect

        from module.os_combat.combat import Combat as OSCombat

        params = inspect.signature(OSCombat.combat_status).parameters
        self.assertIn('auto', params)
        self.assertIn('submarine', params)
        src = inspect.getsource(OSCombat.combat_status)
        self.assertIn('auto=auto', src)
        self.assertIn('submarine=submarine', src)


if __name__ == '__main__':
    unittest.main()
