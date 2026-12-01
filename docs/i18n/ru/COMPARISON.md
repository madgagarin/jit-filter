<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/COMPARISON.md">English</a> •
  <strong>Русский</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/COMPARISON.md">Español</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/COMPARISON.md">简体中文</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/COMPARISON.md">हिन्दी</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/COMPARISON.md">日本語</a>
</p>

<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/README.md">README</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/GUIDE.md">Руководство API</a> •
  <strong>Сравнение</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md">Changelog</a>
</p>

---

# Архитектурное сравнение: JIT-Filter и альтернативы в Python

При фильтрации, поиске или извлечении полей из вложенных объектов и словарей в Python обычно выбирают один из четырёх подходов. **JIT-Filter** объединяет декларативный синтаксис фильтров со скоростью скомпилированного байткода Python.

> **Примечание:** Ищете прямое пооператорное сравнение с `magic-filter` для **aiogram 3.x**? Смотрите [сравнение `wonder-filter`](https://github.com/madgagarin/wonder-filter/blob/main/docs/COMPARISON.md).

---

## 1. Сравнение подходов

| Возможность | Обычный `lambda` / `if-else` | `operator` (`attrgetter` / `itemgetter`) | Строковые Query-DSL (`jmespath`, `jsonpath-ng`) | AST-интерпретаторы (`glom`, `rule-engine`, `magic-filter`) | **JIT-Filter** |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Модель выполнения** | Нативный байткод Python | Встроенный C-код | Интерпретатор дерева | Интерпретатор дерева | **Lazy JIT -> Нативный байткод Python** |
| **Единый `.`-доступ к `object` + `dict`** | Нет (вручную) | Нет (разные API) | Нет (только `dict`/JSON) | Частично (`glom` Да, `magic-filter` Нет) | **Да** |
| **Безопасность к `None` и ошибкам** | Нет (ручной `try/except`) | Нет (падает с ошибками) | Да | Частично | **Да** |
| **Динамическая композиция (`&`, `\|`, `~`)** | Нет | Нет | Нет (склейка строк) | Да | **Да** |
| **`pickle` / Redis / `multiprocessing`** | Нет (`lambda` падает) | Да | Да | Частично | **Да** |
| **Читаемый `repr` в логах** | Нет (`<lambda>`) | Частично | Да | Да | **Да (`<JitFilter: ...>`)** |
| **Автодополнение IDE / методы Python** | Да | Нет | Нет | Частично | **Да (`TypedF`, `.startswith()`, `.func()`)** |
| **Однопроходный фильтр + захват** | Нет | Нет | Нет | Нет | **Да (`.resolve_with_capture()`)** |
| **Внешние зависимости** | **0** | **0** | Внешний пакет | Внешний пакет | **0** |

---

## 2. Сравнение кода на одной задаче

Задача: отобрать записи (которые могут быть **`dict`, dataclass или Pydantic-моделями**, с возможными `None` или пропущенными полями), где `user.age >= 18` и `user.role == "admin"`.

### Безопасный код на чистом Python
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
*Быстро, но многословно, неудобно комбинировать динамически, а в виде `lambda` не сериализуется в `pickle` и не читается в логах.*

### Строковый Query-DSL (`jmespath`)
```python
import jmespath

expr = jmespath.compile("user.age >= `18` && user.role == 'admin'")
matched = expr.search(record)  # Не работает с Python-объектами/dataclass; ~29x медленнее jit-filter
```

### Спецификация (`glom`)
```python
from glom import glom

spec = {"age": "user.age", "role": "user.role"}
res = glom(record, spec)  # Интерпретирует spec на каждом вызове; ~90x медленнее jit-filter
```

### JIT-Filter
```python
from jit_filter import F

is_adult_admin = (F.user.age >= 18) & (F.user.role == "admin")
matched = is_adult_admin.resolve(record)  # Работает с dict и объектами, picklable, ~83% скорости ручной функции
```

---

## 3. Измеренная производительность (Python 3.14)

### A. Против ручного Python (`benchmarks/vs_native_python.py`)
* **Вложенный безопасный запрос** (`(F.user.age >= 18) & (F.user.role == 'admin')`): **~3.6M оп/с** (**~83%** скорости эквивалентной ручной безопасной функции Python).
* **Вложенный маппинг последовательностей** (`(F.items[...].price > 100).any()`): **~1.6M оп/с** (**~74%** скорости ручного безопасного цикла).
* **Однопроходный фильтр + захват** (`resolve_with_capture`): **~1.9M оп/с**.

### Б. Против библиотек экосистемы (`benchmarks/vs_ecosystem.py`)
* **Вложенный запрос к `dict`** (`user.age >= 18 and user.role == 'admin'`):
  * **в ~29x–33x быстрее** предкомпилированного `jmespath`
  * **в ~90x–101x быстрее** `glom`
  * **в ~16x–19x быстрее** `magic-filter`
* **Вложенный запрос к объекту + метод** (`customer.tier == 'gold' & total >= 100 & code.startswith('ORD-')`):
  * **в ~108x–113x быстрее** `glom`
  * **в ~8x–9x быстрее** `magic-filter`
* **Проекция полей последовательности** (`items[*].sku`):
  * **в ~11x быстрее** предкомпилированного `jmespath`
  * **в ~91x–102x быстрее** `glom`

---

## 4. Когда что выбирать

* **Используйте `operator.itemgetter` / `attrgetter`**, если нужно доставать одно плоское поле из гарантированно однородных записей без `None` и условий.
* **Используйте `jmespath`**, если строки запросов приходят **по сети от недоверенных клиентов** и ваши данные — строго JSON/словари.
* **Используйте [`wonder-filter`](https://github.com/madgagarin/wonder-filter)** для ботов на **aiogram 3.x**, когда нужна прямая совместимость с `magic-filter` и однопроходный DI-захват в хендлеры.
* **Используйте `jit-filter`**, когда вы описываете переиспользуемые фильтры, роутеры событий, предикаты для ETL/потоков или извлечение данных в Python по словарям, dataclass или доменным объектам — и вам нужны **околонативная скорость, 0 зависимостей, поддержка `pickle` и отказоустойчивость**.
