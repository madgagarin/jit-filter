<p align="center">
  <strong>English</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/COMPARISON.md">Русский</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/COMPARISON.md">Español</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/COMPARISON.md">简体中文</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/COMPARISON.md">हिन्दी</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/COMPARISON.md">日本語</a>
</p>

<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/README.md">README</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/GUIDE.md">API Guide</a> •
  <strong>Comparison</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md">Changelog</a>
</p>

---

# Architectural Comparison: JIT-Filter vs Python Alternatives

When filtering, querying, or extracting fields from nested Python objects and dictionaries, developers typically choose between four approaches. **JIT-Filter** combines declarative filter syntax with compiled Python bytecode speed.

> **Note:** Looking for a direct operator-by-operator comparison with `magic-filter` for **aiogram 3.x**? See [`wonder-filter` Comparison](https://github.com/madgagarin/wonder-filter/blob/main/docs/COMPARISON.md).

---

## 1. Approaches Compared

| Capability | Raw `lambda` / `if-else` | `operator` (`attrgetter` / `itemgetter`) | String Query DSLs (`jmespath`, `jsonpath-ng`) | AST-Interpreted Builders (`glom`, `rule-engine`, `magic-filter`) | **JIT-Filter** |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Execution Model** | Native Python bytecode | C builtin | Tree interpreter | Tree interpreter | **Lazy JIT -> Native Python bytecode** |
| **Unified `object` + `dict` `.` access** | No (manual) | No (separate APIs) | No (`dict`/JSON only) | Partial (`glom` Yes, `magic-filter` No) | **Yes** |
| **None-safe & Exception-free** | No (manual `try/except`) | No (raises errors) | Yes | Partial | **Yes** |
| **Dynamic Composition (`&`, `\|`, `~`)** | No | No | No (string concat) | Yes | **Yes** |
| **`pickle` / Redis / `multiprocessing`** | No (`lambda` fails) | Yes | Yes | Partial | **Yes** |
| **Readable `repr` in logs** | No (`<lambda>`) | Partial | Yes | Yes | **Yes (`<JitFilter: ...>`)** |
| **IDE Autocomplete / Python Methods** | Yes | No | No | Partial | **Yes (`TypedF`, `.startswith()`, `.func()`)** |
| **Single-Pass Filter + Capture** | No | No | No | No | **Yes (`.resolve_with_capture()`)** |
| **External Dependencies** | **0** | **0** | External package | External package | **0** |

---

## 2. Side-by-Side Code Comparison

Task: match records (which may be **dicts, dataclasses, or Pydantic models**, potentially containing `None` or missing fields) where `user.age >= 18` and `user.role == "admin"`.

### Hand-written Safe Python
```python
def is_adult_admin(record: object) -> bool:
    u = record.get("user") if isinstance(record, dict) else getattr(record, "user", None)
    age = u.get("age") if isinstance(u, dict) else getattr(u, "age", None)
    try:
        if not bool(age >= 18):
            return False
    except Exception:
        return False
    role = u.get("role") if isinstance(u, dict) else getattr(u, "role", None)
    return role == "admin"
```
*Fast, but verbose, hard to compose dynamically, and if written as a `lambda` it cannot be pickled or inspected in logs.*

### String Query DSL (`jmespath`)
```python
import jmespath

expr = jmespath.compile("user.age >= `18` && user.role == 'admin'")
matched = expr.search(record)  # Fails on Python objects/dataclasses; ~29x slower than jit-filter
```

### Spec Builder (`glom`)
```python
from glom import glom

spec = {"age": "user.age", "role": "user.role"}
res = glom(record, spec)  # Interprets spec on every call; ~90x slower than jit-filter
```

### JIT-Filter
```python
from jit_filter import F

is_adult_admin = (F.user.age >= 18) & (F.user.role == "admin")
matched = is_adult_admin.resolve(record)  # Works on dicts & objects, picklable, ~83% of hand-written speed
```

---

## 3. Measured Performance (Python 3.14)

### A. Against Native Hand-Written Python (`benchmarks/vs_native_python.py`)
* **Nested Safe Query** (`(F.user.age >= 18) & (F.user.role == 'admin')`): **~3.6M ops/sec** (`~83%` of equivalent hand-written safe Python function speed).
* **Nested Sequence Mapping** (`(F.items[...].price > 100).any()`): **~1.6M ops/sec** (`~74%` of hand-written safe loop speed).
* **Single-Pass Filter + Capture** (`resolve_with_capture`): **~1.9M ops/sec**.

### B. Against Python Query Ecosystem (`benchmarks/vs_ecosystem.py`)
* **Nested Dict Query** (`user.age >= 18 and user.role == 'admin'`):
  * **~29x–33x faster** than pre-compiled `jmespath`
  * **~90x–101x faster** than `glom`
  * **~16x–19x faster** than `magic-filter`
* **Nested Object + Method Query** (`customer.tier == 'gold' & total >= 100 & code.startswith('ORD-')`):
  * **~108x–113x faster** than `glom`
  * **~8x–9x faster** than `magic-filter`
* **Sequence Field Projection** (`items[*].sku`):
  * **~11x faster** than pre-compiled `jmespath`
  * **~91x–102x faster** than `glom`

---

## 4. When to Use What

* **Use `operator.itemgetter` / `attrgetter`** when you only need a single flat field from guaranteed-uniform records with no `None` values or conditions.
* **Use `jmespath`** when query expressions arrive as **untrusted strings over HTTP/JSON** from external clients and your data is strictly JSON/dicts.
* **Use [`wonder-filter`](https://github.com/madgagarin/wonder-filter)** when building **aiogram 3.x** bots and want drop-in `magic-filter` compatibility with single-pass handler DI injection.
* **Use `jit-filter`** when defining composable filters, event routers, stream/ETL predicates, or nested extractors in Python across dicts, dataclasses, or domain objects — and you want **near-native speed, zero dependencies, `pickle` support, and exception-free safety**.
