<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/GUIDE.md">English</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/GUIDE.md">Русский</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/GUIDE.md">Español</a> •
  <strong>简体中文</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/GUIDE.md">हिन्दी</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/GUIDE.md">日本語</a>
</p>

<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/README.md">README</a> •
  <strong>API 指南</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/COMPARISON.md">架构对比</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md">Changelog</a>
</p>

---

# JIT-Filter API 指南

**JIT-Filter** (`jit_filter`) 完整 API 参考手册。

---

## 1. 基础操作、统一访问与逻辑组合

属性语法 (`F.a.b`) 可透明解析对象/dataclass/模型属性以及 `dict` / `defaultdict` / `OrderedDict` 的键：

```python
from jit_filter import F

# 统一的对象属性与字典键访问
f = F.user.name == "Alice"

# 显式按键、索引或切片访问
f = F["user"]["items"][0] == 42
f = F.nums[1:4] == [2, 3, 4]

# 方法调用（支持位置参数、关键字参数以及 F 表达式参数）
f = F.text.lower().startswith("hello")

# 算术运算 (+, -, *, /, //, %, **，含反向运算) 与一元运算 (-, +, abs)
f = (100 / F.val) >= 5
f = (F.val + 5) // 2 == 7
f = abs(F.delta) <= 10  # abs(None) 安全返回 0

# 位移与异或运算 (<<, >>, ^)
f = (F.flags ^ 0b10) > 0
f = (F.mask << 2) == 8

# 短路逻辑组合 (&, |, ~)
f = ((F.user.age >= 18) & (F.user.role == "admin")) | ~(F.user.is_guest == True)
```

> **重要：** 请始终使用 `&`、`|` 和 `~`（或 `.not_()`）组合过滤器。Python 原生的 `and`、`or` 和 `not` 会立即将操作数转换为 `bool`，因此会主动抛出 `TypeError: Use & or | instead of and/or`。

---

## 2. 原生可调用对象 (`filter`, `map`, `sorted`) 与 `.call_()`

过滤器可直接作为函数调用，或在高频循环中传入 `.resolve` 以跳过 `__call__` 包装：

```python
adults = list(filter(F.age >= 18, users))
ids = list(map(F["id"], records))
top_users = sorted(users, key=F.score.resolve, reverse=True)

# 提示：在密集循环中直接传入 .resolve 可获得最高性能：
fast_adults = list(filter((F.age >= 18).resolve, users))
```

> **注意：** 直接调用裸属性路径（如 `F.score(arg)`）会构建方法调用表达式（`obj.score(arg)`）。将裸属性路径用作回调时请传入 `F.score.resolve`，而包含运算符（`F.age >= 18`）或索引（`F["id"]`）的表达式可直接调用。

如需调用字典键中、工厂方法返回值或映射列表中的可调用对象，请使用 `.call_(*args, **kwargs)`：

```python
f = F["fn"].call_(10)
f = F.get_factory().call_(5)
f = F.handlers[...].call_(event)
```

---

## 3. 多级序列映射 `[...]` 与聚合器

`Ellipsis` (`[...]`) 会被编译为任意深度 `N` 的嵌套列表推导式，并支持深度感知的 `.any()` 与 `.all()`：

```python
# 一维序列投影与过滤
f = F.order.items[...].sku
f = (F.order.items[...].price > 100).any()

# 任意深度的嵌套映射 (2D, 3D, ...)
f = (F.matrix[...][...].val > 0).all()
f = (F.cube[...][...][...].val > 0).any()

# 映射序列的逐元素逻辑与取反
f = (F.items[...] > 2) & (F.items[...] < 8)
f = ~(F.items[...] == 0)
```

---

## 4. 谓词与辅助方法

- **`.in_(container)` / `.not_in(container)`**：安全的成员检查（`item in container`）。使用 `set` / `frozenset` 可实现 O(1) 查找。
- **`.contains(item)`**：安全反向包含检查（`item in value`）。取反请使用 `~F.tags.contains("banned")`。
- **`.is_(other)` / `.is_not(other)`**：对象身份检查（`is` / `is not`）；支持常量或另一个 `JitF`（`F.a.is_(F.b)`）。
- **`.len()`**：安全获取 `len(value)`；对 `None` 或无长度对象返回 `0`。
- **`.regexp(pattern, flags=0)`**：使用 `re.search` 在 `str(value)` 任意位置匹配（支持字符串或 `re.Pattern`）；返回 `bool`，输入为 `None` 时返回 `None`。
- **`.cast(type)`**：安全类型转换 `type(value)`（失败时返回 `None` 而不抛异常）。
- **`.func(cb, *args, **kwargs)`**：无异常自定义转换，按 **`cb(value, *args, **kwargs)`** 顺序调用（解析值作为第一个参数，额外参数也可为 `JitF`）。
- **`.attr_(name)`**：经校验的 `str` 访问，用于读取与保留方法名（如 `"resolve"`、`"extract"`、`"call_"`、`"any"`）或 Python 关键字（如 `"for"`）冲突的属性/键。
- **`.not_()`**：`~` 运算符的方法别名。

---

## 5. 数据捕获与批量提取

```python
from jit_filter import F, extract_all

expr = (F.user.id.as_("uid") == 42) & (F.user.name.as_("uname") == "Alice")

# 1. 快速布尔解析（零字典分配开销）
assert expr.resolve(obj) is True

# 2. 提取捕获的值为字典
assert expr.extract(obj) == {"uid": 42, "uname": "Alice"}

# 3. 单次遍历解析并捕获（被短路的分支不会被捕获）
matched, captured = expr.resolve_with_capture(obj)
assert matched is True
assert captured == {"uid": 42, "uname": "Alice"}

# 4. 批量计算由 JitF 表达式和常量组成的字典
summary = extract_all({"id": F.user.id, "name": F.user.name, "schema": 1}, obj)
```

---

## 6. 静态类型与包导出 (`JitF`, `TypedF`, `create_typed_f`, `__version__`)

```python
from typing import cast

from jit_filter import JitF, __version__, create_typed_f

class User:
    id: int
    role: str

# 类型化构建器：IDE 自动补全模型字段 (UF.role, UF.id)
UF = create_typed_f(User)
is_admin = cast(JitF, UF.role == "admin")
assert is_admin.resolve({"role": "admin"}) is True
```

> **注意：** `create_typed_f(User)` 在静态类型上标注为 `User`（从而实现自动补全），因此类型检查器会将 `UF.role == "admin"` 视为 `bool`。在运行时它是一个 `JitF` 过滤器；在 `mypy --strict` 下调用 `.resolve()` 时，请用 `typing.cast(JitF, ...)` 包装。

---

## 7. 序列化、线程安全与容错

- **`pickle` 与 `copy` / `deepcopy`**：过滤器可顺利序列化用于 Redis、任务队列和 `multiprocessing`（在子进程中惰性重编译）。
- **线程安全与隔离**：并发首次编译无竞态问题；内置函数与运算符在模块加载时绑定。
- **不修改 `defaultdict` 且兼容数组**：`F.missing` 和 `F["missing"]` 使用 `.get()`；`[...]` 可迭代 NumPy/Pandas 类数组而不会触发 `__bool__` 歧义异常。
- **AST 深度保护**：超过 **400** 个 AST 节点的表达式在编译时会抛出 `ValueError: AST too deep`。
