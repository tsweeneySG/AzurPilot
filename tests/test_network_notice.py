"""断线弹窗和结算页不能干等，也不能把加载框当成紧急委托连点。

2026-11-27 09:05 左右：
- 6ix7even 的 Reconnect 框已经能对上蓝底 Confirm，联动结算循环却不点它。
- Brad 的 100404 Notice 是黑底黄字 Confirm，旧模板对不上。
- Asami 的「情報 / INFORMATION」加载框和紧急委托共用蓝底确定，连点 50 次后重启。
- Booty 的 PERFECT 评价出现时，加载循环还在等暂停键。
"""
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import module.config.server as server

server.server = 'en'

from module.base.timer import Timer
from module.base.utils import load_image
from module.combat.assets import BATTLE_STATUS_S
from module.handler.assets import INFO_LOADING, NETWORK_NOTICE_CONFIRM, POPUP_CANCEL, POPUP_CONFIRM
from module.handler.info_handler import InfoHandler

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / 'tests' / 'fixtures' / 'network'


def image(name):
    return load_image(str(FIXTURES / name))


class NetworkDialogTemplateTest(unittest.TestCase):
    def test_reconnect_uses_the_existing_confirm(self):
        shot = image('en_reconnect.png')
        self.assertTrue(POPUP_CONFIRM.match(shot, offset=(30, 30)))
        self.assertTrue(POPUP_CANCEL.match(shot, offset=(30, 30)))
        self.assertFalse(NETWORK_NOTICE_CONFIRM.match(shot, offset=(30, 30)))
        self.assertFalse(INFO_LOADING.match(shot, offset=(30, 30)))

    def test_notice_uses_the_black_confirm(self):
        shot = image('en_notice.png')
        self.assertTrue(NETWORK_NOTICE_CONFIRM.match(shot, offset=(30, 30)))
        self.assertFalse(POPUP_CONFIRM.match(shot, offset=(30, 30)))
        self.assertFalse(INFO_LOADING.match(shot, offset=(30, 30)))

    def test_info_loading_is_not_a_commission_confirm(self):
        shot = image('jp_info_loading.png')
        self.assertTrue(INFO_LOADING.match(shot, offset=(30, 30)))
        self.assertFalse(NETWORK_NOTICE_CONFIRM.match(shot, offset=(30, 30)))
        self.assertFalse(POPUP_CONFIRM.match(shot, offset=(30, 30)))

    def test_research_cost_uses_the_same_information_header(self):
        shot = image('jp_research_cost.png')
        self.assertTrue(INFO_LOADING.match(shot, offset=(30, 30)))

    def test_perfect_screen_is_an_s_result(self):
        shot = image('en_perfect.png')
        self.assertTrue(BATTLE_STATUS_S.appear_on(shot))
        self.assertFalse(POPUP_CONFIRM.match(shot, offset=(30, 30)))
        self.assertFalse(NETWORK_NOTICE_CONFIRM.match(shot, offset=(30, 30)))
        self.assertFalse(INFO_LOADING.match(shot, offset=(30, 30)))


class NetworkDialogHandlerTest(unittest.TestCase):
    def _handler(self, appear):
        with patch.object(InfoHandler, '__init__', lambda self: None):
            handler = InfoHandler()
        handler.device = Mock()
        handler.device._stuck_image_timer = Timer(30)
        handler.appear = Mock(side_effect=appear)
        return handler

    def test_notice_confirm_is_clicked(self):
        handler = self._handler(lambda button, **kwargs: button == NETWORK_NOTICE_CONFIRM)
        self.assertTrue(handler.handle_popup_confirm('COALITION_REENTER'))
        handler.device.click.assert_called_once_with(NETWORK_NOTICE_CONFIRM)
        self.assertEqual(NETWORK_NOTICE_CONFIRM.name, 'NETWORK_NOTICE_CONFIRM')

    def test_info_loading_is_not_clicked(self):
        handler = self._handler(lambda button, **kwargs: button == INFO_LOADING)
        handler.device._stuck_image_timer.start()
        self.assertTrue(handler.handle_urgent_commission())
        handler.device.click.assert_not_called()
        self.assertFalse(handler.device._stuck_image_timer.started())

    def test_info_cost_confirm_is_clicked(self):
        handler = self._handler(lambda button, **kwargs: button in (INFO_LOADING, POPUP_CONFIRM))
        self.assertTrue(handler.handle_popup_confirm('RESEARCH_START'))
        handler.device.click.assert_called_once_with(POPUP_CONFIRM)


if __name__ == '__main__':
    unittest.main()
