"""9.3 Comf-Fort 是居中弹窗。空槽上的食物图标不是可打扫目标。"""

import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

import module.config.server as server

server.server = 'en'

from module.base.utils import load_image
from module.meowfficer.base import FORT_POPUP_CLOSE, MeowfficerBase

FIXTURE = Path(__file__).parent / 'fixtures' / 'meow_fort' / 'en_comf_fort.png'


def handler(image):
    ui = object.__new__(MeowfficerBase)
    ui.device = SimpleNamespace(image=image)
    return ui


class MeowFortPopupTests(unittest.TestCase):
    def test_empty_comf_fort_shows_the_close_button(self):
        image = load_image(str(FIXTURE))
        self.assertTrue(handler(image).fort_popup_open())

    def test_close_box_is_the_red_button(self):
        image = np.array(load_image(str(FIXTURE)))
        x1, y1, x2, y2 = FORT_POPUP_CLOSE
        crop = image[y1:y2, x1:x2]
        red = (crop[:, :, 0] > 180) & (crop[:, :, 1] < 150) & (crop[:, :, 2] < 150)
        self.assertGreater(float(red.mean()), 0.5)

    def test_plain_screen_is_not_the_popup(self):
        image = np.zeros((720, 1280, 3), dtype=np.uint8)
        self.assertFalse(handler(image).fort_popup_open())


if __name__ == '__main__':
    unittest.main()
