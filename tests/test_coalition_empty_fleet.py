"""空的联动编队不能靠重启模拟器填上。

2026-11-26 22:36 Asami 的困难关校舎六个槽位都是加号。
RequestHumanTakeover 会重启模拟器，登录后又打开同一张空编队。
"""

import unittest
from pathlib import Path

import module.config.server as server

server.server = 'jp'

from module.base.utils import load_image
from module.coalition.assets import EMPTY_FLAGSHIP, FLEET_NOT_PREPARED
from module.coalition.ui import CoalitionUI
from module.exception import RequestHumanTakeover, ScriptEnd

FIXTURE = Path(__file__).parent / 'fixtures' / 'coalition' / 'jp_veritas_empty_fleet.png'


class CoalitionEmptyFleetTests(unittest.TestCase):
    def test_empty_slots_match_the_plus_templates(self):
        image = load_image(str(FIXTURE))
        # 第一槽的加号就是旗舰空位。先锋模板位置对不上，单靠旗舰已经会判定为空。
        self.assertTrue(EMPTY_FLAGSHIP.match(image, offset=20))
        self.assertFalse(FLEET_NOT_PREPARED.match(image, offset=20))

    def test_empty_fleet_postpones_instead_of_restarting(self):
        ui = object.__new__(CoalitionUI)
        exited = []
        delayed = []
        ui.coalition_set_fleet = lambda event, mode: False
        ui.coalition_fleet_is_empty = lambda: True
        ui.coalition_map_exit = lambda event: exited.append(event)
        ui.config = type('Config', (), {
            'task_delay': lambda self, **kwargs: delayed.append(kwargs),
        })()

        with self.assertRaises(ScriptEnd):
            ui.handle_fleet_preparation('coalition_20261124', 'hard', 'single')

        self.assertEqual(exited, ['coalition_20261124'])
        self.assertEqual(delayed, [{'server_update': True}])
        self.assertFalse(issubclass(ScriptEnd, RequestHumanTakeover))


if __name__ == '__main__':
    unittest.main()
