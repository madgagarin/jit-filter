# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Copyright (c) 2025-2026 Dmitry Gagarin aka madgagarin

from pytest import main as pytest_main

from jit_filter import F


class Data:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)

    def method(self, x):
        return x * 2


def test_exhaustive_compatibility():
    obj = Data(text="hello world", val=42, nums=[0, 1, 2, 3, 4, 5], nested=Data(v=10), none_val=None)

    cases = [
        ("Attr access", F.text == "hello world", True),
        ("Nested attr", F.nested.v == 10, True),
        ("Item access", F.nums[0] == 0, True),
        ("Slice access", F.nums[1:4] == [1, 2, 3], True),
        ("Addition", F.val + 8 == 50, True),
        ("Method call", F.text.upper() == "HELLO WORLD", True),
        ("In operator", F.val.in_([40, 41, 42]), True),
        ("Logic AND", (F.val > 40) & (F.text.len() > 5), True),
        ("Logic OR", (F.val == 0) | (F.val == 42), True),
        ("Logic NOT", ~(F.val == 0), True),
    ]

    for desc, expr, expected in cases:
        res = expr.resolve(obj)
        assert res is expected, f"Value mismatch in {desc}: got {res!r}, expected {expected!r}"


def test_sane_python_semantics():
    """Verify Pythonic regex search and None comparison semantics."""
    obj = Data(text="hello world", val=42)

    assert F.text.regexp(r"world$").resolve(obj) is True
    assert (F.missing_attr == None).resolve(obj) is True
    assert (F.missing_attr == 10).resolve(obj) is False


if __name__ == "__main__":
    pytest_main([__file__])
