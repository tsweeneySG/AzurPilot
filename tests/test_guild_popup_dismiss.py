"""大舰队「Got it」弹窗关不掉时改点「Go」。"""

import unittest
from unittest.mock import Mock

from module.handler.assets import GUILD_POPUP_CANCEL, GUILD_POPUP_CONFIRM
from module.handler.info_handler import InfoHandler


class GuildPopupDismissTests(unittest.TestCase):
    def _handler(self, confirm_visible=True):
        handler = object.__new__(InfoHandler)
        handler.device = Mock()
        handler.appear = Mock(return_value=confirm_visible)
        return handler

    def test_first_clicks_are_got_it(self):
        handler = self._handler()

        self.assertTrue(handler.handle_guild_popup_cancel())
        self.assertTrue(handler.handle_guild_popup_cancel())

        self.assertEqual(
            [call.args[0] for call in handler.device.click.call_args_list],
            [GUILD_POPUP_CANCEL, GUILD_POPUP_CANCEL],
        )

    def test_third_click_uses_go_when_got_it_stays_up(self):
        handler = self._handler()

        handler.handle_guild_popup_cancel()
        handler.handle_guild_popup_cancel()
        handler.device.click.reset_mock()

        self.assertTrue(handler.handle_guild_popup_cancel())
        handler.device.click.assert_called_once_with(GUILD_POPUP_CONFIRM)
        self.assertEqual(handler._guild_popup_cancel_tries, 0)

    def test_counter_resets_when_popup_is_gone(self):
        handler = self._handler()
        handler.handle_guild_popup_cancel()
        handler.appear = Mock(return_value=False)

        self.assertFalse(handler.handle_guild_popup_cancel())
        self.assertEqual(handler._guild_popup_cancel_tries, 0)

        handler.appear = Mock(return_value=True)
        self.assertTrue(handler.handle_guild_popup_cancel())
        handler.device.click.assert_called_with(GUILD_POPUP_CANCEL)


if __name__ == '__main__':
    unittest.main()
