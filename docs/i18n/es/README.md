<div align="center">

# JIT-Filter

**Motor de consultas, filtrado y extracción de datos en objetos y diccionarios con compilación JIT perezosa para Python 3.11+.**

[![CI](https://github.com/madgagarin/jit-filter/actions/workflows/tests.yml/badge.svg)](https://github.com/madgagarin/jit-filter/actions/workflows/tests.yml)
[![PyPI version](https://img.shields.io/pypi/v/jit-filter.svg)](https://pypi.org/project/jit-filter/)
[![Python versions](https://img.shields.io/pypi/pyversions/jit-filter.svg)](https://pypi.org/project/jit-filter/)
[![Dependencies: Zero](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](https://github.com/madgagarin/jit-filter/blob/main/pyproject.toml)
[![Typing: Typed](https://img.shields.io/badge/typing-typed-blue.svg)](https://github.com/madgagarin/jit-filter/blob/main/jit_filter/py.typed)
[![License: MPL-2.0](https://img.shields.io/github/license/madgagarin/jit-filter.svg)](https://github.com/madgagarin/jit-filter/blob/main/LICENSE)

<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/README.md">English</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/README.md">Русский</a> •
  <strong>Español</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/README.md">简体中文</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/README.md">हिन्दी</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/README.md">日本語</a>
</p>

<p align="center">
  <strong>README</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/GUIDE.md">Guía de API</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/COMPARISON.md">Comparación</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md">Changelog</a>
</p>

</div>

> **Nota:** ¿Desarrollas bots de Telegram con **aiogram 3.x**? Prueba [`wonder-filter`](https://github.com/madgagarin/wonder-filter) — nuestro adaptador compatible con `magic-filter` y con inyección DI en un solo paso mediante `.as_()`.

---

## ¿Por qué JIT-Filter?

Al filtrar y extraer datos de estructuras anidadas en Python, normalmente hay que elegir entre comodidad y rendimiento:

* **Las funciones `lambda` manuales** son rápidas, pero frágiles ante `None` o combinaciones de `dict`/`object`, **no se pueden serializar con `pickle`**, no se componen con `&` / `|` / `~` y aparecen como `<lambda>` en los logs.
* **Las librerías declarativas** (`jmespath`, `glom`, filtros AST interpretados) son expresivas y seguras ante `None`, pero recorren un árbol AST en Python en cada registro — perdiendo **10x–100x** de rendimiento o limitándose a cadenas JSON.

**JIT-Filter lleva la sintaxis familiar de expresiones `F`** (inspirada en Django `F()/Q()` y Polars) **a objetos y diccionarios en memoria, compilando la expresión a bytecode nativo de Python en la primera llamada.**

---

## Cómo funciona

Cuando escribes una expresión declarativa:

```python
rule = (F.user.age >= 18) & (F.user.role == "admin")
```

En la primera llamada a `.resolve(obj)`, JIT-Filter la compila una sola vez en una función aislada de bytecode de Python con variables locales `LOAD_FAST` y acceso unificado a `dict` y `object`:

```python
def _fn(obj, _cap=None, getattr=getattr, isinstance=isinstance, dict=dict, _ge=_ge, v0=18, v1="admin"):
    return (
        _ge(((_t.get("age") if isinstance((_t := (obj.get("user") if isinstance(obj, dict) else getattr(obj, "user", None))), dict) else getattr(_t, "age", None))), v0)
        and (((_t.get("role") if isinstance((_t := (obj.get("user") if isinstance(obj, dict) else getattr(obj, "user", None))), dict) else getattr(_t, "role", None))) == v1)
    )
```

Las llamadas posteriores se ejecutan directamente a velocidad de bytecode nativo de Python, sin recorrido AST, sin dependencias externas y con soporte completo de `pickle`.

---

## Características principales

- **Acceso unificado a objetos y diccionarios**: `F.user.profile.id` resuelve atributos de objetos/dataclasses/modelos Pydantic **y** claves de `dict` / `defaultdict` / `OrderedDict` (sin mutar `defaultdict`).
- **Llamables nativos**: pasa filtros directamente a `filter(F.age >= 18, users)` o `map(F["id"], rows)`, o usa `f.resolve` en bucles intensivos para máximo rendimiento. Usa `.call_(*args, **kwargs)` para invocar funciones almacenadas en diccionarios o listas.
- **Mapeo multinivel `[...]`**: recorrido anidado de secuencias de profundidad arbitraria (`(F.matrix[...][...].val > 0).all()`) compilado en comprensiones de listas nativas.
- **Captura en un solo paso**: `.as_("name")`, `.extract(obj)`, `.resolve_with_capture(obj) -> (result, captured)` o extracción por lotes con `extract_all(mapping, obj)`.
- **Operadores completos y tipado estático**: aritmética (incluido `//`), operaciones bit a bit (`<<`, `>>`, `^`), lógica cortocircuitada `&` / `|` / `~`, `in_` / `not_in` / `contains`, `is_` / `is_not`, `regexp(pattern, flags=0)`, `cast()`, `func()` y autocompletado IDE con `create_typed_f(Model)`.
- **Listo para producción**: 0 dependencias, seguro en hilos, serializable con `pickle` / `deepcopy`, compatible con arreglos tipo NumPy, sin excepciones ante `None`/errores de tipo y protegido contra inyección de código y bombas AST (`> 400`).

---

## Inicio rápido

```bash
pip install jit-filter
```

```python
from jit_filter import F

# 1. Compón consultas reutilizables para diccionarios y objetos
is_priority_order = (F.customer.age >= 18) & (F.customer.tier == "gold") & (F.items[...].price > 100).any()

orders = [
    {"customer": {"age": 28, "tier": "gold"}, "items": [{"price": 45}, {"price": 150}]},
    {"customer": {"age": 16, "tier": "gold"}, "items": [{"price": 200}]},
]

matched_orders = list(filter(is_priority_order, orders))
assert len(matched_orders) == 1

# 2. Validación y extracción en un solo paso
rule = (F.customer.tier.as_("tier") == "gold") & (F.items[...].price.as_("prices")).any()
ok, captured = rule.resolve_with_capture(orders[0])
assert ok is True
assert captured == {"tier": "gold", "prices": [45, 150]}

# 3. Extracción directa de clave/atributo en sorted() y map()
top_orders = sorted(orders, key=F.items[0].price.resolve, reverse=True)
assert top_orders[0]["items"][0]["price"] == 200
```

---

## Rendimiento medido

Pruebas ejecutadas en Python 3.14:

| Escenario | Rendimiento de JIT-Filter | Comparación |
| :--- | :---: | :--- |
| **Consulta en `dict`/objeto anidado** (`(F.user.age >= 18) & (F.user.role == 'admin')`) | **~3.3M–3.8M ops/s** | **~83%** de función segura escrita a mano; **~29x–33x más rápido** que `jmespath`; **~90x–101x** que `glom`; **~16x–19x** que `magic-filter` |
| **Objeto anidado + método** (`customer.tier == 'gold' & total >= 100 & code.startswith('ORD-')`) | **~1.4M–1.5M ops/s** | **~108x–113x más rápido** que `glom`; **~8x–9x más rápido** que `magic-filter` |
| **Mapeo de secuencias** (`(F.items[...].price > 100).any()` / `items[*].sku`) | **~1.6M–2.8M ops/s** | **~74%** de bucle seguro manual; **~11x más rápido** que `jmespath`; **~91x–102x** que `glom` |
| **Filtro + captura en un paso** (`resolve_with_capture`) | **~1.9M ops/s** | Validación y extracción de diccionario en una sola pasada |

> **Consejo:** Ejecuta las pruebas localmente:
> ```bash
> # Sin dependencias externas (vs Python manual y módulo operator):
> python benchmarks/vs_native_python.py
>
> # Frente al ecosistema Python (instala jmespath, glom, magic-filter):
> pip install -e ".[bench]"
> python benchmarks/vs_ecosystem.py
> ```

---

## Documentación y comunidad

* **[Guía de API](https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/GUIDE.md)**: referencia completa de operadores, `[...]`, `.as_()`, `.call_()`, `extract_all()` y `create_typed_f()`.
* **[Comparación arquitectónica](https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/COMPARISON.md)**: comparación entre `jit-filter`, `lambda`, `operator`, `jmespath` y `glom`.
* **[Changelog](https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md)** • **[Contributing](https://github.com/madgagarin/jit-filter/blob/main/CONTRIBUTING.md)** • **[Security Policy](https://github.com/madgagarin/jit-filter/blob/main/SECURITY.md)**
* **[wonder-filter](https://github.com/madgagarin/wonder-filter)**: adaptador para `aiogram 3.x`.

---

## Licencia

Este proyecto está bajo la licencia **Mozilla Public License 2.0 (MPL 2.0)**. Consulta [LICENSE](https://github.com/madgagarin/jit-filter/blob/main/LICENSE) para más detalles.

Copyright (c) 2025-2026 Dmitry Gagarin aka madgagarin.
