"""港口商店计数器 OCR 不应因空段崩溃。"""
import pytest

from module.os_shop.item import parse_counter_pair


@pytest.mark.parametrize('text, expected', [
    ('14/15', [14, 15]),
    ('0/6', [0, 6]),
    (' 2 / 2 ', [2, 2]),
    ('2/', None),
    ('/5', None),
    ('/', None),
    ('', None),
    (None, None),
    ('Limit: 2/2', None),
    ('2/2/1', None),
])
def test_parse_counter_pair(text, expected):
    assert parse_counter_pair(text) == expected
