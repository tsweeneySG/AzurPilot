"""2026-11-28 15:12 之后仍在重启的两个画面。

联动 SP 进关点完一次后，客户端在大世界海图上，进关循环不认识这页。
战役通关的总奖励盖住选关，继续键在，选关标记不在。
"""
import unittest
from pathlib import Path

import module.config.server as server

server.server = 'en'

from module.base.utils import load_image
from module.handler.assets import AUTO_SEARCH_MENU_CONTINUE
from module.ui.assets import CAMPAIGN_CHECK, OS_CHECK

FIXTURES = Path(__file__).resolve().parent / 'fixtures' / 'restart'


def image(name):
    return load_image(str(FIXTURES / name))


class PostFixRestartScreenTest(unittest.TestCase):
    def test_coalition_stuck_screen_is_operation_siren(self):
        for name in ('en_opsi.png', 'jp_opsi.png'):
            shot = image(name)
            self.assertTrue(OS_CHECK.match(shot, offset=(20, 20)), name)
            self.assertFalse(CAMPAIGN_CHECK.match(shot, offset=(30, 30)), name)

    def test_total_rewards_is_the_auto_search_menu(self):
        shot = image('en_total_rewards.png')
        self.assertTrue(AUTO_SEARCH_MENU_CONTINUE.match_luma(shot, offset=(250, 30)))
        self.assertFalse(CAMPAIGN_CHECK.match(shot, offset=(30, 30)))
        self.assertFalse(OS_CHECK.match(shot, offset=(20, 20)))


if __name__ == '__main__':
    unittest.main()
