# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Copyright (c) 2025-2026 Dmitry Gagarin aka madgagarin

from collections import ChainMap, Counter, OrderedDict, UserDict, defaultdict
from concurrent.futures import ThreadPoolExecutor
from copy import copy as copy_copy
from copy import deepcopy as copy_deepcopy
from functools import partial as functools_partial
from pickle import dumps as pickle_dumps
from pickle import loads as pickle_loads
from re import IGNORECASE as re_IGNORECASE
from re import compile as re_compile
from re import error as re_error
from sys import modules as sys_modules

from pytest import fail as pytest_fail
from pytest import raises as pytest_raises

from jit_filter import F, TypedF, __version__, create_typed_f, extract_all
from jit_filter.core import _sg, _si


class Data:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)


def test_multilevel_any_and_all():
    all_neg = Data(matrix=[[Data(val=-1), Data(val=-2)], [Data(val=-3)]])
    mixed = Data(matrix=[[Data(val=-1), Data(val=2)], [Data(val=-3)]])
    all_pos = Data(matrix=[[Data(val=1), Data(val=2)], [Data(val=3)]])

    assert (F.matrix[...][...].val > 0).all().resolve(all_neg) is False
    assert (F.matrix[...][...].val > 0).all().resolve(mixed) is False
    assert (F.matrix[...][...].val > 0).all().resolve(all_pos) is True
    assert (F.matrix[...][...].val > 0).any().resolve(all_neg) is False
    assert (F.matrix[...][...].val > 0).any().resolve(mixed) is True
    assert ((F.matrix[...][...].val > 0).any() == True).resolve(mixed) is True  # noqa: E712

    cube_neg = Data(cube=[[[Data(val=-1)]]])
    cube_mix = Data(cube=[[[Data(val=-1), Data(val=5)]]])
    assert (F.cube[...][...][...].val > 0).all().resolve(cube_neg) is False
    assert (F.cube[...][...][...].val > 0).any().resolve(cube_neg) is False
    assert (F.cube[...][...][...].val > 0).any().resolve(cube_mix) is True

    d4 = Data(t=[[[[True, False]]]])
    assert F.t[...][...][...][...].any().resolve(d4) is True
    assert F.t[...][...][...][...].all().resolve(d4) is False

    assert F.matrix[...][...].any().resolve(Data(matrix=123)) is False
    assert F.matrix[...][...].all().resolve(Data(matrix=123)) is True
    assert F.matrix[...][...].any().resolve(Data(matrix=[123, [True]])) is True
    assert F.matrix[...][...].any().resolve(Data(matrix=None)) is False
    assert F.matrix[...][...].all().resolve(Data(matrix=None)) is True

    assert F.matrix[...][...].any().resolve(Data(matrix=[])) is False
    assert F.matrix[...][...].all().resolve(Data(matrix=[])) is True
    assert F.matrix[...][...].any().resolve(Data(matrix=[[]])) is False
    assert F.matrix[...][...].all().resolve(Data(matrix=[[]])) is True
    assert F.matrix[...][...].any().resolve(Data(matrix=[[], [True]])) is True
    assert F.matrix[...][...].any().resolve(Data(matrix=[[], [False]])) is False
    assert F.matrix[...][...].any().resolve(Data(matrix=[None, [True]])) is True
    assert F.matrix[...][...].any().resolve(Data(matrix=[[0, 0]])) is False
    assert F.matrix[...][...].all().resolve(Data(matrix=[[0, 1]])) is False

    # 1D bare [...] with .any() / .all() on None, missing, or non-iterable
    assert F.items[...].any().resolve({"items": None}) is False
    assert F.items[...].all().resolve({"items": None}) is True
    assert F.items[...].any().resolve({"items": 123}) is False
    assert F.items[...].all().resolve({"items": 123}) is True
    assert F.items[...].any().resolve({}) is False
    assert F.items[...].all().resolve({}) is True
    assert F[...].any().resolve(None) is False
    assert F[...].all().resolve(None) is True


def test_mapped_invert_not_and_not_in():
    d = Data(items=[1, 2, 3, 4])
    assert F.items[...].not_in([2, 4]).resolve(d) == [True, False, True, False]
    assert (~(F.items[...] > 2)).resolve(d) == [True, True, False, False]
    assert (F.items[...] > 2).not_().resolve(d) == [True, True, False, False]
    assert (~~(F.items[...] > 2)).resolve(d) == [False, False, True, True]
    assert (~(F.items[...] > 2)).all().resolve(Data(items=[1, 2])) is True

    m2 = Data(matrix=[[1, -2], [3, -4]])
    assert (~(F.matrix[...][...] > 0)).resolve(m2) == [[False, True], [False, True]]
    m3 = Data(cube=[[[1, 0]]])
    assert (~(F.cube[...][...][...] > 0)).resolve(m3) == [[[False, True]]]

    assert F.items[...].not_in([1]).resolve(Data(items=123)) == []
    assert F.items[...].not_in(123).resolve(Data(items=[1, 2])) == [True, True]
    assert F.items[...].not_in({1, 2}).resolve(Data(items=[[1], 1, 3])) == [True, False, True]

    assert (~(F.items[...] > 0)).resolve(Data(items=[])) == []
    assert (~(F.items[...] > 0)).resolve(Data(items=None)) == []
    falsy = Data(items=[0, False, "", None, 1])
    assert F.items[...].not_().resolve(falsy) == [True, True, True, True, False]


def test_mapped_and_or_elementwise_and_reflected():
    d = Data(items=[1, 5, 10], a=[True, False, True], b=[True, True, False])
    assert ((F.items[...] > 2) & (F.items[...] < 8)).resolve(d) == [False, True, False]
    assert ((F.items[...] == 1) | (F.items[...] == 10)).resolve(d) == [True, False, True]
    assert (F.a[...] & F.b[...]).resolve(d) == [True, False, False]
    assert (F.a[...] | F.b[...]).resolve(d) == [True, True, True]

    m = Data(matrix=[[1, 6], [3, 9]])
    assert ((F.matrix[...][...] > 2) & (F.matrix[...][...] < 8)).resolve(m) == [[False, True], [True, False]]
    assert (F.matrix[...][...] & True).resolve(Data(matrix=[[True, False], [False, False]])) == [
        [True, False],
        [False, False],
    ]
    assert (True & F.matrix[...][...]).resolve(Data(matrix=[[True, False], [False, False]])) == [
        [True, False],
        [False, False],
    ]

    assert (True & (F.val == 1)).resolve(Data(val=1)) is True
    assert (False & (F.val == 1)).resolve(Data(val=1)) is False
    assert (False | (F.val == 1)).resolve(Data(val=1)) is True
    assert (True | (F.val == 1)).resolve(Data(val=0)) is True

    calls = 0

    class CounterBox:
        def __init__(self, items):
            self.items = items

        def tick(self):
            nonlocal calls
            calls += 1
            return True

    cb = CounterBox([True, False, True])
    assert (F.tick() & F.items[...]).resolve(cb) == [True, False, True]
    assert calls == 1

    calls = 0
    assert ((F.val == 0) & F.tick()).resolve(Data(val=1)) is False
    assert calls == 0

    diff_len = Data(a=[1, 2, 3], b=[1, 2])
    assert ((F.a[...] > 0) & (F.b[...] > 1)).resolve(diff_len) == [False, True]
    assert (F.a[...] & F.b[...]).resolve(Data(a=[], b=[True])) == []
    assert (F.a[...] & F.b[...]).resolve(Data(a=123, b=None)) == []
    assert (F.a[...] == F.b[...]).resolve(Data(a=[1, 2], b=[1, 2])) is True


def test_build_op_right_mapping_and_depth_preservation():
    d = Data(val=2, matrix=[[1, 2], [4, 0]])
    assert (F.val == F.matrix[...][...]).resolve(d) == [[False, True], [False, False]]
    assert (100 / F.matrix[...][...]).resolve(d) == [[100.0, 50.0], [25.0, None]]
    assert (F.val < F.matrix[...][...]).any().resolve(d) is True
    assert (F.val < F.matrix[...][...]).all().resolve(d) is False

    calls = 0

    class LeftCounter:
        def __init__(self, items):
            self.items = items

        def get_k(self):
            nonlocal calls
            calls += 1
            return 10

    lc = LeftCounter([1, 2, 3])
    assert (F.get_k() + F.items[...]).resolve(lc) == [11, 12, 13]
    assert calls == 1

    assert (10 < F.items[...]).resolve(Data(items=42)) == []  # noqa: SIM300
    assert ("a" < F.items[...]).resolve(Data(items=[1, 2])) == [False, False]  # noqa: SIM300
    assert (F.val == F.matrix[...][...]).resolve(Data(val=1, matrix=[])) == []
    assert (F.val == F.matrix[...][...]).resolve(Data(val=1, matrix=[[]])) == [[]]

    cube = Data(val=5, cube=[[[5, 6]]])
    assert (F.val == F.cube[...][...][...]).resolve(cube) == [[[True, False]]]

    m1 = Data(m1=[[1, 2]], m2=[[1, 2]])
    assert ((F.m1[...][...] == F.m2[...][...]) & True).resolve(m1) is True


def test_floordiv_operators():
    d = Data(a=10, b=3, zero=0, items=[3, 0, 5], matrix=[[4, 0], [7, -2]])
    assert (F.a // 3).resolve(d) == 3
    assert (25 // F.a).resolve(d) == 2
    assert (F.a // F.b).resolve(d) == 3
    assert (F.items[...] // 2).resolve(d) == [1, 0, 2]
    assert (15 // F.items[...]).resolve(d) == [5, None, 3]
    assert (15 // F.matrix[...][...]).resolve(d) == [[3, None], [2, -8]]
    assert (F.neg // 2).resolve(Data(neg=-7)) == -4
    assert (F.flt // 2).resolve(Data(flt=7.5)) == 3.0

    assert (F.a // 0).resolve(d) is None
    assert (10 // F.zero).resolve(d) is None
    assert (F.txt // 2).resolve(Data(txt="abc")) is None
    assert (F.missing // 2).resolve(d) is None
    assert (2 // F.missing).resolve(d) is None

    assert (F.zero // 5).resolve(d) == 0
    assert (F.a // True).resolve(d) == 10
    assert (F.a // False).resolve(d) is None

    f = 15 // F.a
    assert pickle_loads(pickle_dumps(f)).resolve(d) == 1
    assert copy_deepcopy(f).resolve(d) == 1


def test_single_eval_linear_unary_and_regexp():
    calls = 0

    class CounterObj:
        def get_val(self):
            nonlocal calls
            calls += 1
            return "hello_123"

        def get_num(self):
            nonlocal calls
            calls += 1
            return 10

    obj = CounterObj()
    assert F.get_val().regexp(r"\d+").resolve(obj) is True
    assert calls == 1

    calls = 0
    assert (-F.get_num()).resolve(obj) == -10
    assert (+F.get_num()).resolve(obj) == 10
    assert abs(F.get_num()).resolve(obj) == 10
    assert calls == 3

    pat = re_compile(r"^abc$", re_IGNORECASE)
    assert F.txt.regexp(pat).resolve(Data(txt="ABC")) is True
    assert F.txt.regexp(r"^abc$", re_IGNORECASE).resolve(Data(txt="ABC")) is True
    assert F.items[...].regexp(r"\d+").resolve(Data(items=["a1", "b", None])) == [True, False, None]
    assert F.matrix[...][...].regexp(r"x").resolve(Data(matrix=[["ax", "b"]])) == [[True, False]]

    with pytest_raises(re_error):
        F.txt.regexp("[unclosed")

    bad = Data(s="abc", d={}, o=object())
    assert (-F.s).resolve(bad) is None
    assert (+F.s).resolve(bad) is None
    assert abs(F.s).resolve(bad) is None
    assert (-F.d).resolve(bad) is None
    assert abs(F.o).resolve(bad) is None
    assert F.missing.regexp("a").resolve(bad) is None

    f = F.val
    for _ in range(40):
        f = -f
    assert f.resolve(Data(val=5)) == 5
    assert len(f._expr) < 5000

    assert abs(F).resolve(None) == 0
    assert abs(F).resolve(0) == 0
    assert (-F).resolve(0) == 0
    assert F.txt.regexp("").resolve(Data(txt="")) is True
    assert F.num.regexp(r"\d+").resolve(Data(num=123)) is True


def test_ast_bomb_and_copy_depth():
    f_and = F.a == 1
    for _ in range(30):
        f_and = f_and & f_and
    assert len(f_and._expr) < 5000
    with pytest_raises(ValueError, match="AST too deep"):
        f_and.resolve(Data(a=1))

    f_or = F.a == 1
    for _ in range(30):
        f_or = f_or | f_or
    with pytest_raises(ValueError, match="AST too deep"):
        f_or.resolve(Data(a=1))

    f_add = F.a
    for _ in range(30):
        f_add = f_add + f_add
    with pytest_raises(ValueError, match="AST too deep"):
        f_add.resolve(Data(a=1))

    deep_arg = F
    for _ in range(400):
        deep_arg = deep_arg.a
    with pytest_raises(ValueError, match="AST too deep"):
        F.fn(deep_arg).resolve(Data(fn=lambda x: x, a=1))

    f400 = F
    for _ in range(400):
        f400 = f400.a
    assert f400._ast_depth == 400
    assert f400.resolve(Data(a=None)) is None

    f_copied = copy_copy(f400)
    for _ in range(100):
        f_copied = copy_copy(f_copied)
    assert f_copied._ast_depth == 400
    assert f_copied.resolve(Data(a=None)) is None

    f401 = f400.a
    with pytest_raises(ValueError, match="AST too deep"):
        f401.resolve(Data(a=None))
    with pytest_raises(ValueError, match="AST too deep"):
        f401.extract(Data(a=None))


def test_exception_free_cast_func_and_containers():
    assert F.val.cast(int).resolve(Data(val="42")) == 42
    assert F.val.cast(int).resolve(Data(val="abc")) is None
    assert F.val.cast(int).resolve(Data(val=None)) is None
    assert F.val.cast(int).resolve(Data(val=[])) is None
    assert F.items[...].cast(int).resolve(Data(items=["1", "bad", None, "3"])) == [1, None, None, 3]

    def mul_add(x, k, offset=0):
        return x * k + offset

    assert F.val.func(mul_add, 3, offset=1).resolve(Data(val=5)) == 16
    assert F.val.func(functools_partial(mul_add, k=2, offset=3)).resolve(Data(val=4)) == 11

    class Adder:
        def __call__(self, x):
            return x + 100

    assert F.val.func(Adder()).resolve(Data(val=5)) == 105
    assert F.val.func(lambda x: 1 / x).resolve(Data(val=0)) is None
    assert F.missing.func(lambda s: s[::-1]).resolve(Data()) is None

    dd = defaultdict(list)
    assert F["missing"].resolve(dd) is None
    assert F.missing.resolve(dd) is None
    assert len(dd) == 0

    od = OrderedDict([("a", 10)])
    cnt = Counter({"x": 2})
    ud = UserDict({"k": 5})
    cm = ChainMap({"m": 7})
    assert F.a.resolve(od) == 10
    assert F["a"].resolve(od) == 10
    assert F.x.resolve(cnt) == 2
    assert _si(ud, "k") == 5
    assert _si(cm, "m") == 7

    assert F[[1, 2]].resolve({"a": 1}) is None
    assert F[1:3].resolve({"a": 1}) is None
    assert F[-1].resolve([10, 20]) == 20
    assert F[999].resolve([10, 20]) is None
    assert F[0].resolve([]) is None

    with pytest_raises(TypeError):
        F.attr_(123)  # type: ignore[arg-type]

    class BadLen:
        def __len__(self):
            raise RuntimeError("boom")

    assert F.len().resolve(BadLen()) == 0


def test_context_uniqueness_and_builtin_isolation():
    filters = [(F.attr_(f"k_{i}") == f"val_{i}") for i in range(60)]
    combined = filters[0]
    for nxt in filters[1:]:
        combined = combined & nxt
    payload = {f"k_{i}": f"val_{i}" for i in range(60)}
    assert combined.resolve(payload) is True

    re_filters = F.s0.regexp("a") & F.s1.regexp("b") & F.s2.regexp("c") & F.s3.regexp("d") & F.s4.regexp("e")
    assert re_filters.resolve(Data(s0="a", s1="b", s2="c", s3="d", s4="e")) is True

    obj = Data(open=1, fallen=2, ctype=3, talent=4, all=5, any=6)
    f_names = (
        (F.open == 1)
        & (F.fallen == 2)
        & (F.ctype == 3)
        & (F.talent == 4)
        & (F.attr_("all") == 5)
        & (F.attr_("any") == 6)
    )
    assert f_names.resolve(obj) is True

    builtins_mod = sys_modules["builtins"]
    op_mod = sys_modules["operator"]
    saved = (
        builtins_mod.getattr,
        builtins_mod.any,
        builtins_mod.all,
        builtins_mod.len,
        builtins_mod.abs,
        builtins_mod.bool,
        builtins_mod.str,
        op_mod.eq,
        op_mod.lt,
    )
    f_test = (
        (F.a == 1)
        & (F.b < 5)
        & (F.items[...].len() > 0).any()
        & (F.items[...].len() > 0).all()
        & (abs(F.neg) == 3)
        & F.txt.regexp("ok")
    )
    f_test.resolve(Data(a=1, b=2, items=["x"], neg=-3, txt="ok"))

    builtins_mod.getattr = lambda *_, **__: pytest_fail("getattr hijacked")
    builtins_mod.any = lambda *_, **__: pytest_fail("any hijacked")
    builtins_mod.all = lambda *_, **__: pytest_fail("all hijacked")
    builtins_mod.len = lambda *_, **__: pytest_fail("len hijacked")
    builtins_mod.abs = lambda *_, **__: pytest_fail("abs hijacked")
    builtins_mod.bool = lambda *_, **__: pytest_fail("bool hijacked")
    builtins_mod.str = lambda *_, **__: pytest_fail("str hijacked")
    op_mod.eq = lambda *_, **__: pytest_fail("eq hijacked")
    op_mod.lt = lambda *_, **__: pytest_fail("lt hijacked")
    try:
        res = f_test.resolve(Data(a=1, b=2, items=["x"], neg=-3, txt="ok"))
    finally:
        (
            builtins_mod.getattr,
            builtins_mod.any,
            builtins_mod.all,
            builtins_mod.len,
            builtins_mod.abs,
            builtins_mod.bool,
            builtins_mod.str,
            op_mod.eq,
            op_mod.lt,
        ) = saved
    assert res is True


def test_as_extract_and_resolve_with_capture():
    d = Data(zero=0, flag=False, empty="", arr=[], dct={}, none=None, num=5, items=[Data(n="a"), Data(n="b")])
    f = (
        (F.zero.as_("z") == 0)
        & (F.flag.as_("fl") == False)  # noqa: E712
        & (F.empty.as_("em") == "")
        & (F.arr.as_("ar") == [])
        & (F.dct.as_("dc") == {})
        & (F.none.as_("nn") == None)
        & ((F.num.as_("n") + 10).as_("n10") == 15)
    )
    assert f.resolve(d) is True
    assert f.resolve(d) is True
    res, cap = f.resolve_with_capture(d)
    assert res is True
    assert cap == {"z": 0, "fl": False, "em": "", "ar": [], "dc": {}, "nn": None, "n": 5, "n10": 15}
    assert f.extract(d) == cap

    f_fail = (F.num.as_("n") == 999) & (F.zero.as_("z") == 0)
    res_f, cap_f = f_fail.resolve_with_capture(d)
    assert res_f is False
    assert cap_f == {"n": 5}

    f_map = F.items[...].n.as_("names")
    assert f_map.resolve_with_capture(d) == (["a", "b"], {"names": ["a", "b"]})

    f_p = pickle_loads(pickle_dumps(f))
    assert f_p.extract(d) == cap
    assert copy_deepcopy(f).extract(d) == cap


def test_is_and_is_not_with_filters_and_mappings():
    sentinel = object()
    other_sentinel = object()
    d = Data(a=sentinel, b=sentinel, c=other_sentinel, zero=0, one=1, items=[None, 1], m=[[None, sentinel]])

    assert F.a.is_(sentinel).resolve(d) is True
    assert F.a.is_(F.b).resolve(d) is True
    assert F.a.is_(F.c).resolve(d) is False
    assert F.a.is_not(F.c).resolve(d) is True
    assert F.zero.is_(False).resolve(d) is False
    assert F.one.is_(True).resolve(d) is False
    assert F.items[...].is_(None).resolve(d) == [True, False]
    assert F.m[...][...].is_(sentinel).resolve(d) == [[False, True]]
    assert F.a.is_(F.items[...]).resolve(Data(a=sentinel, items=[sentinel, other_sentinel])) == [True, False]


def test_hashing_and_set_dict_safety():
    f1 = F.a == 1
    f2 = F.a == 1
    s = {f1, f2}
    assert f1 in s
    assert f2 in s
    assert (F.a == 1) not in s

    big_set = {(F.a == 1) for _ in range(1000)}
    assert len(big_set) == 1000
    assert (F.a == F.b).resolve(Data(a=1, b=1)) is True

    with pytest_raises(TypeError, match="Use & or \\|"):
        if (F.a == 1) and (F.b == 2):
            pass


def test_native_call_and_call_method():
    users = [Data(name="Alice", age=25, score=10), Data(name="Bob", age=16, score=30)]
    adults = list(filter(F.age >= 18, users))
    assert [u.name for u in adults] == ["Alice"]

    msgs = [Data(text=" hi "), Data(text=" BYE ")]
    assert list(map(F.text.strip(), msgs)) == ["hi", "BYE"]
    assert list(map(F["id"], [{"id": 1}, {"id": 2}])) == [1, 2]
    assert [x["id"] for x in sorted([{"id": 1, "score": 5}, {"id": 2, "score": 1}], key=F["score"])] == [2, 1]
    assert [u.name for u in sorted(users, key=F.score.resolve, reverse=True)] == ["Bob", "Alice"]

    assert F(42) == 42
    assert (F.items[...] > 0)(Data(items=[-1, 2])) == [False, True]
    assert F.text.lower()(Data(text="HELLO")) == "hello"
    assert F.items[...].get_v()(Data(items=[Data(get_v=lambda: 7)])) == [7]
    assert F.missing()(Data()) is None

    fn_dict = {"fn": lambda x: x * 3}
    assert F["fn"].call_(10)(fn_dict) == 30
    assert F.val.call_(1)(Data(val=5)) is None

    factory_obj = Data(get_factory=lambda: lambda x: x + 7)
    assert F.get_factory().call_(5)(factory_obj) == 12

    funcs_obj = Data(funcs=[lambda x: x + 1, lambda x: x + 2])
    assert F.funcs[...].call_(10)(funcs_obj) == [11, 12]
    assert F[...].call_(10)([lambda x: x * 2]) == [20]
    assert F[...](10)._expr == "[_slp(item_1, v0) for item_1 in _it(obj)]" or "obj" in F[...](10)._expr

    with pytest_raises(ValueError, match="Invalid keyword argument name"):
        F.fn.call_(**{"bad key": 1})

    # Positional-only obj parameter in __call__ must not collide with keyword arg named 'obj'
    assert F.fn(obj=42).resolve(Data(fn=lambda *, obj: obj + 1)) == 43
    assert F["fn"].call_(obj=42).resolve({"fn": lambda *, obj: obj * 2}) == 84


def test_dict_and_mixed_structures():
    mixed = Data(meta={"owner": Data(id=7, tags=["vip"])})
    assert F.meta.owner.id.resolve(mixed) == 7
    assert F.meta.owner.tags[...].resolve(mixed) == ["vip"]
    assert F.user.name.resolve({"user": {"name": "Alice"}}) == "Alice"
    assert F.user.name.resolve({"user": None}) is None
    assert F.missing.resolve({}) is None

    assert F.items.resolve({}) is None
    assert F.items.resolve({"items": [1]}) == [1]
    assert F.attr_("resolve").resolve({"resolve": "val"}) == "val"
    assert F.attr_("keys").resolve({"keys": [1, 2]}) == [1, 2]
    assert F.users[...].name.resolve({"users": [{"name": "A"}, {"name": "B"}]}) == ["A", "B"]


def test_pre_serialization_concurrency_and_extract_all():
    f_pre = F.user.tags[...].len().any()
    assert getattr(f_pre, "_compiled_func", None) is None
    assert f_pre._pre

    d = Data(user=Data(tags=["x"]))
    f_copy = copy_copy(f_pre)
    f_deep = copy_deepcopy(f_pre)
    f_pkl = pickle_loads(pickle_dumps(f_pre))
    assert f_copy.resolve(d) is True
    assert f_deep.resolve(d) is True
    assert f_pkl.resolve(d) is True

    f_race = (F.user.id == 1) & (F.user.tags[...].len() > 0).any()
    with ThreadPoolExecutor(max_workers=32) as pool:
        futs = [pool.submit(f_race.resolve, Data(user=Data(id=1, tags=["a"]))) for _ in range(200)]
        results = [fut.result() for fut in futs]
    assert all(r is True for r in results)
    assert f_race._compiled_func is not None

    f_pkl_after = pickle_loads(pickle_dumps(f_race))
    assert f_pkl_after.resolve(Data(user=Data(id=1, tags=["a"]))) is True
    assert extract_all({"id": F.user.id, "const": 99}, Data(user=Data(id=42))) == {"id": 42, "const": 99}
    assert _sg(None, "a") is None


def test_coverage_branches_and_edge_helpers():
    bad = Data(s="abc", n=5)
    assert (F.s <= 5).resolve(bad) is False
    assert (F.s > 5).resolve(bad) is False
    assert (F.s >= 5).resolve(bad) is False
    assert (F.n < "x").resolve(bad) is False

    assert F.missing(k=1).resolve(bad) is None
    assert F.boom(k=0).resolve(Data(boom=lambda k: 1 / k)) is None
    assert F.get_user().name.resolve(Data(get_user=lambda: Data(name="Bob"))) == "Bob"
    assert F.get_user().name.resolve(Data(get_user=lambda: {"name": "Eve"})) == "Eve"

    class BadStr:
        def __str__(self):
            raise RuntimeError("no str")

    assert F.obj.regexp("a").resolve(Data(obj=BadStr())) is None
    assert (F.gen[...] + 0).resolve(Data(gen=(x * 2 for x in range(3)))) == [0, 2, 4]

    f_ext = F.a.as_("a") == 1
    assert f_ext.extract(Data(a=1)) == {"a": 1}
    f_rwc = F.a.as_("a") == 1
    assert f_rwc.resolve_with_capture(Data(a=1)) == (True, {"a": 1})

    m_data = Data(
        x=10,
        matrix=[[1, 2], [3, 4]],
        s_mat=[["a", "b"], ["c"]],
        user=Data(matrix=[[1, 2], [3, 4]]),
    )
    assert (F.user.matrix[...][...] + F.x).resolve(m_data) == [[11, 12], [13, 14]]
    assert (F.user.matrix[...][...] + 1).resolve(m_data) == [[2, 3], [4, 5]]
    assert (F.x + F.user.matrix[...][...]).resolve(m_data) == [[11, 12], [13, 14]]
    assert (F.user.matrix[...][...] & (F.x == 10)).resolve(m_data) == [[True, True], [True, True]]
    assert ((F.x == 10) & F.user.matrix[...][...]).resolve(m_data) == [[1, 2], [3, 4]]
    assert (F.user.matrix[...][...].is_(1)).resolve(m_data) == [[True, False], [False, False]]
    assert (F.user.matrix[...][...].is_(F.x)).resolve(m_data) == [[False, False], [False, False]]
    assert (F.x.is_(F.user.matrix[...][...])).resolve(m_data) == [[False, False], [False, False]]
    assert F.user.matrix[...][...].cast(str).resolve(m_data) == [["1", "2"], ["3", "4"]]
    assert F.user.matrix[...][...].func(lambda v, k=1: v + k, k=2).resolve(m_data) == [[3, 4], [5, 6]]
    assert F.s_mat[...][...].regexp("a").resolve(Data(s_mat=[["a", "b"], ["c"]])) == [[True, False], [False]]
    assert F.user.matrix[...][...].len().resolve(Data(user=Data(matrix=[["ab", "c"]]))) == [[2, 1]]
    assert F.user.matrix[...][...].call_(1).resolve(Data(user=Data(matrix=[[lambda x: x + 1, lambda x: x + 2]]))) == [
        [2, 3]
    ]
    assert F.user.matrix[...][...].call_(k=1).resolve(Data(user=Data(matrix=[[lambda k: k + 5]]))) == [[6]]
    assert F.user.matrix[...][...].call_().resolve(Data(user=Data(matrix=[[lambda: 9]]))) == [[9]]
    assert F.user.matrix[...][...].attr_("v").resolve(Data(user=Data(matrix=[[Data(v=7)]]))) == [[7]]
    assert F.user.matrix[...][...]["k"].resolve(Data(user=Data(matrix=[[{"k": 8}]]))) == [[8]]
    assert F.user.matrix[...][...].k.resolve(Data(user=Data(matrix=[[{"k": 9}]]))) == [[9]]
    assert (F.user.matrix[...][...] == F.matrix[...][...]).resolve(m_data) is True
    assert (F.user.matrix[...][...] & F.matrix[...][...]).resolve(m_data) == [[1, 2], [3, 4]]
    assert (F.user.matrix[...][...] | F.matrix[...][...]).resolve(m_data) == [[1, 2], [3, 4]]
    assert (F.user.matrix[...][...] > 0).resolve(m_data) == [[True, True], [True, True]]
    assert F.user.s_mat[...][...].regexp("a").resolve(Data(user=Data(s_mat=[["a", "b"]]))) == [[True, False]]
    assert F.user.matrix[...][...].cast(str).resolve(m_data) == [["1", "2"], ["3", "4"]]
    assert repr(F.a == 1) == "<JitFilter: (F.a == 1)>"
    assert (F.user.val.as_("v") == 1).resolve(Data(user=Data(val=1))) is True
    assert ((F.user.val == 1) & (F.user.items[...] == 1)).resolve(Data(user=Data(val=1, items=[1, 2]))) == [True, False]
    assert ((F.user.val == 1) | (F.user.items[...] == 2)).resolve(Data(user=Data(val=0, items=[1, 2]))) == [False, True]
    assert ((F.user.items[...] == 1) | (F.user.val == 1)).resolve(Data(user=Data(val=1, items=[0, 2]))) == [True, True]
    assert ((F.user.items[...] == 1) & (F.user.val == 1)).resolve(Data(user=Data(val=1, items=[1, 2]))) == [True, False]


def test_short_circuit_with_pre_hoisting():
    prop_calls = 0

    class GuardedObj:
        def __init__(self, guard: bool, ok: bool = False):
            self.guard = guard
            self.ok = ok
            self.a = 1

        @property
        def expensive(self):
            nonlocal prop_calls
            prop_calls += 1
            return {"items": [1, 2]}

        def side_effect(self):
            nonlocal prop_calls
            prop_calls += 1
            return 1

    # 1. Walrus / mapping _pre on right side of & and |
    f_and = (F.guard == True) & (F.expensive.items[...] > 0).any()  # noqa: E712
    assert f_and.resolve(GuardedObj(guard=False)) is False
    assert prop_calls == 0
    assert f_and.resolve(GuardedObj(guard=True)) is True
    assert prop_calls == 1

    prop_calls = 0
    f_or = (F.guard == True) | (F.expensive.items[...] > 0).any()  # noqa: E712
    assert f_or.resolve(GuardedObj(guard=True)) is True
    assert prop_calls == 0
    assert f_or.resolve(GuardedObj(guard=False)) is True
    assert prop_calls == 1

    # 2. Reflected logic (sw=True) with _pre on right side
    prop_calls = 0
    f_rand = False & (F.expensive.items[...] > 0).any()
    assert f_rand.resolve(GuardedObj(guard=True)) is False
    assert prop_calls == 0

    f_ror = True | (F.expensive.items[...] > 0).any()
    assert f_ror.resolve(GuardedObj(guard=True)) is True
    assert prop_calls == 0

    # 3. >60 parentheses hoisting on right side of & / |
    f_deep = F.side_effect() == 1
    for _ in range(35):
        f_deep = f_deep & (F.a == 1)
    prop_calls = 0
    f_deep_and = (F.guard == True) & f_deep  # noqa: E712
    assert f_deep_and.resolve(GuardedObj(guard=False)) is False
    assert prop_calls == 0
    assert f_deep_and.resolve(GuardedObj(guard=True)) is True
    assert prop_calls == 1

    prop_calls = 0
    f_deep_rand = False & f_deep
    assert f_deep_rand.resolve(GuardedObj(guard=False)) is False
    assert prop_calls == 0

    # 4. No .as_() capture leak when right branch is short-circuited
    f_cap_sc = (F.ok == True) & F.user.profile.as_("prof").a.items[...].name.any()  # noqa: E712
    res_skip, cap_skip = f_cap_sc.resolve_with_capture(
        {"ok": False, "user": {"profile": {"a": {"items": [{"name": "x"}]}}}}
    )
    assert res_skip is False
    assert cap_skip == {}
    assert f_cap_sc.extract({"ok": False, "user": {"profile": {"a": {"items": [{"name": "x"}]}}}}) == {}

    res_hit, cap_hit = f_cap_sc.resolve_with_capture(
        {"ok": True, "user": {"profile": {"a": {"items": [{"name": "x"}]}}}}
    )
    assert res_hit is True
    assert cap_hit == {"prof": {"a": {"items": [{"name": "x"}]}}}

    # 5. Serialization (copy, deepcopy, pickle) of nested _ev subfilters
    assert copy_copy(f_cap_sc).resolve_with_capture(
        {"ok": True, "user": {"profile": {"a": {"items": [{"name": "x"}]}}}}
    ) == (True, {"prof": {"a": {"items": [{"name": "x"}]}}})
    assert copy_deepcopy(f_cap_sc).resolve_with_capture(
        {"ok": False, "user": {"profile": {"a": {"items": [{"name": "x"}]}}}}
    ) == (False, {})
    assert pickle_loads(pickle_dumps(f_cap_sc)).resolve_with_capture(
        {"ok": True, "user": {"profile": {"a": {"items": [{"name": "x"}]}}}}
    ) == (True, {"prof": {"a": {"items": [{"name": "x"}]}}})


def test_array_like_falsy_iterables_and_raising_comparisons():
    class ArrayLike:
        def __init__(self, data):
            self.data = data

        def __iter__(self):
            return iter(self.data)

        def __bool__(self):
            raise ValueError("The truth value of an array with more than one element is ambiguous")

    class FalsyIterable:
        def __init__(self, data):
            self.data = data

        def __iter__(self):
            return iter(self.data)

        def __bool__(self):
            return False

    class RaisingCmp:
        def __lt__(self, other):
            raise ValueError("ambiguous comparison")

        def __le__(self, other):
            raise RuntimeError("boom")

        def __gt__(self, other):
            raise ValueError("ambiguous comparison")

        def __ge__(self, other):
            raise RuntimeError("boom")

        def __contains__(self, item):
            raise ValueError("ambiguous contains")

    arr_payload = {"arr": ArrayLike([1, 2, 3])}
    assert (F.arr[...] > 1).resolve(arr_payload) == [False, True, True]
    assert (F.arr[...] > 2).any().resolve(arr_payload) is True
    assert (F.arr[...] > 0).all().resolve(arr_payload) is True

    falsy_payload = {"arr": FalsyIterable([10, 20])}
    assert (F.arr[...] > 15).resolve(falsy_payload) == [False, True]

    # None and non-iterables still fall back safely via except TypeError -> _it()
    assert (F.arr[...] > 1).resolve({"arr": None}) == []
    assert (F.arr[...] > 1).resolve({"arr": 123}) == []

    rc = Data(v=RaisingCmp())
    assert (F.v < 1).resolve(rc) is False
    assert (F.v <= 1).resolve(rc) is False
    assert (F.v > 1).resolve(rc) is False
    assert (F.v >= 1).resolve(rc) is False
    assert F.v.contains(1).resolve(rc) is False
    assert F.x.in_(RaisingCmp()).resolve(Data(x=1)) is False


def test_as_capture_safety_and_validation():
    for bad_name in (123, None, object(), ["a"]):
        with pytest_raises(TypeError, match="Capture name must be a string"):
            F.a.as_(bad_name)  # type: ignore[arg-type]

    class EvilStr(str):
        def __repr__(self):
            return "'x'), print('INJECTED'), _ca(_cap, 'y'"

    f_evil = F.a.as_(EvilStr("safe_key")) == 42
    assert f_evil.resolve_with_capture(Data(a=42)) == (True, {"safe_key": 42})
    assert type(next(iter(f_evil.extract(Data(a=42)).keys()))) is str

    special_names = ["ключ", "a'b\"c", "line\nbreak", "a) or (1"]
    for name in special_names:
        f_sp = F.a.as_(name) == 1
        assert f_sp.resolve_with_capture(Data(a=1)) == (True, {name: 1})
        assert pickle_loads(pickle_dumps(f_sp)).extract(Data(a=1)) == {name: 1}
        assert copy_deepcopy(f_sp).extract(Data(a=1)) == {name: 1}


def test_identifier_validation_and_unicode_attrs():
    for bad_attr in ("for", "True", "None", "lambda", "import", "a\n", "123", "bad-name"):
        with pytest_raises(ValueError, match="Invalid attribute name"):
            getattr(F, bad_attr)

    for bad_kw in ("for", "True", "None", "lambda", "a\n", "bad key"):
        with pytest_raises(ValueError, match="Invalid keyword argument name"):
            F.fn(**{bad_kw: 1})
        with pytest_raises(ValueError, match="Invalid keyword argument name"):
            F.fn.func(lambda *_args, **_kw: 1, **{bad_kw: 1})

    # Valid unicode identifiers and escaped attr_ names still work
    assert F.имя.resolve({"имя": "Алиса"}) == "Алиса"
    assert F.fn(имя="Боб").resolve(Data(fn=lambda **kw: kw["имя"])) == "Боб"
    assert F.attr_("for").resolve({"for": 123}) == 123
    assert F.attr_("a\n").resolve({"a\n": 456}) == 456


def test_typed_f_slots_and_package_version():
    assert isinstance(__version__, str)
    assert __version__ == "1.0.0"

    class UserModel:
        age: int

        def __init__(self, age: int):
            self.age = age

    tf = create_typed_f(UserModel)
    assert isinstance(tf, TypedF)
    assert not hasattr(tf, "__dict__")
    f_typed = tf.age >= 18
    assert f_typed.resolve(UserModel(20)) is True
    assert pickle_loads(pickle_dumps(f_typed)).resolve(UserModel(15)) is False
    assert copy_deepcopy(f_typed).resolve(UserModel(25)) is True
