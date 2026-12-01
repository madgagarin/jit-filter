<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/GUIDE.md">English</a> •
  <strong>Русский</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/GUIDE.md">Español</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/GUIDE.md">简体中文</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/GUIDE.md">हिन्दी</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/GUIDE.md">日本語</a>
</p>

<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/README.md">README</a> •
  <strong>Руководство API</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/COMPARISON.md">Сравнение</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md">Changelog</a>
</p>

---

# Руководство по API JIT-Filter

Полный справочник по возможностям и методам библиотеки **JIT-Filter** (`jit_filter`).

---

## 1. Базовые операции, единый доступ и логика

Точечная нотация (`F.a.b`) прозрачно работает как с атрибутами объектов/dataclass/моделей, так и с ключами словарей (`dict`, `defaultdict`, `OrderedDict`):

```python
from jit_filter import F

# Доступ к атрибутам объектов и ключам словарей
f = F.user.name == "Alice"

# Явный доступ по ключу, индексу или срезу
f = F["user"]["items"][0] == 42
f = F.nums[1:4] == [2, 3, 4]

# Вызов методов (поддерживаются позиционные и именованные аргументы, включая F)
f = F.text.lower().startswith("hello")

# Арифметика (+, -, *, /, //, %, **, включая правосторонние операции) и унарные (-, +, abs)
f = (100 / F.val) >= 5
f = (F.val + 5) // 2 == 7
f = abs(F.delta) <= 10  # abs(None) безопасно возвращает 0

# Побитовые сдвиги и XOR (<<, >>, ^)
f = (F.flags ^ 0b10) > 0
f = (F.mask << 2) == 8

# Логическая композиция с коротким замыканием (&, |, ~)
f = ((F.user.age >= 18) & (F.user.role == "admin")) | ~(F.user.is_guest == True)
```

> **Важно:** Всегда объединяйте фильтры операторами `&`, `|` и `~` (или `.not_()`). Стандартные `and`, `or` и `not` в Python немедленно приводят операнд к `bool` и намеренно вызывают `TypeError: Use & or | instead of and/or`.

---

## 2. Вызов как функции (`filter`, `map`, `sorted`) и `.call_()`

Фильтры можно вызывать напрямую как функции Python либо передавать `.resolve`, чтобы миновать обёртку `__call__` в горячих циклах:

```python
adults = list(filter(F.age >= 18, users))
ids = list(map(F["id"], records))
top_users = sorted(users, key=F.score.resolve, reverse=True)

# Совет: для максимальной скорости в плотных циклах передавайте .resolve напрямую:
fast_adults = list(filter((F.age >= 18).resolve, users))
```

> **Примечание:** Вызов «голой» цепочки атрибутов вида `F.score(arg)` конструирует фильтр вызова метода (`obj.score(arg)`). Поэтому при передаче голого пути как функции обратного вызова указывайте `F.score.resolve`, тогда как выражения с операторами (`F.age >= 18`) и индексацией (`F["id"]`) можно вызывать напрямую.

Для вызова функции, хранящейся по ключу словаря, возвращаемой фабричным методом или лежащей в списке под `[...]`, используйте `.call_(*args, **kwargs)`:

```python
f = F["fn"].call_(10)
f = F.get_factory().call_(5)
f = F.handlers[...].call_(event)
```

---

## 3. Многоуровневый маппинг `[...]` и агрегаторы

`Ellipsis` (`[...]`) компилируется во вложенные списочные выражения произвольной глубины `N` с поддержкой глубинных агрегаторов `.any()` и `.all()`:

```python
# Одномерная проекция и фильтрация
f = F.order.items[...].sku
f = (F.order.items[...].price > 100).any()

# Вложенный маппинг произвольной глубины (2D, 3D, ...)
f = (F.matrix[...][...].val > 0).all()
f = (F.cube[...][...][...].val > 0).any()

# Поэлементная логика и инверсия на последовательностях
f = (F.items[...] > 2) & (F.items[...] < 8)
f = ~(F.items[...] == 0)
```

---

## 4. Предикаты и вспомогательные методы

- **`.in_(container)` / `.not_in(container)`**: безопасная проверка вхождения (`item in container`). Для O(1) проверки используйте `set` / `frozenset`.
- **`.contains(item)`**: проверка содержания элемента внутри значения (`item in value`). Инверсия — `~F.tags.contains("banned")`.
- **`.is_(other)` / `.is_not(other)`**: проверка идентичности через `is` / `is not`; поддерживает как константы, так и `JitF` (`F.a.is_(F.b)`).
- **`.len()`**: безопасный `len(value)`; возвращает `0` для `None` и объектов без длины.
- **`.regexp(pattern, flags=0)`**: поиск в любой позиции `str(value)` через `re.search` (принимает строку или `re.Pattern`); возвращает `bool`, либо `None` если входное значение `None`.
- **`.cast(type)`**: безопасное приведение типа `type(value)` (возвращает `None` при ошибке вместо исключения).
- **`.func(cb, *args, **kwargs)`**: безопасный вызов пользовательской функции в порядке **`cb(value, *args, **kwargs)`** (текущее значение передаётся первым аргументом; аргументами могут быть и другие `JitF`).
- **`.attr_(name)`**: проверенный строковый доступ к полям/ключам, совпадающим с зарезервированными именами методов (`"resolve"`, `"extract"`, `"call_"`, `"any"`, ключевыми словами Python вроде `"for"` и т.д.).
- **`.not_()`**: метод-синоним оператора `~`.

---

## 5. Захват данных и пакетное извлечение

```python
from jit_filter import F, extract_all

expr = (F.user.id.as_("uid") == 42) & (F.user.name.as_("uname") == "Alice")

# 1. Быстрая булева проверка (без аллокации словаря)
assert expr.resolve(obj) is True

# 2. Извлечение захваченных значений в словарь
assert expr.extract(obj) == {"uid": 42, "uname": "Alice"}

# 3. Однопроходная проверка + захват (короткозамкнутые ветки не захватываются)
matched, captured = expr.resolve_with_capture(obj)
assert matched is True
assert captured == {"uid": 42, "uname": "Alice"}

# 4. Пакетное вычисление словаря выражений и констант
summary = extract_all({"id": F.user.id, "name": F.user.name, "schema": 1}, obj)
```

---

## 6. Статическая типизация и экспорты (`JitF`, `TypedF`, `create_typed_f`, `__version__`)

```python
from typing import cast

from jit_filter import JitF, __version__, create_typed_f

class User:
    id: int
    role: str

# Типизированный построитель: IDE подсказывает поля модели (UF.role, UF.id)
UF = create_typed_f(User)
is_admin = cast(JitF, UF.role == "admin")
assert is_admin.resolve({"role": "admin"}) is True
```

> **Примечание:** Статически `create_typed_f(User)` имеет тип `User` (именно это даёт автодополнение), поэтому анализаторы типов видят `UF.role == "admin"` как `bool`. Во время выполнения это фильтр `JitF`; оберните выражение в `typing.cast(JitF, ...)`, если нужно вызывать `.resolve()` под `mypy --strict`.

---

## 7. Сериализация, потокобезопасность и отказоустойчивость

- **`pickle` и `copy` / `deepcopy`**: фильтры штатно сериализуются для Redis, очередей задач и `multiprocessing` (лениво перекомпилируясь в дочерних процессах).
- **Потокобезопасность и изоляция**: конкурентная компиляция при первом вызове безопасна; встроенные функции и операторы изолированы на уровне модуля.
- **Сохранность `defaultdict` и массивов**: `F.missing` и `F["missing"]` используют `.get()` и никогда не мутируют `defaultdict`; маппинг `[...]` работает с NumPy/Pandas-подобными массивами без ошибки неоднозначного `__bool__`.
- **Защита от глубокой рекурсии AST**: при превышении **400** узлов AST во время компиляции выбрасывается `ValueError: AST too deep`.
