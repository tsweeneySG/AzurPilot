"""科研队列入口被「获得道具」挡住时不能干等。

2026-11-26 21:46，四个账号进科研后桥接领取弹出 Item Found。
标题被压暗，队列按钮点不进去，一分钟后重启游戏。
"""

import unittest
from pathlib import Path

import module.config.server as server

server.server = 'en'

from module.base.utils import load_image
from module.combat.assets import GET_ITEMS_1, GET_ITEMS_2
from module.research.assets import GET_ITEMS_RESEARCH_SAVE
from module.research.ui import ResearchUI
from module.ui.assets import RESEARCH_CHECK

FIXTURES = Path(__file__).parent / 'fixtures' / 'research_item'


def image(name):
    return load_image(str(FIXTURES / name))


class ResearchItemPopupTests(unittest.TestCase):
    def test_queue_enter_closes_the_popup_before_clicking(self):
        ui = object.__new__(ResearchUI)
        captured = {}

        def ui_click(*args, **kwargs):
            captured['args'] = args
            captured['kwargs'] = kwargs

        ui.ui_click = ui_click
        ui.queue_enter()
        self.assertEqual(
            captured['kwargs']['additional'].__func__,
            ResearchUI.dismiss_research_item_popup,
        )
        self.assertFalse(captured['kwargs']['skip_first_screenshot'])

    def test_dismiss_clicks_the_save_area(self):
        ui = object.__new__(ResearchUI)
        clicks = []
        ui.get_items = lambda: GET_ITEMS_1
        ui.device = type('Device', (), {'click': lambda self, button: clicks.append(button)})()
        self.assertTrue(ui.dismiss_research_item_popup())
        self.assertEqual(clicks, [GET_ITEMS_RESEARCH_SAVE])

    def test_dismiss_does_nothing_without_a_popup(self):
        ui = object.__new__(ResearchUI)
        clicked = []
        ui.get_items = lambda: None
        ui.device = type('Device', (), {'click': lambda self, button: clicked.append(button)})()
        self.assertFalse(ui.dismiss_research_item_popup())
        self.assertEqual(clicked, [])

    def test_tonight_popups_match_get_items_and_hide_the_title(self):
        cases = (
            ('en_item_found.png', GET_ITEMS_1, None),
            ('en_item_found_two_row.png', GET_ITEMS_2, None),
            ('jp_item_found.png', GET_ITEMS_1.split_server()['jp'], RESEARCH_CHECK.split_server()['jp']),
        )
        for name, items, title in cases:
            shot = image(name)
            self.assertTrue(items.match(shot, offset=5), name)
            title = title or RESEARCH_CHECK
            self.assertFalse(title.match(shot, offset=20), name)


if __name__ == '__main__':
    unittest.main()
