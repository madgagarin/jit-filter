<p align="center">
  <strong>English</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/GUIDE.md">Русский</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/GUIDE.md">Español</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/GUIDE.md">简体中文</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/GUIDE.md">हिन्दी</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/GUIDE.md">日本語</a>
</p>

<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/README.md">README</a> •
  <strong>API Guide</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/COMPARISON.md">Comparison</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md">Changelog</a>
</p>

---

# JIT-Filter API Guide

Complete reference for **JIT-Filter** (`jit_filter`).

---

## 1. Basic Operations, Unified Access & Logic

Attribute syntax (`F.a.b`) resolves attributes on objects/dataclasses/models **and** keys on `dict` / `defaultdict` / `OrderedDict`:

```python
from jit_filter import F

# Unified object attribute / dict key access
f = F.user.name == "Alice"

# Explicit key, list index, or slice access
f = F["user"]["items"][0] == 42
f = F.nums[1:4] == [2, 3, 4]

# Method calls (supports positional & keyword arguments, including F operands)
f = F.text.lower().startswith("hello")

# Arithmetic (+, -, *, /, //, %, **, including right-hand operations) & unary (-, +, abs)
f = (100 / F.val) >= 5
f = (F.val + 5) // 2 == 7
f = abs(F.delta) <= 10  # Note: abs(None) safely evaluates to 0

# Bitwise shifts & XOR (<<, >>, ^)
f = (F.flags ^ 0b10) > 0
f = (F.mask << 2) == 8

# Short-circuit logical composition (&, |, ~)
f = ((F.user.age >= 18) & (F.user.role == "admin")) | ~(F.user.is_guest == True)
```

> **Important:** Always combine filters with `&`, `|`, and `~` (or `.not_()`). Python's `and`, `or`, and `not` coerce operands to `bool` eagerly and intentionally raise `TypeError: Use & or | instead of and/or`.

---

## 2. Native Callables (`filter`, `map`, `sorted`) & `.call_()`

Filters can be called directly as functions, or passed via `.resolve` to skip the `__call__` wrapper in tight loops:

```python
adults = list(filter(F.age >= 18, users))
ids = list(map(F["id"], records))
top_users = sorted(users, key=F.score.resolve, reverse=True)

# Tip: for maximum throughput in hot loops, pass .resolve directly:
fast_adults = list(filter((F.age >= 18).resolve, users))
```

> **Note:** Calling a bare attribute path like `F.score(arg)` builds a method-call expression (`obj.score(arg)`). Pass `F.score.resolve` when using a bare attribute path as a callback, whereas operator expressions (`F.age >= 18`) and item lookups (`F["id"]`) can be called directly.

To invoke a callable stored at a dict key, returned by a factory method, or inside a mapped list, use `.call_(*args, **kwargs)`:

```python
f = F["fn"].call_(10)
f = F.get_factory().call_(5)
f = F.handlers[...].call_(event)
```

---

## 3. Multi-Level Mapping `[...]` & Aggregators

`Ellipsis` (`[...]`) compiles into nested list comprehensions at arbitrary depth `N`, paired with depth-aware `.any()` and `.all()`:

```python
# 1D sequence projection & filtering
f = F.order.items[...].sku
f = (F.order.items[...].price > 100).any()

# Arbitrary-depth nested mapping (2D, 3D, ...)
f = (F.matrix[...][...].val > 0).all()
f = (F.cube[...][...][...].val > 0).any()

# Elementwise logic & inversion on mapped sequences
f = (F.items[...] > 2) & (F.items[...] < 8)
f = ~(F.items[...] == 0)
```

---

## 4. Predicates & Helper Methods

- **`.in_(container)` / `.not_in(container)`**: Safe membership check (`item in container`). Use sets/frozensets for O(1) lookups.
- **`.contains(item)`**: Safe reverse containment check (`item in value`). Invert via `~F.tags.contains("banned")`.
- **`.is_(other)` / `.is_not(other)`**: Identity check (`is` / `is not`); accepts constants or another `JitF` (`F.a.is_(F.b)`).
- **`.len()`**: Safe `len(value)`; returns `0` on `None` or unsized objects.
- **`.regexp(pattern, flags=0)`**: Searches anywhere in `str(value)` via `re.search` (accepts `str` or compiled `re.Pattern`); returns `bool`, or `None` when value is `None`.
- **`.cast(type)`**: Safe type conversion `type(value)` (returns `None` on failure instead of raising).
- **`.func(cb, *args, **kwargs)`**: Exception-free custom transformation calling **`cb(value, *args, **kwargs)`** (resolved value is passed first; arguments may also be `JitF` expressions).
- **`.attr_(name)`**: Validated `str` access to attributes/keys colliding with reserved builder names (`"resolve"`, `"extract"`, `"call_"`, `"any"`, Python keywords like `"for"`, etc.).
- **`.not_()`**: Method alias for `~`.

---

## 5. Data Capture & Batch Extraction

```python
from jit_filter import F, extract_all

expr = (F.user.id.as_("uid") == 42) & (F.user.name.as_("uname") == "Alice")

# 1. Fast boolean resolution (zero dict allocation)
assert expr.resolve(obj) is True

# 2. Extract captured values as a dict
assert expr.extract(obj) == {"uid": 42, "uname": "Alice"}

# 3. Single-pass resolution + capture (short-circuited branches are not captured)
matched, captured = expr.resolve_with_capture(obj)
assert matched is True
assert captured == {"uid": 42, "uname": "Alice"}

# 4. Batch-evaluate a mapping of JitF expressions and constants
summary = extract_all({"id": F.user.id, "name": F.user.name, "schema": 1}, obj)
```

---

## 6. Static Typing & Package Exports (`JitF`, `TypedF`, `create_typed_f`, `__version__`)

```python
from typing import cast

from jit_filter import JitF, __version__, create_typed_f

class User:
    id: int
    role: str

# Typed builder: the IDE autocompletes model fields (UF.role, UF.id)
UF = create_typed_f(User)
is_admin = cast(JitF, UF.role == "admin")
assert is_admin.resolve({"role": "admin"}) is True
```

> **Note:** `create_typed_f(User)` is statically typed as `User` (that is what enables autocomplete), so type checkers see `UF.role == "admin"` as `bool`. At runtime it is a `JitF` filter; wrap it in `typing.cast(JitF, ...)` when you need to call `.resolve()` under `mypy --strict`.

---

## 7. Serialization, Thread Safety & Fault Tolerance

- **`pickle` & `copy` / `deepcopy`**: Filters serialize cleanly for Redis, task queues, and `multiprocessing` (lazily recompiling in worker processes).
- **Thread-Safe & Isolated**: Concurrent first-call compilation is race-safe; builtins and operators are bound at module load time.
- **Non-Mutating `defaultdict` & Array-Safe**: `F.missing` and `F["missing"]` use `.get()` without inserting keys into `defaultdict`; `[...]` iterates NumPy/Pandas-like arrays without triggering ambiguous `__bool__` errors.
- **AST Depth Guard**: Expressions exceeding **400** AST nodes raise `ValueError: AST too deep` during compilation.
