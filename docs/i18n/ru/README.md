<div align="center">

# JIT-Filter

**Движок запросов, фильтрации и извлечения данных из объектов и словарей на основе ленивой JIT-компиляции для Python 3.11+.**

[![CI](https://github.com/madgagarin/jit-filter/actions/workflows/tests.yml/badge.svg)](https://github.com/madgagarin/jit-filter/actions/workflows/tests.yml)
[![PyPI version](https://img.shields.io/pypi/v/jit-filter.svg)](https://pypi.org/project/jit-filter/)
[![Python versions](https://img.shields.io/pypi/pyversions/jit-filter.svg)](https://pypi.org/project/jit-filter/)
[![Dependencies: Zero](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](https://github.com/madgagarin/jit-filter/blob/main/pyproject.toml)
[![Typing: Typed](https://img.shields.io/badge/typing-typed-blue.svg)](https://github.com/madgagarin/jit-filter/blob/main/jit_filter/py.typed)
[![License: MPL-2.0](https://img.shields.io/github/license/madgagarin/jit-filter.svg)](https://github.com/madgagarin/jit-filter/blob/main/LICENSE)

<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/README.md">English</a> •
  <strong>Русский</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/README.md">Español</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/README.md">简体中文</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/README.md">हिन्दी</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/README.md">日本語</a>
</p>

<p align="center">
  <strong>README</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/GUIDE.md">Руководство API</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/COMPARISON.md">Сравнение</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md">Changelog</a>
</p>

</div>

> **Примечание:** Пишете Telegram-ботов на **aiogram 3.x**? Обратите внимание на [`wonder-filter`](https://github.com/madgagarin/wonder-filter) — наш пакет-адаптер с прямой совместимостью с `magic-filter` и однопроходным DI-захватом `.as_()` в аргументы хендлеров.

---

## Почему JIT-Filter?

При фильтрации и выборке данных из вложенных структур в Python обычно приходится выбирать между удобством и скоростью:

* **Ручные `lambda`-функции** быстры, но хрупки на `None` и смешанных `dict`/`object` структурах, **не сериализуются в `pickle`**, не комбинируются через `&` / `|` / `~` и выглядят в логах как безликие `<lambda>`.
* **Декларативные библиотеки запросов** (`jmespath`, `glom`, интерпретируемые AST-фильтры) выразительны и безопасны к `None`, но обходят дерево операций в Python на каждой записи — теряя **10x–100x** производительности или ограничивая вас строковым JSON-DSL.

**JIT-Filter приносит знакомый синтаксис `F`-выражений** (в духе Django `F()/Q()` и Polars) **для обычных Python-объектов и словарей, компилируя выражение в нативный байткод Python при первом вызове.**

---

## Как это работает

Когда вы пишете декларативное выражение:

```python
rule = (F.user.age >= 18) & (F.user.role == "admin")
```

При первом вызове `.resolve(obj)` JIT-Filter один раз компилирует его в изолированную байткод-функцию Python с локальными переменными `LOAD_FAST` и единым доступом к `dict` и `object`:

```python
def _fn(obj, _cap=None, getattr=getattr, isinstance=isinstance, dict=dict, _ge=_ge, v0=18, v1="admin"):
    return (
        _ge(((_t.get("age") if isinstance((_t := (obj.get("user") if isinstance(obj, dict) else getattr(obj, "user", None))), dict) else getattr(_t, "age", None))), v0)
        and (((_t.get("role") if isinstance((_t := (obj.get("user") if isinstance(obj, dict) else getattr(obj, "user", None))), dict) else getattr(_t, "role", None))) == v1)
    )
```

Все последующие вызовы выполняются напрямую со скоростью нативного байткода Python — без обхода AST, без внешних зависимостей и с полной поддержкой `pickle`.

---

## Ключевые возможности

- **Единый доступ к объектам и словарям**: `F.user.profile.id` прозрачно читает атрибуты объектов/dataclass/Pydantic-моделей **и** ключи `dict` / `defaultdict` / `OrderedDict` (не изменяя `defaultdict`).
- **Прямой вызов как функции**: передавайте фильтры в `filter(F.age >= 18, users)` и `map(F["id"], rows)` или используйте `f.resolve` в плотных циклах для максимальной пропускной способности. Метод `.call_(*args, **kwargs)` позволяет явно вызывать функции, лежащие внутри словарей или списков.
- **Многоуровневый маппинг `[...]`**: вложенный обход последовательностей произвольной глубины (`(F.matrix[...][...].val > 0).all()`), компилируемый в нативные списочные выражения.
- **Однопроходный захват данных**: `.as_("name")`, `.extract(obj)`, `.resolve_with_capture(obj) -> (result, captured)`, а также пакетное извлечение `extract_all(mapping, obj)`.
- **Полный набор операторов и статическая типизация**: арифметика (включая `//`), побитовые операции (`<<`, `>>`, `^`), ленивая логика `&` / `|` / `~`, `in_` / `not_in` / `contains`, `is_` / `is_not`, `regexp(pattern, flags=0)`, `cast()`, `func()` и автодополнение в IDE через `create_typed_f(Model)`.
- **Готовность к продакшену**: 0 зависимостей, потокобезопасность, сериализация в `pickle` / `deepcopy`, поддержка NumPy-подобных массивов, полная защита от исключений времени выполнения и от AST-бомб (`> 400`).

---

## Быстрый старт

```bash
pip install jit-filter
```

```python
from jit_filter import F

# 1. Комбинируйте переиспользуемые условия для словарей и объектов
is_priority_order = (F.customer.age >= 18) & (F.customer.tier == "gold") & (F.items[...].price > 100).any()

orders = [
    {"customer": {"age": 28, "tier": "gold"}, "items": [{"price": 45}, {"price": 150}]},
    {"customer": {"age": 16, "tier": "gold"}, "items": [{"price": 200}]},
]

matched_orders = list(filter(is_priority_order, orders))
assert len(matched_orders) == 1

# 2. Однопроходная проверка + извлечение значений
rule = (F.customer.tier.as_("tier") == "gold") & (F.items[...].price.as_("prices")).any()
ok, captured = rule.resolve_with_capture(orders[0])
assert ok is True
assert captured == {"tier": "gold", "prices": [45, 150]}

# 3. Прямое извлечение ключа/атрибута в sorted() и map()
top_orders = sorted(orders, key=F.items[0].price.resolve, reverse=True)
assert top_orders[0]["items"][0]["price"] == 200
```

---

## Производительность

Результаты замеров на Python 3.14:

| Сценарий бенчмарка | Пропускная способность | Сравнение |
| :--- | :---: | :--- |
| **Запрос по вложенному `dict`/объекту** (`(F.user.age >= 18) & (F.user.role == 'admin')`) | **~3.3M–3.8M оп/с** | **~83%** скорости ручной безопасной функции Python; **в 29x–33x быстрее** `jmespath`; **в 90x–101x быстрее** `glom`; **в 16x–19x быстрее** `magic-filter` |
| **Вложенный объект + метод** (`customer.tier == 'gold' & total >= 100 & code.startswith('ORD-')`) | **~1.4M–1.5M оп/с** | **в 108x–113x быстрее** `glom`; **в 8x–9x быстрее** `magic-filter` |
| **Маппинг последовательностей** (`(F.items[...].price > 100).any()` / `items[*].sku`) | **~1.6M–2.8M оп/с** | **~74%** скорости ручного безопасного цикла; **в 11x быстрее** `jmespath`; **в 91x–102x быстрее** `glom` |
| **Однопроходный фильтр + захват** (`resolve_with_capture`) | **~1.9M оп/с** | Проверка условия + извлечение словаря за один проход |

> **Совет:** Запустите бенчмарки локально:
> ```bash
> # Без внешних зависимостей (против ручного Python и модуля operator):
> python benchmarks/vs_native_python.py
>
> # Против библиотек экосистемы (устанавливает jmespath, glom, magic-filter):
> pip install -e ".[bench]"
> python benchmarks/vs_ecosystem.py
> ```

---

## Документация и сообщество

* **[Руководство по API](https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/GUIDE.md)**: полный справочник по операторам, `[...]`, `.as_()`, `.call_()`, `extract_all()` и `create_typed_f()`.
* **[Архитектурное сравнение](https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/COMPARISON.md)**: сравнение `jit-filter` с `lambda`, `operator`, `jmespath` и `glom`.
* **[Changelog](https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md)** • **[Contributing](https://github.com/madgagarin/jit-filter/blob/main/CONTRIBUTING.md)** • **[Security Policy](https://github.com/madgagarin/jit-filter/blob/main/SECURITY.md)**
* **[wonder-filter](https://github.com/madgagarin/wonder-filter)**: пакет-адаптер для `aiogram 3.x`.

---

## Лицензия

Проект распространяется под лицензией **Mozilla Public License 2.0 (MPL 2.0)**. Подробности смотрите в файле [LICENSE](https://github.com/madgagarin/jit-filter/blob/main/LICENSE).

Copyright (c) 2025-2026 Dmitry Gagarin aka madgagarin.
