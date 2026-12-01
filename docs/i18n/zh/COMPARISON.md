<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/COMPARISON.md">English</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/COMPARISON.md">Русский</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/COMPARISON.md">Español</a> •
  <strong>简体中文</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/COMPARISON.md">हिन्दी</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/COMPARISON.md">日本語</a>
</p>

<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/README.md">README</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/GUIDE.md">API 指南</a> •
  <strong>架构对比</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md">Changelog</a>
</p>

---

# 架构对比：JIT-Filter 与其他 Python 方案

在 Python 中过滤、查询或提取嵌套对象与字典字段时，开发者通常会在四种方案中选择。**JIT-Filter** 将声明式过滤器语法与编译后的 Python 字节码速度结合在一起。

> **提示：** 正在寻找 **aiogram 3.x** 中与 `magic-filter` 的逐项对比？请参阅 [`wonder-filter` 对比文档](https://github.com/madgagarin/wonder-filter/blob/main/docs/COMPARISON.md)。

---

## 1. 方案对比

| 能力 | 手写 `lambda` / `if-else` | `operator` (`attrgetter` / `itemgetter`) | 字符串查询 DSL (`jmespath`, `jsonpath-ng`) | AST 解释型构建器 (`glom`, `rule-engine`, `magic-filter`) | **JIT-Filter** |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **执行模型** | 原生 Python 字节码 | C 内置函数 | 树解释器 | 树解释器 | **惰性 JIT -> 原生 Python 字节码** |
| **统一 `object` + `dict` `.` 访问** | 不支持（手写） | 不支持（分离 API） | 不支持（仅 `dict`/JSON） | 部分（`glom` 支持，`magic-filter` 不支持） | **支持** |
| **`None` 安全与无异常** | 不支持（手写 `try/except`） | 不支持（抛出异常） | 支持 | 部分支持 | **支持** |
| **动态组合 (`&`, `\|`, `~`)** | 不支持 | 不支持 | 不支持（字符串拼接） | 支持 | **支持** |
| **`pickle` / Redis / `multiprocessing`** | 不支持（`lambda` 失败） | 支持 | 支持 | 部分 | **支持** |
| **日志中的可读 `repr`** | 不支持（`<lambda>`） | 部分 | 支持 | 支持 | **支持 (`<JitFilter: ...>`)** |
| **IDE 自动补全 / Python 方法** | 支持 | 不支持 | 不支持 | 部分 | **支持 (`TypedF`, `.startswith()`, `.func()`)** |
| **单次遍历过滤 + 捕获** | 不支持 | 不支持 | 不支持 | 不支持 | **支持 (`.resolve_with_capture()`)** |
| **外部依赖** | **0** | **0** | 外部包 | 外部包 | **0** |

---

## 2. 同任务代码对比

任务：匹配记录（可能是 **`dict`、dataclass 或 Pydantic 模型**，可能包含 `None` 或缺失字段），要求 `user.age >= 18` 且 `user.role == "admin"`。

### 手写安全 Python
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
*速度快，但代码冗长、难以动态组合；如果写成 `lambda`，则无法 `pickle` 且不便于日志排查。*

### 字符串查询 DSL (`jmespath`)
```python
import jmespath

expr = jmespath.compile("user.age >= `18` && user.role == 'admin'")
matched = expr.search(record)  # 不支持 Python 对象/dataclass；比 jit-filter 慢 ~29x
```

### 规范构建器 (`glom`)
```python
from glom import glom

spec = {"age": "user.age", "role": "user.role"}
res = glom(record, spec)  # 每次调用都需解释 spec；比 jit-filter 慢 ~90x
```

### JIT-Filter
```python
from jit_filter import F

is_adult_admin = (F.user.age >= 18) & (F.user.role == "admin")
matched = is_adult_admin.resolve(record)  # 同时支持字典与对象，可 pickle，达到手写速度的 ~83%
```

---

## 3. 实测性能 (Python 3.14)

### A. 对比手写原生 Python (`benchmarks/vs_native_python.py`)
* **嵌套安全查询** (`(F.user.age >= 18) & (F.user.role == 'admin')`)：**~3.6M 次/秒**（等价手写安全函数速度的 **~83%**）。
* **嵌套序列映射** (`(F.items[...].price > 100).any()`)：**~1.6M 次/秒**（手写安全循环速度的 **~74%**）。
* **单次遍历过滤 + 捕获** (`resolve_with_capture`)：**~1.9M 次/秒**。

### B. 对比 Python 查询生态 (`benchmarks/vs_ecosystem.py`)
* **嵌套字典查询** (`user.age >= 18 and user.role == 'admin'`)：
  * 比预编译 `jmespath` **快 ~29x–33x**
  * 比 `glom` **快 ~90x–101x**
  * 比 `magic-filter` **快 ~16x–19x**
* **嵌套对象 + 方法查询** (`customer.tier == 'gold' & total >= 100 & code.startswith('ORD-')`)：
  * 比 `glom` **快 ~108x–113x**
  * 比 `magic-filter` **快 ~8x–9x**
* **序列字段投影** (`items[*].sku`)：
  * 比预编译 `jmespath` **快 ~11x**
  * 比 `glom` **快 ~91x–102x**

---

## 4. 选型建议

* 当只需从结构一致、无 `None` 且无条件的记录中读取单个扁平字段时，**使用 `operator.itemgetter` / `attrgetter`**。
* 当查询语句作为**来自外部客户端的不可信 HTTP/JSON 字符串**传入且数据纯为 JSON/字典时，**使用 `jmespath`**。
* 当开发 **aiogram 3.x** 机器人并需要兼容 `magic-filter` 及处理器单次 DI 注入时，**使用 [`wonder-filter`](https://github.com/madgagarin/wonder-filter)**。
* 当在 Python 中针对字典、dataclass 或领域对象编写可组合过滤器、事件路由、ETL 谓词或嵌套提取器，并希望获得**接近原生的速度、零依赖、`pickle` 支持和无异常安全保障**时，**使用 `jit-filter`**。
