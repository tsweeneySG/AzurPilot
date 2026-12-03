"""9.3 标题画面把 PRESS TO START 挪到了分割线上方。

登录检测仍认右下角 CRIWARE 标志。点击框必须落在新文案上，
落在旧位置（英服分割线以下、日服画面中央）游戏不会进入。
"""

import unittest
from pathlib import Path

import numpy as np

from module.base.utils import get_bbox, load_image
from module.handler.assets import LOGIN_CHECK

FIXTURES = Path(__file__).parent / 'fixtures' / 'login_press'
PRESS = (1070, 531, 1264, 538)
OLD_EN = (1078, 591, 1168, 635)
OLD_JP = (416, 294, 534, 400)


def lit_fraction(image, box, threshold=80):
    x1, y1, x2, y2 = box
    crop = image[y1:y2, x1:x2]
    return float((crop.sum(axis=2) > threshold).mean())


class LoginPressToStartTests(unittest.TestCase):
    def test_en_and_jp_click_the_new_prompt(self):
        self.assertEqual(LOGIN_CHECK.raw_button['en'], PRESS)
        self.assertEqual(LOGIN_CHECK.raw_button['jp'], PRESS)
        # 国服、台服还没有这次标题画面的实机图，保持原来的中央点击。
        self.assertEqual(LOGIN_CHECK.raw_button['cn'], OLD_JP)
        self.assertEqual(LOGIN_CHECK.raw_button['tw'], OLD_JP)

    def test_button_images_match_the_click_box(self):
        for server in ('en', 'jp'):
            image = load_image(f'./assets/{server}/handler/LOGIN_CHECK.BUTTON.png')
            self.assertEqual(get_bbox(image), PRESS)

    def test_saved_title_screens_light_up_only_the_new_box(self):
        cases = (
            ('en_9_3_397.png', OLD_EN),
            ('jp_9_3_514.png', OLD_JP),
        )
        for name, old in cases:
            image = np.array(load_image(str(FIXTURES / name)))
            self.assertGreater(lit_fraction(image, PRESS), 0.15, name)
            self.assertLess(lit_fraction(image, old), 0.02, name)
            # 分割线大约在 y=553，点击框必须停在它上面，避开服务器条。
            self.assertLess(PRESS[3], 550)


if __name__ == '__main__':
    unittest.main()
