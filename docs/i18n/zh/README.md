<div align="center">

# JIT-Filter

**适用于 Python 3.11+ 的零依赖惰性 JIT 编译对象与字典查询、过滤和提取引擎。**

[![CI](https://github.com/madgagarin/jit-filter/actions/workflows/tests.yml/badge.svg)](https://github.com/madgagarin/jit-filter/actions/workflows/tests.yml)
[![PyPI version](https://img.shields.io/pypi/v/jit-filter.svg)](https://pypi.org/project/jit-filter/)
[![Python versions](https://img.shields.io/pypi/pyversions/jit-filter.svg)](https://pypi.org/project/jit-filter/)
[![Dependencies: Zero](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](https://github.com/madgagarin/jit-filter/blob/main/pyproject.toml)
[![Typing: Typed](https://img.shields.io/badge/typing-typed-blue.svg)](https://github.com/madgagarin/jit-filter/blob/main/jit_filter/py.typed)
[![License: MPL-2.0](https://img.shields.io/github/license/madgagarin/jit-filter.svg)](https://github.com/madgagarin/jit-filter/blob/main/LICENSE)

<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/README.md">English</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/README.md">Русский</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/README.md">Español</a> •
  <strong>简体中文</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/README.md">हिन्दी</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/README.md">日本語</a>
</p>

<p align="center">
  <strong>README</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/GUIDE.md">API 指南</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/COMPARISON.md">架构对比</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md">Changelog</a>
</p>

</div>

> **提示：** 正在使用 **aiogram 3.x** 开发 Telegram 机器人？请查看 [`wonder-filter`](https://github.com/madgagarin/wonder-filter) —— 它提供与 `magic-filter` 直接兼容的适配器及单次遍历 `.as_()` 处理器依赖注入。

---

## 为什么选择 JIT-Filter？

在 Python 中对嵌套数据结构进行过滤和提取时，通常需要在易用性和速度之间做权衡：

* **手写 `lambda` 函数** 速度很快，但在遇到 `None` 或混合 `dict`/`object` 结构时非常脆弱，**无法使用 `pickle` 序列化**，无法用 `&` / `|` / `~` 组合，且在日志中只显示为 `<lambda>`。
* **声明式查询库**（`jmespath`、`glom`、基于 AST 的规则/过滤器）表达能力强且对 `None` 安全，但每次调用都要在 Python 中遍历 AST，带来 **10x–100x** 的 CPU 开销，或者只能用于纯 JSON 字符串 DSL。

**JIT-Filter 将熟悉的 `F` 表达式语法**（灵感源自 Django `F()/Q()` 和 Polars）**引入内存中的 Python 对象和字典，在首次调用时将表达式编译为原生 Python 字节码。**

---

## 工作原理

当你编写一条声明式表达式时：

```python
rule = (F.user.age >= 18) & (F.user.role == "admin")
```

在首次调用 `.resolve(obj)` 时，JIT-Filter 会将其一次性编译为隔离的 Python 字节码函数，带有预绑定的 `LOAD_FAST` 局部变量和统一的 `dict`/`object` 访问逻辑：

```python
def _fn(obj, _cap=None, getattr=getattr, isinstance=isinstance, dict=dict, _ge=_ge, v0=18, v1="admin"):
    return (
        _ge(((_t.get("age") if isinstance((_t := (obj.get("user") if isinstance(obj, dict) else getattr(obj, "user", None))), dict) else getattr(_t, "age", None))), v0)
        and (((_t.get("role") if isinstance((_t := (obj.get("user") if isinstance(obj, dict) else getattr(obj, "user", None))), dict) else getattr(_t, "role", None))) == v1)
    )
```

后续调用直接以原生 Python 字节码速度运行，无 AST 遍历、零外部依赖，并完整支持 `pickle`。

---

## 核心特性

- **统一的对象与字典访问**：`F.user.profile.id` 可透明解析对象/dataclass/Pydantic 模型属性以及 `dict` / `defaultdict` / `OrderedDict` 键（不会修改 `defaultdict`）。
- **原生可调用支持**：可直接传入 `filter(F.age >= 18, users)` 或 `map(F["id"], rows)`，也可在高频循环中绑定 `f.resolve` 获取最高吞吐量。使用 `.call_(*args, **kwargs)` 调用存储在字典或列表中的可调用对象。
- **多级序列映射 `[...]`**：支持任意深度的嵌套序列映射（`(F.matrix[...][...].val > 0).all()`），编译为原生列表推导式。
- **单次遍历数据捕获**：通过 `.as_("name")`、`.extract(obj)`、`.resolve_with_capture(obj) -> (result, captured)` 捕获中间值，或使用 `extract_all(mapping, obj)` 批量提取。
- **完整 Python 运算符与静态类型**：支持算术（含 `//`）、位运算（`<<`、`>>`、`^`）、短路逻辑 `&` / `|` / `~`、`in_` / `not_in` / `contains`、`is_` / `is_not`、`regexp(pattern, flags=0)`、`cast()`、`func()`，并通过 `create_typed_f(Model)` 提供 IDE 自动补全。
- **生产就绪**：零依赖、线程安全、支持 `pickle` / `deepcopy` 序列化、兼容 NumPy 等类数组可迭代对象、`None`/类型冲突不抛异常，并内置代码注入和 AST 深度限制（`> 400`）防护。

---

## 快速开始

```bash
pip install jit-filter
```

```python
from jit_filter import F

# 1. 组合适用于字典和对象的可复用查询
is_priority_order = (F.customer.age >= 18) & (F.customer.tier == "gold") & (F.items[...].price > 100).any()

orders = [
    {"customer": {"age": 28, "tier": "gold"}, "items": [{"price": 45}, {"price": 150}]},
    {"customer": {"age": 16, "tier": "gold"}, "items": [{"price": 200}]},
]

matched_orders = list(filter(is_priority_order, orders))
assert len(matched_orders) == 1

# 2. 单次遍历完成校验与值提取
rule = (F.customer.tier.as_("tier") == "gold") & (F.items[...].price.as_("prices")).any()
ok, captured = rule.resolve_with_capture(orders[0])
assert ok is True
assert captured == {"tier": "gold", "prices": [45, 150]}

# 3. 在 sorted() 和 map() 中直接提取键或属性
top_orders = sorted(orders, key=F.items[0].price.resolve, reverse=True)
assert top_orders[0]["items"][0]["price"] == 200
```

---

## 实测性能

基于 Python 3.14 的基准测试结果：

| 测试场景 | JIT-Filter 吞吐量 | 对比 |
| :--- | :---: | :--- |
| **嵌套字典/对象查询** (`(F.user.age >= 18) & (F.user.role == 'admin')`) | **~3.3M–3.8M 次/秒** | 达到手写安全 Python 函数速度的 **~83%**；比 `jmespath` 快 **~29x–33x**；比 `glom` 快 **~90x–101x**；比 `magic-filter` 快 **~16x–19x** |
| **嵌套对象 + 方法调用** (`customer.tier == 'gold' & total >= 100 & code.startswith('ORD-')`) | **~1.4M–1.5M 次/秒** | 比 `glom` 快 **~108x–113x**；比 `magic-filter` 快 **~8x–9x** |
| **序列映射** (`(F.items[...].price > 100).any()` / `items[*].sku`) | **~1.6M–2.8M 次/秒** | 达到手写安全循环速度的 **~74%**；比 `jmespath` 快 **~11x**；比 `glom` 快 **~91x–102x** |
| **单次遍历过滤 + 捕获** (`resolve_with_capture`) | **~1.9M 次/秒** | 一次调用同时完成条件校验与字典提取 |

> **提示：** 在本地运行基准测试：
> ```bash
> # 零依赖测试（对比手写 Python 和 operator 模块）：
> python benchmarks/vs_native_python.py
>
> # 生态对比测试（安装 jmespath, glom, magic-filter）：
> pip install -e ".[bench]"
> python benchmarks/vs_ecosystem.py
> ```

---

## 文档与社区

* **[API 指南](https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/GUIDE.md)**：运算符、`[...]`、`.as_()`、`.call_()`、`extract_all()` 与 `create_typed_f()` 完整参考。
* **[架构对比](https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/COMPARISON.md)**：`jit-filter` 与 `lambda`、`operator`、`jmespath`、`glom` 的对比。
* **[Changelog](https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md)** • **[Contributing](https://github.com/madgagarin/jit-filter/blob/main/CONTRIBUTING.md)** • **[Security Policy](https://github.com/madgagarin/jit-filter/blob/main/SECURITY.md)**
* **[wonder-filter](https://github.com/madgagarin/wonder-filter)**：`aiogram 3.x` 专用适配器包。

---

## 许可证

本项目采用 **Mozilla Public License 2.0 (MPL 2.0)** 开源协议。详情请参阅 [LICENSE](https://github.com/madgagarin/jit-filter/blob/main/LICENSE)。

Copyright (c) 2025-2026 Dmitry Gagarin aka madgagarin.
