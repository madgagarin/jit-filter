# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Copyright (c) 2025-2026 Dmitry Gagarin aka madgagarin

from jit_filter import F


class Data:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)


def test_full_api_compatibility():
    obj = Data(text="Hello World", val=10, items=[1, 2, 3], user=Data(name="Alice", age=25))

    cases = [
        (F.text == "Hello World", True),
        (F.val > 5, True),
        (F.val <= 10, True),
        (F.items.in_([1, 2, 3, 4]), False),
        (F.val.in_([10, 20]), True),
        (F.text.startswith("Hello"), True),
        (F.text.lower() == "hello world", True),
        (F.user.name.len() == 5, True),
        (F.val.cast(str) == "10", True),
        (F.text.regexp(r"World$"), True),
        ((F.val + 5) * 2 == 30, True),
        (F.items[0] == 1, True),
        (F.items[...].cast(str), ["1", "2", "3"]),
        (F.user.func(lambda u: u.name[::-1]) == "ecilA", True),
    ]

    for fast_expr, expected in cases:
        result = fast_expr.resolve(obj)
        assert result == expected, f"Failed on {fast_expr._repr}: expected {expected}, got {result}"


def test_chained_expressions_consistency():
    """Verify chained arithmetic, logic, method, and cast expressions."""
    obj = Data(text="test", val=42, sub=Data(x=10))

    cases = [
        (F.text == "test", True),
        (F.val / 2 == 21, True),
        ((F.val > 40) & (F.sub.x < 20), True),
        (F.text.startswith("t"), True),
        (F.val.cast(str).len() == 2, True),
    ]

    for expr, expected in cases:
        assert expr.resolve(obj) is expected, f"Unexpected result on {expr._repr}"
