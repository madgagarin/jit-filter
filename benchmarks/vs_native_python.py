# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Copyright (c) 2025-2026 Dmitry Gagarin aka madgagarin

from operator import attrgetter, itemgetter
from time import perf_counter
from typing import Any

from jit_filter import F


class LineItem:
    __slots__ = ("price", "qty", "sku")

    def __init__(self, sku: str, price: float, qty: int) -> None:
        self.sku = sku
        self.price = price
        self.qty = qty


class Order:
    __slots__ = ("id", "items", "score", "user")

    def __init__(self, oid: int, user: dict[str, Any], items: list[LineItem], score: int) -> None:
        self.id = oid
        self.user = user
        self.items = items
        self.score = score


def manual_unified_safe(record: Any) -> bool:
    u = record.get("user") if isinstance(record, dict) else getattr(record, "user", None)
    age = u.get("age") if isinstance(u, dict) else getattr(u, "age", None)
    try:
        ok_age = bool(age >= 18)
    except Exception:
        return False
    if not ok_age:
        return False
    role = u.get("role") if isinstance(u, dict) else getattr(u, "role", None)
    return role == "admin"


def manual_dict_unsafe(record: dict[str, Any]) -> bool:
    u = record.get("user")
    return isinstance(u, dict) and u.get("age", 0) >= 18 and u.get("role") == "admin"


def manual_items_any_safe(order: Any) -> bool:
    items = order.get("items") if isinstance(order, dict) else getattr(order, "items", None)
    if items is None:
        return False
    try:
        it = iter(items)
    except TypeError:
        return False
    for x in it:
        price = x.get("price") if isinstance(x, dict) else getattr(x, "price", None)
        try:
            if bool(price > 100):
                return True
        except Exception:
            continue
    return False


def run_benchmarks() -> None:
    dict_records = [
        {"id": i, "user": {"age": 15 + (i % 20), "role": "admin" if i % 5 == 0 else "member"}} for i in range(1000)
    ]
    orders = [
        Order(
            oid=i,
            user={"age": 15 + (i % 20), "role": "admin" if i % 5 == 0 else "member"},
            items=[LineItem("A", 50.0, 1), LineItem("B", 120.0 if i % 3 == 0 else 80.0, 2)],
            score=(i * 37) % 1000,
        )
        for i in range(1000)
    ]
    rounds = 200
    total_evals = len(dict_records) * rounds

    print(f"=== JIT-Filter vs Native Python ({total_evals:,} evaluations per scenario) ===\n")

    # 1. Nested dict/object query vs hand-written functions
    f_query = (F.user.age >= 18) & (F.user.role == "admin")
    f_query.resolve(dict_records[0])
    fn_resolve = f_query.resolve

    t0 = perf_counter()
    for _ in range(rounds):
        c1 = [r for r in dict_records if manual_dict_unsafe(r)]
    t_unsafe = perf_counter() - t0

    t0 = perf_counter()
    for _ in range(rounds):
        c2 = [r for r in dict_records if manual_unified_safe(r)]
    t_safe = perf_counter() - t0

    t0 = perf_counter()
    for _ in range(rounds):
        c3 = [r for r in dict_records if fn_resolve(r)]
    t_jit_resolve = perf_counter() - t0

    t0 = perf_counter()
    for _ in range(rounds):
        c4 = [r for r in dict_records if f_query(r)]
    t_jit_call = perf_counter() - t0

    assert len(c1) == len(c2) == len(c3) == len(c4)
    print("1. Nested Dict Query: (F.user.age >= 18) & (F.user.role == 'admin')")
    print(f"   Hand-written unsafe dict-only fn: {t_unsafe:.4f}s ({total_evals / t_unsafe:,.0f} ops/s)")
    print(f"   Hand-written unified safe fn:     {t_safe:.4f}s ({total_evals / t_safe:,.0f} ops/s)")
    print(
        f"   jit-filter (f.resolve):           {t_jit_resolve:.4f}s "
        f"({total_evals / t_jit_resolve:,.0f} ops/s | {t_safe / t_jit_resolve:.0%} of hand-written safe speed)"
    )
    print(f"   jit-filter (f(obj) __call__):     {t_jit_call:.4f}s ({total_evals / t_jit_call:,.0f} ops/s)\n")

    # 2. Sequence mapping + .any() vs hand-written safe loop
    f_items = (F.items[...].price > 100).any()
    f_items.resolve(orders[0])
    fn_items = f_items.resolve

    t0 = perf_counter()
    for _ in range(rounds):
        m1 = [o for o in orders if manual_items_any_safe(o)]
    t_m_items = perf_counter() - t0

    t0 = perf_counter()
    for _ in range(rounds):
        m2 = [o for o in orders if fn_items(o)]
    t_j_items = perf_counter() - t0

    assert len(m1) == len(m2)
    print("2. Nested Sequence Mapping: (F.items[...].price > 100).any()")
    print(f"   Hand-written safe loop:           {t_m_items:.4f}s ({total_evals / t_m_items:,.0f} ops/s)")
    print(
        f"   jit-filter (f.resolve):           {t_j_items:.4f}s "
        f"({total_evals / t_j_items:,.0f} ops/s | {t_m_items / t_j_items:.0%} of hand-written safe speed)\n"
    )

    # 3. Extraction with sorted() and map() vs operator.attrgetter / itemgetter
    ag_score = attrgetter("score")
    f_score = F.score
    f_score.resolve(orders[0])

    t0 = perf_counter()
    for _ in range(rounds):
        sorted(orders, key=ag_score)
    t_ag = perf_counter() - t0

    t0 = perf_counter()
    for _ in range(rounds):
        sorted(orders, key=f_score.resolve)
    t_fscore = perf_counter() - t0

    ig_id = itemgetter("id")
    f_id = F["id"]
    f_id.resolve(dict_records[0])

    t0 = perf_counter()
    for _ in range(rounds):
        list(map(ig_id, dict_records))
    t_ig = perf_counter() - t0

    t0 = perf_counter()
    for _ in range(rounds):
        list(map(f_id.resolve, dict_records))
    t_fid = perf_counter() - t0

    print("3. Stdlib Callbacks (sorted / map)")
    print(f"   sorted(orders, key=attrgetter):   {t_ag:.4f}s vs key=F.score.resolve: {t_fscore:.4f}s")
    print(f"   map(itemgetter('id'), dicts):     {t_ig:.4f}s vs map(F['id'].resolve): {t_fid:.4f}s\n")

    # 4. Single-pass filter + capture
    f_cap = (F.user.age.as_("age") >= 18) & (F.user.role.as_("role") == "admin")
    f_cap.resolve_with_capture(dict_records[0])
    t0 = perf_counter()
    for _ in range(rounds):
        for r in dict_records:
            f_cap.resolve_with_capture(r)
    t_cap = perf_counter() - t0
    print("4. Single-Pass Filter + Capture: expr.resolve_with_capture(record)")
    print(f"   jit-filter resolve_with_capture:  {t_cap:.4f}s ({total_evals / t_cap:,.0f} ops/s)")


if __name__ == "__main__":
    run_benchmarks()
