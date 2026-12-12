"""离线验证 9.3.400 登录宣传弹窗的关闭。

夹具是实机截图右上角 (880, 30, 1280, 180) 的裁剪，贴回 1280×720 黑底上。
promo_critters 来自 2026-12-03 1_67 的标题画面，chapter 是同一天的主线章节。
"""

import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np

import module.config.server as server

server.server = 'en'

from module.base.utils import load_image
from module.handler.login import LoginHandler

FIXTURES = Path(__file__).parent / 'fixtures' / 'login_promo'


def screen(name):
    image = np.zeros((720, 1280, 3), dtype=np.uint8)
    if name:
        image[30:180, 880:1280] = load_image(str(FIXTURES / name))
    return image


def make_handler(image):
    handler = object.__new__(LoginHandler)
    handler.config = SimpleNamespace(SERVER='en', BUTTON_OFFSET=(30, 30))
    handler.device = Mock(image=image)
    handler.interval_timer = {}
    return handler


class LoginPromoTests(unittest.TestCase):
    def test_promo_is_closed_at_the_x(self):
        handler = make_handler(screen('promo_critters.png'))
        self.assertTrue(handler.handle_login_promo())
        button = handler.device.click.call_args[0][0]
        self.assertEqual(button.area, (1092, 81, 1116, 105))

    def test_chapter_and_blank_are_not_clicked(self):
        for name in ('chapter.png', None):
            with self.subTest(name=name):
                handler = make_handler(screen(name))
                self.assertFalse(handler.handle_login_promo())
                handler.device.click.assert_not_called()

    def test_interval_prevents_repeat_clicks(self):
        handler = make_handler(screen('promo_critters.png'))
        self.assertTrue(handler.handle_login_promo())
        self.assertFalse(handler.handle_login_promo())
        self.assertEqual(handler.device.click.call_count, 1)


if __name__ == '__main__':
    unittest.main()
