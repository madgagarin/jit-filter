# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Copyright (c) 2025-2026 Dmitry Gagarin aka madgagarin

from copy import deepcopy
from pickle import dumps as pickle_dumps
from pickle import loads as pickle_loads

from pytest import main as pytest_main

from jit_filter import F


class Data:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)


def test_extract_and_as():
    obj = Data(user=Data(id=42, name="Alice"), items=[10, 20])

    filter_expr = (F.user.id.as_("uid") == 42) & (F.user.name.as_("uname") == "Alice")

    assert filter_expr.resolve(obj) is True

    captured = filter_expr.extract(obj)
    assert captured == {"uid": 42, "uname": "Alice"}


def test_aggregators():
    data = Data(nums=[1, 2, 3], empty=[])

    assert (F.nums[...] > 2).any().resolve(data) is True
    assert (F.nums[...] > 5).any().resolve(data) is False
    assert (F.nums[...] > 0).all().resolve(data) is True
    assert (F.empty[...].any()).resolve(data) is False


def test_unary_ops():
    assert abs(F).resolve(-10) == 10
    assert (-F).resolve(5) == -5
    assert (+F).resolve(-3) == -3


def test_ellipsis_mapping_advanced():
    data = Data(users=[Data(name="a"), Data(name="b")])
    assert F.users[...].name.resolve(data) == ["a", "b"]
    assert F.users[...].name.cast(str).resolve(data) == ["a", "b"]


def test_nested_ellipsis_multi_level():
    data = Data(matrix=[[Data(val=1), Data(val=-2)], [Data(val=3)]])
    assert F.matrix[...][...].val.resolve(data) == [[1, -2], [3]]
    assert (F.matrix[...][...].val > 0).resolve(data) == [[True, False], [True]]
    assert (F.matrix[...][...].val > 0).any().resolve(data) is True
    assert (F.matrix[...][...].val > 0).all().resolve(data) is False

    data3 = Data(cube=[[[Data(val=10), Data(val=-5)]]])
    assert F.cube[...][...][...].val.resolve(data3) == [[[10, -5]]]
    assert (F.cube[...][...][...].val > 0).resolve(data3) == [[[True, False]]]
    assert (F.cube[...][...][...].val > 0).any().resolve(data3) is True
    assert (F.cube[...][...][...].val > 0).all().resolve(data3) is False


def test_right_hand_math_and_bitwise_mapped():
    data = Data(items=[2, 4, 5], flags=[0b01, 0b10, 0b11])
    assert (100 / F.items[...]).resolve(data) == [50.0, 25.0, 20.0]
    assert (10 - F.items[...]).resolve(data) == [8, 6, 5]
    assert ((F.flags[...] ^ 0b10) == 0).resolve(data) == [False, True, False]


def test_zero_division_fault_tolerance_mapped():
    data = Data(nums=[2, 0, 4])
    assert (10 / F.nums[...]).resolve(data) == [5.0, None, 2.5]
    assert (F.nums[...] / 0).resolve(data) == [None, None, None]


def test_pickle_and_deepcopy_with_as_captures():
    filter_expr = (F.user.id.as_("uid") == 42) & (F.user.name.as_("uname") == "Alice")
    obj = Data(user=Data(id=42, name="Alice"))

    p_filter = pickle_loads(pickle_dumps(filter_expr))
    assert p_filter.resolve(obj) is True
    assert p_filter.extract(obj) == {"uid": 42, "uname": "Alice"}

    c_filter = deepcopy(filter_expr)
    assert c_filter.resolve(obj) is True
    assert c_filter.extract(obj) == {"uid": 42, "uname": "Alice"}


if __name__ == "__main__":
    pytest_main([__file__])
