# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Copyright (c) 2025-2026 Dmitry Gagarin aka madgagarin

from pytest import main as pytest_main

from jit_filter import F


def test_attr_access():
    class Obj:
        a = 1
        b = type("SubObj", (), {"c": 2})()

    assert F.a.resolve(Obj()) == 1
    assert F.b.c.resolve(Obj()) == 2
    assert F.missing.resolve(Obj()) is None


def test_item_access():
    data = {"a": 1, "b": [2, 3]}
    assert F["a"].resolve(data) == 1
    assert F["b"][0].resolve(data) == 2
    assert F["missing"].resolve(data) is None


def test_comparisons():
    assert (F == 1).resolve(1) is True
    assert (F != 1).resolve(2) is True
    assert (F > 10).resolve(15) is True
    assert (F <= 5).resolve(5) is True


def test_logic():
    assert ((F > 0) & (F < 10)).resolve(5) is True
    assert ((F > 0) & (F < 10)).resolve(15) is False
    assert ((F == 1) | (F == 2)).resolve(2) is True
    assert (~(F == 1)).resolve(2) is True


def test_math():
    assert (F + 1).resolve(5) == 6
    assert (F * 2).resolve(10) == 20
    assert (F / 2).resolve(10) == 5.0


def test_calls():
    class Obj:
        def hello(self, name):
            return f"Hello, {name}!"

    assert F.hello("World").resolve(Obj()) == "Hello, World!"


def test_ellipsis():
    data = {"items": [1, 2, 3]}
    assert F["items"][...].resolve(data) == [1, 2, 3]
    assert F.items[...].resolve(data) == [1, 2, 3]


def test_terminal_methods():
    assert F.in_([1, 2, 3]).resolve(2) is True
    assert F.in_([1, 2, 3]).resolve(4) is False
    assert F.not_in([1, 2, 3]).resolve(4) is True
    assert F.contains(2).resolve([1, 2, 3]) is True
    assert F.is_(None).resolve(None) is True
    assert F.len().resolve([1, 2]) == 2
    assert F.cast(str).resolve(123) == "123"
    assert bool(F.regexp(r"^a").resolve("abc")) is True
    assert bool(F.regexp(r"^a").resolve("bbc")) is False
    assert F.func(lambda x: x * 2).resolve(5) == 10


def test_ellipsis_chaining():
    data = {"items": [{"id": 1}, {"id": 2}, None]}
    assert F["items"][...]["id"].resolve(data) == [1, 2, None]
    assert F.items[...].id.resolve(data) == [1, 2, None]

    class Item:
        def __init__(self, v):
            self.v = v

        def get_v(self):
            return self.v

    data2 = {"items": [Item(10), Item(20)]}
    assert F["items"][...].get_v().resolve(data2) == [10, 20]


def test_safe_calls():
    assert F.user.get_name().resolve({"user": None}) is None
    assert F.user.get_name().resolve({}) is None
    obj_none = type("Data", (), {"user": None})()
    obj_empty = type("Data", (), {})()
    obj_ok = type("Data", (), {"user": type("User", (), {"get_name": lambda _self: "ok"})()})()
    assert F.user.get_name().resolve(obj_none) is None
    assert F.user.get_name().resolve(obj_empty) is None
    assert F.user.get_name().resolve(obj_ok) == "ok"


def test_attr_method():
    class Obj:
        resolve = "actual_attr"

    # F.resolve is a builder method, so we use .attr_
    assert F.attr_("resolve").resolve(Obj()) == "actual_attr"


if __name__ == "__main__":
    pytest_main([__file__])
