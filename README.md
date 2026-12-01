<div align="center">

# JIT-Filter

**Lazy JIT-compiled object and dictionary query, filtering, and extraction engine for Python 3.11+.**

[![CI](https://github.com/madgagarin/jit-filter/actions/workflows/tests.yml/badge.svg)](https://github.com/madgagarin/jit-filter/actions/workflows/tests.yml)
[![PyPI version](https://img.shields.io/pypi/v/jit-filter.svg)](https://pypi.org/project/jit-filter/)
[![Python versions](https://img.shields.io/pypi/pyversions/jit-filter.svg)](https://pypi.org/project/jit-filter/)
[![Dependencies: Zero](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](https://github.com/madgagarin/jit-filter/blob/main/pyproject.toml)
[![Typing: Typed](https://img.shields.io/badge/typing-typed-blue.svg)](https://github.com/madgagarin/jit-filter/blob/main/jit_filter/py.typed)
[![License: MPL-2.0](https://img.shields.io/github/license/madgagarin/jit-filter.svg)](https://github.com/madgagarin/jit-filter/blob/main/LICENSE)

<p align="center">
  <strong>English</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/README.md">Русский</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/README.md">Español</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/README.md">简体中文</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/README.md">हिन्दी</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/README.md">日本語</a>
</p>

<p align="center">
  <strong>README</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/GUIDE.md">API Guide</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/COMPARISON.md">Comparison</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md">Changelog</a>
</p>

</div>

> **Note:** Building Telegram bots with **aiogram 3.x**? Check out [`wonder-filter`](https://github.com/madgagarin/wonder-filter) — our companion adapter providing drop-in `magic-filter` compatibility and single-pass `.as_()` handler DI injection.

---

## Why JIT-Filter?

Filtering and extracting data from nested Python structures usually forces a trade-off between ergonomics and speed:

* **Hand-written `lambda`s** are fast, but brittle on `None` or mixed `dict`/`object` payloads, cannot be serialized with `pickle`, cannot be composed with `&` / `|` / `~`, and show up as opaque `<lambda>` in logs.
* **Declarative query libraries** (`jmespath`, `glom`, AST-based rule/filter builders) are expressive and `None`-safe, but walk an AST in Python on every single record — costing **10x–100x** in CPU overhead, or restricting you to JSON-only string DSLs.

**JIT-Filter brings familiar `F`-expression syntax** (inspired by Django `F()/Q()` and Polars) **to in-memory Python objects and dicts, compiling expressions into native Python bytecode on the first call.**

---

## How It Works

When you write a declarative expression:

```python
rule = (F.user.age >= 18) & (F.user.role == "admin")
```

On the first `.resolve(obj)` call, JIT-Filter compiles it once into an isolated Python bytecode function with pre-bound `LOAD_FAST` locals and unified `dict` / `object` access:

```python
def _fn(obj, _cap=None, getattr=getattr, isinstance=isinstance, dict=dict, _ge=_ge, v0=18, v1="admin"):
    return (
        _ge(((_t.get("age") if isinstance((_t := (obj.get("user") if isinstance(obj, dict) else getattr(obj, "user", None))), dict) else getattr(_t, "age", None))), v0)
        and (((_t.get("role") if isinstance((_t := (obj.get("user") if isinstance(obj, dict) else getattr(obj, "user", None))), dict) else getattr(_t, "role", None))) == v1)
    )
```

Subsequent calls run directly at native Python bytecode speed — with zero AST traversal, zero external dependencies, and full `pickle` support.

---

## Key Features

- **Unified Object & Dict Access**: `F.user.profile.id` transparently resolves attributes on objects/dataclasses/Pydantic models **and** keys on `dict` / `defaultdict` / `OrderedDict` (without mutating `defaultdict`).
- **Native Callables**: Pass filters directly to `filter(F.age >= 18, users)` or `map(F["id"], rows)`, or bind `f.resolve` in tight loops for maximum throughput. Use `.call_(*args, **kwargs)` to invoke callables stored in dicts or lists.
- **Multi-Level Mapping `[...]`**: Arbitrary-depth nested sequence mapping (`(F.matrix[...][...].val > 0).all()`) compiled into native list comprehensions.
- **Single-Pass Data Capture**: Capture intermediate values via `.as_("name")`, `.extract(obj)`, `.resolve_with_capture(obj) -> (result, captured)`, or batch-extract with `extract_all(mapping, obj)`.
- **Full Python Operators & Static Typing**: Arithmetic (including `//`), bitwise (`<<`, `>>`, `^`), short-circuit `&` / `|` / `~`, `in_` / `not_in` / `contains`, `is_` / `is_not`, `regexp(pattern, flags=0)`, `cast()`, `func()`, plus IDE autocomplete via `create_typed_f(Model)`.
- **Production-Ready**: Zero dependencies, thread-safe, `pickle` / `deepcopy` serializable, compatible with NumPy/array-like iterables, exception-free on `None`/type errors, and hardened against code injection and AST bombs (`> 400`).

---

## Quickstart

```bash
pip install jit-filter
```

```python
from jit_filter import F

# 1. Compose reusable queries across dicts and objects
is_priority_order = (F.customer.age >= 18) & (F.customer.tier == "gold") & (F.items[...].price > 100).any()

orders = [
    {"customer": {"age": 28, "tier": "gold"}, "items": [{"price": 45}, {"price": 150}]},
    {"customer": {"age": 16, "tier": "gold"}, "items": [{"price": 200}]},
]

matched_orders = list(filter(is_priority_order, orders))
assert len(matched_orders) == 1

# 2. Single-pass validation + value extraction
rule = (F.customer.tier.as_("tier") == "gold") & (F.items[...].price.as_("prices")).any()
ok, captured = rule.resolve_with_capture(orders[0])
assert ok is True
assert captured == {"tier": "gold", "prices": [45, 150]}

# 3. Direct key/attr extraction in sorted() and map()
top_orders = sorted(orders, key=F.items[0].price.resolve, reverse=True)
assert top_orders[0]["items"][0]["price"] == 200
```

---

## Measured Performance

Benchmarks on Python 3.14:

| Benchmark Scenario | JIT-Filter Throughput | Comparison |
| :--- | :---: | :--- |
| **Nested Dict/Object Query** (`(F.user.age >= 18) & (F.user.role == 'admin')`) | **~3.3M–3.8M ops/sec** | **~83%** of hand-written safe Python speed; **~29x–33x faster** than `jmespath`; **~90x–101x faster** than `glom`; **~16x–19x faster** than `magic-filter` |
| **Nested Object + Method** (`customer.tier == 'gold' & total >= 100 & code.startswith('ORD-')`) | **~1.4M–1.5M ops/sec** | **~108x–113x faster** than `glom`; **~8x–9x faster** than `magic-filter` |
| **Sequence Mapping** (`(F.items[...].price > 100).any()` / `items[*].sku`) | **~1.6M–2.8M ops/sec** | **~74%** of hand-written safe loop speed; **~11x faster** than `jmespath`; **~91x–102x faster** than `glom` |
| **Single-Pass Filter + Capture** (`resolve_with_capture`) | **~1.9M ops/sec** | Validation + dict extraction in a single pass |

> **Tip:** Run the benchmarks locally:
> ```bash
> # Zero-dependency benchmark against hand-written Python & operator module:
> python benchmarks/vs_native_python.py
>
> # Ecosystem benchmark (installs jmespath, glom, magic-filter):
> pip install -e ".[bench]"
> python benchmarks/vs_ecosystem.py
> ```

---

## Documentation & Community

* **[API Guide](https://github.com/madgagarin/jit-filter/blob/main/docs/GUIDE.md)**: Complete reference for operators, `[...]`, `.as_()`, `.call_()`, `extract_all()`, and `create_typed_f()`.
* **[Architectural Comparison](https://github.com/madgagarin/jit-filter/blob/main/docs/COMPARISON.md)**: How `jit-filter` compares with `lambda`, `operator`, `jmespath`, and `glom`.
* **[Changelog](https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md)** • **[Contributing](https://github.com/madgagarin/jit-filter/blob/main/CONTRIBUTING.md)** • **[Security Policy](https://github.com/madgagarin/jit-filter/blob/main/SECURITY.md)**
* **[wonder-filter](https://github.com/madgagarin/wonder-filter)**: Companion adapter package for `aiogram 3.x`.

---

## License

This project is licensed under the **Mozilla Public License 2.0 (MPL 2.0)**. See [LICENSE](https://github.com/madgagarin/jit-filter/blob/main/LICENSE) for details.

Copyright (c) 2025-2026 Dmitry Gagarin aka madgagarin.
