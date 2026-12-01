# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Copyright (c) 2025-2026 Dmitry Gagarin aka madgagarin

from pytest import main as pytest_main

from jit_filter import F as FF


class Data:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)


def test_improved_logic():
    obj = Data(text="hello world", val=42, none_val=None)

    assert FF.text.regexp(r"world$").resolve(obj) is True
    assert FF.text.regexp(r"^missing$").resolve(obj) is False

    assert FF.missing_attr.resolve(obj) is None
    assert (FF.missing_attr == 10).resolve(obj) is False

    assert (FF.missing_attr == None).resolve(obj) is True
    assert (FF.missing_attr != None).resolve(obj) is False

    assert ((FF.val == 42) | (FF.missing.something)).resolve(obj) is True


def test_math_and_bits():
    obj = Data(v=10)
    assert (FF.v % 3).resolve(obj) == 1
    assert (20 % FF.v).resolve(obj) == 0
    assert (FF.v**2).resolve(obj) == 100
    assert (1024 >> FF.v).resolve(obj) == 1


def test_mapped_unary_operations():
    d = Data(nums=[-1, -2, 3])
    assert abs(FF.nums[...]).resolve(d) == [1, 2, 3]
    assert (-FF.nums[...]).resolve(d) == [1, 2, -3]
    assert (+FF.nums[...]).resolve(d) == [-1, -2, 3]


def test_unmapped_and_mapped_comparisons():
    d = Data(val=2, items=[1, 2, 3])
    assert (2 == FF.items[...]).resolve(d) == [False, True, False]  # noqa: SIM300
    assert (FF.val == FF.items[...]).resolve(d) == [False, True, False]
    assert (FF.items[...] == 2).resolve(d) == [False, True, False]
    assert ((FF.val == 2) & (FF.items[...] == 2)).resolve(d) == [False, True, False]
    assert ((FF.val == 0) | (FF.items[...] == 2)).resolve(d) == [False, True, False]


def test_mapped_and_mapped_comparisons():
    d = Data(a=[1, 2], b=[1, 2], c=[1, 3])
    assert (FF.a[...] == FF.b[...]).resolve(d) is True
    assert (FF.a[...] == FF.c[...]).resolve(d) is False


if __name__ == "__main__":
    pytest_main([__file__])
