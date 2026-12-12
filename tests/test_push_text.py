"""OnePush 语言选择。不读取本机 deploy.yaml，避免跟随后台语言设置。"""

import unittest

from alas import _get_task_display_name
from module.notify.push_text import onepush_text, resolve_notify_language


class NotifyLanguageTests(unittest.TestCase):
    def test_nested_webui_language_wins_over_a_missing_top_level_key(self):
        data = {'Deploy': {'Webui': {'Language': 'en-US'}}}
        self.assertEqual('en-US', resolve_notify_language(data))

    def test_legacy_top_level_language_still_works(self):
        self.assertEqual('zh-CN', resolve_notify_language({'Language': 'zh-CN'}))

    def test_unknown_or_missing_language_stays_chinese(self):
        self.assertEqual('zh-CN', resolve_notify_language({}))
        self.assertEqual('zh-CN', resolve_notify_language({'Language': None}))
        self.assertEqual('zh-CN', resolve_notify_language({'Deploy': {'Webui': {}}}))
        self.assertEqual('zh-CN', resolve_notify_language(
            {'Deploy': {'Webui': {'Language': 'nope'}}}
        ))

    def test_task_status_is_english_only_for_en_us(self):
        en_title, en_body = onepush_text(
            'task_success', lang='en-US', instance='1_67', task='Commission',
        )
        self.assertEqual('[AzurPilot] <1_67> Commission Success', en_title)
        self.assertEqual('<1_67> Task Commission — Success', en_body)

        zh_title, zh_body = onepush_text(
            'task_success', lang='zh-CN', instance='1_67', task='委托',
        )
        self.assertIn('成功', zh_title)
        self.assertNotIn('Success', zh_title)
        self.assertIn('任务 委托 —— 成功', zh_body)

        recoverable, _ = onepush_text(
            'task_recoverable', lang='en-US', instance='1_67', task='Commission',
        )
        self.assertIn('Success (recoverable error, check logs)', recoverable)

    def test_task_display_name_follows_the_requested_language(self):
        self.assertEqual('Commission', _get_task_display_name('Commission', lang='en-US'))
        self.assertEqual('委托', _get_task_display_name('Commission', lang='zh-CN'))
        self.assertEqual('NotATask', _get_task_display_name('NotATask', lang='en-US'))


if __name__ == '__main__':
    unittest.main()
