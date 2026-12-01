# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Copyright (c) 2025-2026 Dmitry Gagarin aka madgagarin

from copy import deepcopy
from pickle import dumps as pickle_dumps
from pickle import loads as pickle_loads

from pytest import raises as pytest_raises

from jit_filter import F, create_typed_f, extract_all
from jit_filter.core import _sg


class Data:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)


def test_coverage_booster():
    with pytest_raises(ValueError) as exc_info:
        getattr(F, "123 invalid")
    assert "Invalid attribute name" in str(exc_info.value)

    assert F.__getattr__("resolve") is not None
    assert F.items[...].attr_("name").resolve(Data(items=[Data(name="a"), Data(name="b")])) == ["a", "b"]
    assert F(42) == 42

    assert ((F == 1) & True).resolve(1) is True
    assert ((F == 1) | False).resolve(1) is True

    assert F.contains(2).resolve([1, 2, 3]) is True
    assert F.not_in([1, 2]).resolve(3) is True

    assert F.items[...].is_(None).resolve(Data(items=[None, 1])) == [True, False]
    assert F.items[...].is_not(None).resolve(Data(items=[None, 1])) == [False, True]

    assert F.items[...].any().resolve(Data(items=[True, False])) is True
    assert F.items[...].all().resolve(Data(items=[True, False])) is False

    assert F.items[...].regexp("^a").resolve(Data(items=["abc", "def"])) == [True, False]

    assert (3 ^ F).resolve(1) == 2
    assert (8 >> F).resolve(1) == 4
    assert (2 << F).resolve(2) == 8
    assert (1 + F).resolve(2) == 3
    assert (5 - F).resolve(2) == 3
    assert (3 * F).resolve(2) == 6
    assert (8 / F).resolve(2) == 4.0
    assert (5 % F).resolve(2) == 1
    assert (3**F).resolve(2) == 9

    assert (F >= 2).resolve(3) is True
    assert (F - 5).resolve(10) == 5
    assert (F << 2).resolve(2) == 8
    assert (F ^ 3).resolve(1) == 2
    assert F.not_().resolve(False) is True

    assert (8 / F.items[...]).resolve(Data(items=[2, 4])) == [4.0, 2.0]
    assert (3 ^ F.items[...]).resolve(Data(items=[1, 2])) == [2, 1]

    assert (F.a == F.b).resolve(Data(a=1, b=1)) is True
    assert extract_all({"a": F.a, "b": 10}, Data(a=1, b=2)) == {"a": 1, "b": 10}

    typed_int = create_typed_f(int)
    assert typed_int is not None

    assert _sg(None, "name") is None
    assert _sg({"name": "Alice"}, "name") == "Alice"
    assert _sg(Data(name="Bob"), "name") == "Bob"

    assert (F + 1).resolve(None) is None
    assert F[0].resolve(Data()) is None
    assert F.hello().resolve(Data(hello=lambda: 1 / 0)) is None

    assert F.method(F.val).resolve(Data(method=lambda x: x * 2, val=5)) == 10
    assert F.items[...].method(arg=F.val).resolve(Data(items=[Data(method=lambda arg: arg * 2)], val=5)) == [10]
    assert F.items[...].method(arg=5).resolve(Data(items=[Data(method=lambda arg: arg * 2)])) == [10]

    f_complex = (F.a == 1) & (F.b != 2) & (F.c < 3) & (F.d.regexp("a"))
    f_complex.resolve(Data(a=1, b=3, c=2, d="abc"))
    f_complex_copy = deepcopy(f_complex)
    assert f_complex_copy.resolve(Data(a=1, b=3, c=2, d="abc")) is True

    f_all = (
        (F.a == 1)
        & (F.b != 2)
        & (F.c < 3)
        & (F.d <= 4)
        & (F.e > 5)
        & (F.f >= 6)
        & (F.g + 1 == 8)
        & (F.h - 1 == 7)
        & (F.i * 2 == 18)
        & (F.j / 2 == 5.0)
        & (F.k % 3 == 1)
        & (F.l**2 == 144)
        & (F.m >> 1 == 8)
        & (F.n << 1 == 32)
        & (F.o ^ 3 == 15)
        & F.p.in_([1, 2])
    )
    f_all.resolve(Data(a=1, b=3, c=2, d=4, e=6, f=6, g=7, h=8, i=9, j=10, k=10, l=12, m=16, n=16, o=12, p=1))
    f_all_copy = deepcopy(f_all)
    assert f_all_copy is not None

    f_orig = F.a == 1
    f_orig.resolve(Data(a=1))
    f_loaded = pickle_loads(pickle_dumps(f_orig))
    assert f_loaded.resolve(Data(a=1)) is True

    f_orig2 = (F.a == 1) & (F.b != 2) & (F.c < 3) & (F.d.regexp("a"))
    f_orig2.resolve(Data(a=1, b=3, c=2, d="abc"))
    f_loaded2 = pickle_loads(pickle_dumps(f_orig2))
    assert f_loaded2.resolve(Data(a=1, b=3, c=2, d="abc")) is True
