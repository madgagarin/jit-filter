<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/COMPARISON.md">English</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/COMPARISON.md">Русский</a> •
  <strong>Español</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/COMPARISON.md">简体中文</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/COMPARISON.md">हिन्दी</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/COMPARISON.md">日本語</a>
</p>

<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/README.md">README</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/GUIDE.md">Guía de API</a> •
  <strong>Comparación</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md">Changelog</a>
</p>

---

# Comparación arquitectónica: JIT-Filter vs alternativas en Python

Al filtrar, consultar o extraer campos de objetos y diccionarios anidados en Python, los desarrolladores suelen elegir entre cuatro enfoques. **JIT-Filter** combina la sintaxis declarativa de filtros con la velocidad del bytecode compilado de Python.

> **Nota:** ¿Buscas una comparación operador por operador con `magic-filter` para **aiogram 3.x**? Consulta [la comparación de `wonder-filter`](https://github.com/madgagarin/wonder-filter/blob/main/docs/COMPARISON.md).

---

## 1. Enfoques comparados

| Capacidad | `lambda` / `if-else` manual | `operator` (`attrgetter` / `itemgetter`) | DSL de cadenas (`jmespath`, `jsonpath-ng`) | Constructores AST interpretados (`glom`, `rule-engine`, `magic-filter`) | **JIT-Filter** |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Modelo de ejecución** | Bytecode nativo Python | Función C integrada | Intérprete de árbol | Intérprete de árbol | **Lazy JIT -> Bytecode nativo Python** |
| **Acceso `.` unificado `object` + `dict`** | No (manual) | No (APIs separadas) | No (solo `dict`/JSON) | Parcial (`glom` Sí, `magic-filter` No) | **Sí** |
| **Seguro ante `None` y sin excepciones** | No (`try/except` manual) | No (lanza errores) | Sí | Parcial | **Sí** |
| **Composición dinámica (`&`, `\|`, `~`)** | No | No | No (concatenación) | Sí | **Sí** |
| **`pickle` / Redis / `multiprocessing`** | No (`lambda` falla) | Sí | Sí | Parcial | **Sí** |
| **`repr` legible en logs** | No (`<lambda>`) | Parcial | Sí | Sí | **Sí (`<JitFilter: ...>`)** |
| **Autocompletado IDE / métodos Python** | Sí | No | No | Parcial | **Sí (`TypedF`, `.startswith()`, `.func()`)** |
| **Filtro + captura en un solo paso** | No | No | No | No | **Sí (`.resolve_with_capture()`)** |
| **Dependencias externas** | **0** | **0** | Paquete externo | Paquete externo | **0** |

---

## 2. Comparación de código lado a lado

Tarea: filtrar registros (que pueden ser **`dict`, dataclasses o modelos Pydantic**, con posibles `None` o campos ausentes) donde `user.age >= 18` y `user.role == "admin"`.

### Python seguro escrito a mano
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
*Rápido, pero verboso, difícil de componer dinámicamente y si se escribe como `lambda` no admite `pickle`.*

### DSL de consultas (`jmespath`)
```python
import jmespath

expr = jmespath.compile("user.age >= `18` && user.role == 'admin'")
matched = expr.search(record)  # Falla con objetos/dataclasses Python; ~29x más lento que jit-filter
```

### Constructor de especificaciones (`glom`)
```python
from glom import glom

spec = {"age": "user.age", "role": "user.role"}
res = glom(record, spec)  # Interpreta la especificación en cada llamada; ~90x más lento que jit-filter
```

### JIT-Filter
```python
from jit_filter import F

is_adult_admin = (F.user.age >= 18) & (F.user.role == "admin")
matched = is_adult_admin.resolve(record)  # Funciona con dict y objetos, picklable, ~83% de la velocidad manual
```

---

## 3. Rendimiento medido (Python 3.14)

### A. Frente a Python nativo escrito a mano (`benchmarks/vs_native_python.py`)
* **Consulta segura anidada** (`(F.user.age >= 18) & (F.user.role == 'admin')`): **~3.6M ops/s** (**~83%** de la velocidad de una función segura manual).
* **Mapeo de secuencias anidado** (`(F.items[...].price > 100).any()`): **~1.6M ops/s** (**~74%** de la velocidad de un bucle seguro manual).
* **Filtro + captura en un paso** (`resolve_with_capture`): **~1.9M ops/s**.

### B. Frente al ecosistema de consultas Python (`benchmarks/vs_ecosystem.py`)
* **Consulta anidada en `dict`** (`user.age >= 18 and user.role == 'admin'`):
  * **~29x–33x más rápido** que `jmespath` precompilado
  * **~90x–101x más rápido** que `glom`
  * **~16x–19x más rápido** que `magic-filter`
* **Objeto anidado + método** (`customer.tier == 'gold' & total >= 100 & code.startswith('ORD-')`):
  * **~108x–113x más rápido** que `glom`
  * **~8x–9x más rápido** que `magic-filter`
* **Proyección de secuencias** (`items[*].sku`):
  * **~11x más rápido** que `jmespath` precompilado
  * **~91x–102x más rápido** que `glom`

---

## 4. Cuándo usar cada herramienta

* **Usa `operator.itemgetter` / `attrgetter`** cuando solo necesites extraer un campo plano de registros uniformes sin `None` ni condiciones.
* **Usa `jmespath`** cuando las consultas lleguen como **cadenas no confiables por HTTP/JSON** desde clientes externos y tus datos sean estrictamente JSON/diccionarios.
* **Usa [`wonder-filter`](https://github.com/madgagarin/wonder-filter)** para bots de **aiogram 3.x** cuando quieras compatibilidad directa con `magic-filter` e inyección DI en handlers.
* **Usa `jit-filter`** para definir filtros componibles, enrutadores de eventos, predicados ETL/streaming o extractores anidados sobre diccionarios, dataclasses u objetos Python con **velocidad casi nativa, 0 dependencias, soporte de `pickle` y tolerancia a fallos**.
