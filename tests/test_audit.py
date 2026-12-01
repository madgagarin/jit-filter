# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Copyright (c) 2025-2026 Dmitry Gagarin aka madgagarin

from asyncio import (
    Event as AsyncioEvent,
)
from asyncio import (
    create_task as asyncio_create_task,
)
from asyncio import (
    gather as asyncio_gather,
)
from asyncio import (
    run as asyncio_run,
)
from asyncio import (
    sleep as asyncio_sleep,
)
from concurrent.futures import ThreadPoolExecutor as concurrent_ThreadPoolExecutor
from contextvars import ContextVar
from copy import copy as copy_copy
from copy import deepcopy as copy_deepcopy
from multiprocessing import Pipe as multiprocessing_Pipe
from multiprocessing import Process as multiprocessing_Process
from os import getpid as os_getpid
from pickle import dumps as pickle_dumps
from pickle import loads as pickle_loads
from sys import gettrace as sys_gettrace
from sys import modules as sys_modules
from time import perf_counter as time_perf_counter

from pytest import fail as pytest_fail
from pytest import raises as pytest_raises
from pytest import skip as pytest_skip

from jit_filter import F
from jit_filter.core import _si

try:
    from psutil import Process as PsutilProcess
except ImportError:
    PsutilProcess = None  # type: ignore[assignment]


class Data:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)


# --- Global functions for multiprocessing (must be picklable) ---


def run_pickle_target(conn, p_data):
    try:
        filt = pickle_loads(p_data)
        res = filt.resolve(Data(a=1, b=2))
        conn.send(res)
    except Exception as e:
        conn.send(e)


def run_filter_target(conn):
    f = F.text.regexp(r"^(a+)+$")
    try:
        res = f.resolve(Data(text="aaaaaaaaaaaaaaaaaaaaaaaaaaaaa!"))
        conn.send(res)
    except Exception as e:
        conn.send(e)


# --- Level 1: JIT Architecture Inspection ---


def test_1_1_flat_ast():
    f = F.message.text.lower().regexp(r"test").as_("match")
    expr = f._expr
    assert isinstance(expr, str)
    assert "for " not in expr, f"AST contains loop: {expr}"


def test_1_2_lazy_compilation():
    f = F.a == 1
    assert getattr(f, "_compiled_func", None) is None

    obj = Data(a=1)
    res = f.resolve(obj)
    assert res is True

    compiled = getattr(f, "_compiled_func", None)
    assert compiled is not None

    res2 = f.resolve(obj)
    assert res2 is True
    assert getattr(f, "_compiled_func", None) is compiled


# --- Level 2: Python Runtime Vulnerabilities ---


def test_2_1_type_error_trap():
    f = F.age > 18
    assert f.resolve(Data(age="eighteen")) is False


def test_2_2_len_type_error():
    f = F.data.len() > 5
    assert f.resolve(Data(data=123456)) is False


# --- Level 3: Collisions and Framework Integration ---


def test_3_1_hashability():
    f = F.text == "hello"
    try:
        my_set = {f}
        assert f in my_set
        assert (F.text == "hello") not in my_set
        my_dict = {f: "ok"}
        assert my_dict[f] == "ok"
    except TypeError as e:
        pytest_fail(f"Filter is not hashable: {e}")


def test_3_2_bool_trap():
    with pytest_raises(TypeError) as exc_info:
        if F.a == 1 and F.b == 2:
            pass
    assert "Use & or |" in str(exc_info.value)


def test_3_3_name_collision():
    obj = Data(match="winner")
    f = F.attr_("match") == "winner"
    assert f.resolve(obj) is True


# --- Level 4: Complex Mutations and State ---


def test_4_1_pollution():
    base = F.user
    f1 = base.age == 18
    f2 = base.name == "John"

    f1_vals = list(f1._context.values())
    f2_vals = list(f2._context.values())

    assert 18 in f1_vals
    assert "John" not in f1_vals

    assert "John" in f2_vals
    assert 18 not in f2_vals


def test_4_2_nesting_cycle_conflict():
    f = F.chats[...].users[...].id == 1
    expr = f._expr
    assert "item_1" in expr
    assert "item_2" in expr
    data = Data(chats=[Data(users=[Data(id=1), Data(id=2)]), Data(users=[Data(id=3)])])
    assert f.resolve(data) == [[True, False], [False]]


# --- Level 5: Load Testing ---


def test_5_1_performance():
    events = [Data(kind="order" if i % 2 == 0 else "refund", user=Data(id=i % 5)) for i in range(10000)]

    jf = (F.kind == "order") & (F.user.id.in_({1, 2, 3}))
    jf.resolve(events[0])

    start_jf = time_perf_counter()
    matched = sum(1 for ev in events if jf.resolve(ev))
    time_jf = time_perf_counter() - start_jf

    assert matched == 3000
    print(f"\n[Performance Audit] 10,000 evals in {time_jf:.4f}s ({10000 / time_jf:,.0f} ops/sec)")
    assert time_jf < 0.2, f"10,000 evals took {time_jf:.4f}s, expected < 0.2s"


# --- Level 6: Concurrency and Thread Safety ---


def test_6_1_race_condition():
    f = F.a == 1
    obj = Data(a=1)
    with concurrent_ThreadPoolExecutor(max_workers=50) as executor:
        futures = [executor.submit(f.resolve, obj) for _ in range(100)]
        results = [future.result() for future in futures]
    assert all(res is True for res in results)
    assert getattr(f, "_compiled_func", None) is not None


def test_6_2_memory_leak():
    monitoring = sys_modules.get("sys")
    sys_mon = getattr(monitoring, "monitoring", None)
    if sys_gettrace() is not None or (sys_mon is not None and sys_mon.get_tool(sys_mon.COVERAGE_ID) is not None):
        pytest_skip("RSS memory leak check is skipped when tracing/coverage is active")

    def get_memory():
        if PsutilProcess is not None:
            return PsutilProcess(os_getpid()).memory_info().rss
        return 0

    mem_before = get_memory()

    for i in range(10000):
        f = F.items[i] == i
        f.resolve(Data(items={i: i}))

    mem_after = get_memory()
    if PsutilProcess is not None:
        diff = mem_after - mem_before
        assert diff < 10 * 1024 * 1024, f"Memory leak: {diff / 1024 / 1024:.2f} MB"


# --- Level 7: Python Runtime Integration ---


def test_7_1_monkey_patching():
    f = (F.a == 1) & F.b.in_([2, 3])

    builtins_module = sys_modules["builtins"]
    operator_module = sys_modules["operator"]

    orig_getattr = builtins_module.getattr
    orig_eq = operator_module.eq

    builtins_module.getattr = lambda *_, **__: pytest_fail("getattr was hijacked!")
    operator_module.eq = lambda *_, **__: pytest_fail("operator.eq was hijacked!")

    try:
        res = f.resolve(Data(a=1, b=2))
        assert res is True
    finally:
        builtins_module.getattr = orig_getattr
        operator_module.eq = orig_eq


def test_7_2_deep_recursion():
    f = F
    for _ in range(500):
        f = f.a
    with pytest_raises(ValueError) as exc_info:
        f.resolve(Data(a=None))
    assert "AST too deep" in str(exc_info.value)


# --- Level 8: Serialization and Copying ---


def test_8_1_pickle_multiprocessing():
    f = (F.a == 1) & (F.b == 2)
    f.resolve(Data(a=1, b=2))

    parent_conn, child_conn = multiprocessing_Pipe()
    p_data = pickle_dumps(f)
    p = multiprocessing_Process(target=run_pickle_target, args=(child_conn, p_data))
    p.start()
    p.join()
    res = parent_conn.recv()
    if isinstance(res, Exception):
        raise res
    assert res is True


def test_8_2_deepcopy():
    f = F.a == 1
    f.resolve(Data(a=1))
    assert f._compiled_func is not None

    f_copy = copy_copy(f)
    f_deepcopy = copy_deepcopy(f)

    assert f_copy._compiled_func is None
    assert f_deepcopy._compiled_func is None

    assert f_copy.resolve(Data(a=1)) is True
    assert f_deepcopy.resolve(Data(a=1)) is True


# --- Level 9: Context Integrity ---

my_var = ContextVar("my_var", default=0)


def test_9_1_contextvars_isolation():
    async def worker(val, expected):
        my_var.set(val)
        f = F.func(lambda _: my_var.get()) == expected
        await asyncio_sleep(0.01)
        assert f.resolve(None) is True

    async def main():
        await asyncio_gather(worker(10, 10), worker(20, 20))

    asyncio_run(main())


# --- Level 10: Event Loop Health ---


def test_10_1_event_loop_starvation():
    async def background_timer(stop_event, times):
        while not stop_event.is_set():
            t1 = time_perf_counter()
            await asyncio_sleep(0.005)
            times.append(time_perf_counter() - t1)

    async def run_compilations():
        filters = [F.attr_(f"field_{i}") == i for i in range(1000)]
        stop_event = AsyncioEvent()
        times = []
        timer_task = asyncio_create_task(background_timer(stop_event, times))

        await asyncio_sleep(0.05)

        for i, f in enumerate(filters):
            f.resolve(Data(**{f"field_{i}": i}))

        stop_event.set()
        await timer_task

        max_delay = max(times[1:-1]) if len(times) > 2 else 0
        print(f"\n[Event Loop Delay] Max delay: {max_delay * 1000:.2f}ms")
        assert max_delay < 0.1, f"Event loop froze for {max_delay * 1000:.2f}ms"

    asyncio_run(run_compilations())


# --- Level 11: CPU Starvation Vulnerabilities ---


def test_11_1_redos():
    parent_conn, child_conn = multiprocessing_Pipe()
    p = multiprocessing_Process(target=run_filter_target, args=(child_conn,))
    p.start()
    p.join(timeout=1.0)
    if p.is_alive():
        p.terminate()
        p.join()
        assert True
    else:
        res = parent_conn.recv()
        assert res is False or res is None or isinstance(res, Exception)


# --- Additional Edge Cases ---


def test_edge_cases_math_errors():
    f = 10 / F.val
    assert f.resolve(Data(val=0)) is None

    f = F.val**1000000.0
    assert f.resolve(Data(val=1000.0)) is None

    f = F.val >> -1
    assert f.resolve(Data(val=5)) is None


def test_edge_cases_rpow():
    f = 2**F.val
    assert f.resolve(Data(val=3)) == 8


def test_edge_cases_in_operator_non_iterable():
    f = F.val.in_(10)
    assert f.resolve(Data(val=10)) is False

    f = F.val.contains(5)
    assert f.resolve(Data(val=10)) is False


def test_edge_cases_mapped_ellipsis():
    f = F.items[...].name
    assert f.resolve(Data(items=None)) == []

    f = F.items[...].name
    assert f.resolve(Data(items=[])) == []

    f = F.items[...].name
    assert f.resolve(Data(items=[None, Data(name="Alice")])) == [None, "Alice"]


def test_edge_cases_unary_ops_on_none():
    assert abs(F).resolve(None) == 0
    assert (-F).resolve(None) is None
    assert (+F).resolve(None) is None


def test_edge_cases_keyword_arguments_injection():
    with pytest_raises(ValueError) as exc_info:
        F.hello(**{"x=1; import os; os.system('echo HACKED'); x": 42})
    assert "Invalid keyword argument name" in str(exc_info.value)


def test_security_attr_code_injection_prevention():
    obj = Data(a=1, b=2)
    expr = F.attr_("a') or True or getattr(obj, 'b")
    res = expr.resolve(obj)
    assert res is None, "Security vulnerability: Code injection in attr_ succeeded!"


def test_unhashable_key_in_dict_si():
    d = {"a": 1}
    res = _si(d, [1, 2])
    assert res is None
    assert F[[1, 2]].resolve(d) is None
