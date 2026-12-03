"""EN 计划作战勾选框偏移的离线回归。不连接游戏。"""

import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import module.config.server as server
from module.base.decorator import del_cached_property
from module.base.utils import load_image
from module.os_handler.assets import (
    STRATEGIC_SEARCH_MERCHANT_CONTINUE,
    STRATEGIC_SEARCH_MERCHANT_STOP,
    STRATEGIC_SEARCH_ZONEMODE_RANDOM,
    STRATEGIC_SEARCH_ZONEMODE_REPEAT,
)
from module.os_handler.strategic import StrategicSearchHandler

FIXTURE = 'tests/fixtures/opsi_strategic/en_repeat_continue.png'
OPTIONS = (
    STRATEGIC_SEARCH_ZONEMODE_REPEAT,
    STRATEGIC_SEARCH_ZONEMODE_RANDOM,
    STRATEGIC_SEARCH_MERCHANT_STOP,
    STRATEGIC_SEARCH_MERCHANT_CONTINUE,
)


def use_server(name):
    server.server = name
    for button in OPTIONS:
        for prop in ('area', 'color', '_button', 'file', 'name'):
            del_cached_property(button, prop)


class TestStrategicSearchEnglishChecks(unittest.TestCase):
    """2026-11-21 Margaret：Repeat 与 Continue 已勾，旧框数不满 30 个绿点。"""

    def setUp(self):
        self.previous = server.server
        use_server('en')
        self.image = load_image(FIXTURE)
        self.handler = StrategicSearchHandler.__new__(StrategicSearchHandler)
        self.handler.config = SimpleNamespace(SERVER='en')
        self.handler.device = SimpleNamespace(image=self.image)

    def tearDown(self):
        use_server(self.previous)

    def test_shifted_checks_match_live_dialog(self):
        self.assertTrue(self.handler._strategy_option_selected(STRATEGIC_SEARCH_ZONEMODE_REPEAT))
        self.assertTrue(self.handler._strategy_option_selected(STRATEGIC_SEARCH_MERCHANT_CONTINUE))
        self.assertFalse(self.handler._strategy_option_selected(STRATEGIC_SEARCH_MERCHANT_STOP))
        self.assertFalse(self.handler._strategy_option_selected(STRATEGIC_SEARCH_ZONEMODE_RANDOM))

    def test_old_continue_box_is_below_the_count_line(self):
        # 未放宽的模板框盖不住 Continue 的勾，这是空转卡死的直接原因。
        self.assertFalse(self.handler.image_color_count(
            STRATEGIC_SEARCH_MERCHANT_CONTINUE.button, color=(156, 255, 82), count=30))

    def test_stop_click_lands_on_the_empty_box(self):
        click = self.handler._strategy_option_click(STRATEGIC_SEARCH_MERCHANT_STOP)
        self.assertEqual(click.button, (595, 454, 608, 470))
        repeat = self.handler._strategy_option_click(STRATEGIC_SEARCH_ZONEMODE_REPEAT)
        self.assertEqual(repeat.button, (590, 338, 607, 354))


class TestStrategicSearchUnrecognizedGivesUp(unittest.TestCase):
    def test_unrecognized_options_return_without_waiting_out_the_stuck_timer(self):
        handler = StrategicSearchHandler.__new__(StrategicSearchHandler)
        handler.config = SimpleNamespace(SERVER='cn')
        handler.device = Mock()
        handler.loop = Mock(return_value=iter([None, None, None]))
        handler._strategy_option_selected = Mock(return_value=False)

        class FakeTimer:
            def __init__(self, *args, **kwargs):
                self.hits = 0

            def start(self):
                return self

            def reset(self):
                self.hits = 0
                return self

            def reached(self):
                self.hits += 1
                return self.hits >= 2

        with patch('module.os_handler.strategic.Timer', FakeTimer):
            self.assertFalse(handler.strategic_search_set_option())
        handler.device.click.assert_not_called()


if __name__ == '__main__':
    unittest.main()
