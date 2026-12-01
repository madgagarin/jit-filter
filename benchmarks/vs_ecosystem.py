# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Copyright (c) 2025-2026 Dmitry Gagarin aka madgagarin

from time import perf_counter
from typing import Any

from jit_filter import F

try:
    from jmespath import compile as jmespath_compile
except ImportError:
    jmespath_compile = None  # type: ignore[assignment]

try:
    from glom import T as GlomT
    from glom import glom as glom_eval
except ImportError:
    GlomT = None  # type: ignore[assignment]
    glom_eval = None  # type: ignore[assignment]

try:
    from magic_filter import F as MagicF
except ImportError:
    MagicF = None  # type: ignore[assignment]


class Customer:
    __slots__ = ("id", "tier")

    def __init__(self, cid: int, tier: str) -> None:
        self.id = cid
        self.tier = tier


class OrderItem:
    __slots__ = ("qty", "sku")

    def __init__(self, sku: str, qty: int) -> None:
        self.sku = sku
        self.qty = qty


class Order:
    __slots__ = ("code", "customer", "items", "total")

    def __init__(self, customer: Customer, total: int, code: str, items: list[OrderItem]) -> None:
        self.customer = customer
        self.total = total
        self.code = code
        self.items = items


def _report_row(label: str, elapsed: float, jit_elapsed: float, iterations: int) -> None:
    ratio = elapsed / jit_elapsed
    print(
        f"   {label:28s} {elapsed:.4f}s ({iterations / elapsed:>10,.0f} ops/s)  -> jit-filter is {ratio:5.2f}x faster"
    )


def run_ecosystem_benchmarks() -> None:
    if jmespath_compile is None and glom_eval is None and MagicF is None:
        print('Install optional benchmark packages first: pip install -e ".[bench]"')
        return

    iterations = 50_000
    dict_payload: dict[str, Any] = {
        "user": {"age": 25, "role": "admin"},
        "items": [{"sku": "A1", "qty": 2}, {"sku": "B2", "qty": 5}],
    }
    order_obj = Order(
        customer=Customer(42, "gold"),
        total=250,
        code="ORD-2026-OK",
        items=[OrderItem("A1", 2), OrderItem("B2", 5)],
    )

    print(f"=== JIT-Filter vs Python Query Ecosystem ({iterations:,} evaluations per scenario) ===\n")

    # Scenario 1: Nested Dict Query
    print("1. Nested Dict Query: user.age >= 18 and user.role == 'admin'")
    jf_dict = (F.user.age >= 18) & (F.user.role == "admin")
    jf_dict.resolve(dict_payload)
    jf_dict_fn = jf_dict.resolve

    t0 = perf_counter()
    for _ in range(iterations):
        jf_dict_fn(dict_payload)
    t_jf1 = perf_counter() - t0
    print(f"   {'jit-filter':28s} {t_jf1:.4f}s ({iterations / t_jf1:>10,.0f} ops/s)  [baseline]")

    if jmespath_compile is not None:
        jm_expr = jmespath_compile("user.age >= `18` && user.role == 'admin'")
        assert jm_expr.search(dict_payload) is True
        t0 = perf_counter()
        for _ in range(iterations):
            jm_expr.search(dict_payload)
        _report_row("jmespath (compiled)", perf_counter() - t0, t_jf1, iterations)

    if glom_eval is not None and GlomT is not None:
        glom_spec1 = {"age": "user.age", "role": "user.role"}
        t0 = perf_counter()
        for _ in range(iterations):
            res_g1 = glom_eval(dict_payload, glom_spec1)
            _ = res_g1["age"] >= 18 and res_g1["role"] == "admin"
        _report_row("glom (dict spec)", perf_counter() - t0, t_jf1, iterations)

    if MagicF is not None:
        mf_dict = (MagicF["user"]["age"] >= 18) & (MagicF["user"]["role"] == "admin")
        assert mf_dict.resolve(dict_payload) is True
        t0 = perf_counter()
        for _ in range(iterations):
            mf_dict.resolve(dict_payload)
        _report_row("magic-filter (dict[])", perf_counter() - t0, t_jf1, iterations)

    # Scenario 2: Nested Object Query + String Method
    print("\n2. Nested Object Query: customer.tier == 'gold' & total >= 100 & code.startswith('ORD-')")
    jf_obj = (F.customer.tier == "gold") & (F.total >= 100) & F.code.startswith("ORD-")
    assert jf_obj.resolve(order_obj) is True
    jf_obj_fn = jf_obj.resolve

    t0 = perf_counter()
    for _ in range(iterations):
        jf_obj_fn(order_obj)
    t_jf2 = perf_counter() - t0
    print(f"   {'jit-filter':28s} {t_jf2:.4f}s ({iterations / t_jf2:>10,.0f} ops/s)  [baseline]")

    if glom_eval is not None and GlomT is not None:
        glom_spec2 = {"tier": "customer.tier", "total": "total", "ok": GlomT.code.startswith("ORD-")}
        t0 = perf_counter()
        for _ in range(iterations):
            res_g2 = glom_eval(order_obj, glom_spec2)
            _ = res_g2["tier"] == "gold" and res_g2["total"] >= 100 and res_g2["ok"]
        _report_row("glom (object + T spec)", perf_counter() - t0, t_jf2, iterations)

    if MagicF is not None:
        mf_obj = (MagicF.customer.tier == "gold") & (MagicF.total >= 100) & MagicF.code.startswith("ORD-")
        assert mf_obj.resolve(order_obj) is True
        t0 = perf_counter()
        for _ in range(iterations):
            mf_obj.resolve(order_obj)
        _report_row("magic-filter", perf_counter() - t0, t_jf2, iterations)

    # Scenario 3: Sequence Projection (items[*].sku)
    print("\n3. Sequence Field Projection: items[*].sku on nested dict")
    jf_proj = F.items[...].sku
    assert jf_proj.resolve(dict_payload) == ["A1", "B2"]
    jf_proj_fn = jf_proj.resolve

    t0 = perf_counter()
    for _ in range(iterations):
        jf_proj_fn(dict_payload)
    t_jf3 = perf_counter() - t0
    print(f"   {'jit-filter':28s} {t_jf3:.4f}s ({iterations / t_jf3:>10,.0f} ops/s)  [baseline]")

    if jmespath_compile is not None:
        jm_proj = jmespath_compile("items[*].sku")
        assert jm_proj.search(dict_payload) == ["A1", "B2"]
        t0 = perf_counter()
        for _ in range(iterations):
            jm_proj.search(dict_payload)
        _report_row("jmespath (items[*].sku)", perf_counter() - t0, t_jf3, iterations)

    if glom_eval is not None and GlomT is not None:
        glom_proj = ("items", [GlomT["sku"]])
        assert glom_eval(dict_payload, glom_proj) == ["A1", "B2"]
        t0 = perf_counter()
        for _ in range(iterations):
            glom_eval(dict_payload, glom_proj)
        _report_row("glom (('items', [T['sku']]))", perf_counter() - t0, t_jf3, iterations)

    if MagicF is not None:
        print(f"   {'magic-filter':28s} (n/a: does not support items[*].sku projection)")


if __name__ == "__main__":
    run_ecosystem_benchmarks()
