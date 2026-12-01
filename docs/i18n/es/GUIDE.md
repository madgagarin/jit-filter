<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/GUIDE.md">English</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/GUIDE.md">Русский</a> •
  <strong>Español</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/GUIDE.md">简体中文</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/GUIDE.md">हिन्दी</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/GUIDE.md">日本語</a>
</p>

<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/README.md">README</a> •
  <strong>Guía de API</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/COMPARISON.md">Comparación</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md">Changelog</a>
</p>

---

# Guía de API de JIT-Filter

Referencia completa para **JIT-Filter** (`jit_filter`).

---

## 1. Operaciones básicas, acceso unificado y lógica

La sintaxis de atributos (`F.a.b`) resuelve atributos en objetos/dataclasses/modelos **y** claves en `dict` / `defaultdict` / `OrderedDict`:

```python
from jit_filter import F

# Acceso unificado a atributos de objeto y claves de diccionario
f = F.user.name == "Alice"

# Acceso explícito por clave, índice o slice
f = F["user"]["items"][0] == 42
f = F.nums[1:4] == [2, 3, 4]

# Llamadas a métodos (soporta argumentos posicionales y con nombre, incluidos F)
f = F.text.lower().startswith("hello")

# Aritmética (+, -, *, /, //, %, **, incluidas operaciones inversas) y unarios (-, +, abs)
f = (100 / F.val) >= 5
f = (F.val + 5) // 2 == 7
f = abs(F.delta) <= 10  # abs(None) devuelve 0 de forma segura

# Desplazamientos de bits y XOR (<<, >>, ^)
f = (F.flags ^ 0b10) > 0
f = (F.mask << 2) == 8

# Composición lógica con cortocircuito (&, |, ~)
f = ((F.user.age >= 18) & (F.user.role == "admin")) | ~(F.user.is_guest == True)
```

> **Importante:** Combina siempre los filtros con `&`, `|` y `~` (o `.not_()`). Los operadores `and`, `or` y `not` de Python fuerzan la conversión a `bool` y lanzan `TypeError: Use & or | instead of and/or`.

---

## 2. Llamables nativos (`filter`, `map`, `sorted`) y `.call_()`

Los filtros pueden invocarse directamente como funciones o mediante `.resolve` en bucles intensivos:

```python
adults = list(filter(F.age >= 18, users))
ids = list(map(F["id"], records))
top_users = sorted(users, key=F.score.resolve, reverse=True)

# Consejo: para máximo rendimiento en bucles críticos, pasa .resolve directamente:
fast_adults = list(filter((F.age >= 18).resolve, users))
```

> **Nota:** Llamar a una ruta de atributo simple como `F.score(arg)` construye una expresión de llamada a método (`obj.score(arg)`). Pasa `F.score.resolve` cuando uses una ruta de atributo como callback; las expresiones con operadores (`F.age >= 18`) y los accesos por índice (`F["id"]`) pueden llamarse directamente.

Para invocar una función guardada en una clave de diccionario, devuelta por una fábrica o dentro de una lista mapeada, usa `.call_(*args, **kwargs)`:

```python
f = F["fn"].call_(10)
f = F.get_factory().call_(5)
f = F.handlers[...].call_(event)
```

---

## 3. Mapeo multinivel `[...]` y agregadores

`Ellipsis` (`[...]`) se compila en comprensiones de listas anidadas de profundidad arbitraria `N`, junto con `.any()` y `.all()`:

```python
# Proyección y filtrado en 1D
f = F.order.items[...].sku
f = (F.order.items[...].price > 100).any()

# Mapeo anidado de profundidad arbitraria (2D, 3D, ...)
f = (F.matrix[...][...].val > 0).all()
f = (F.cube[...][...][...].val > 0).any()

# Lógica e inversión elemento a elemento en secuencias mapeadas
f = (F.items[...] > 2) & (F.items[...] < 8)
f = ~(F.items[...] == 0)
```

---

## 4. Predicados y métodos auxiliares

- **`.in_(container)` / `.not_in(container)`**: comprobación segura de pertenencia (`item in container`). Usa `set` / `frozenset` para búsquedas O(1).
- **`.contains(item)`**: comprobación inversa (`item in value`). Para negar, usa `~F.tags.contains("banned")`.
- **`.is_(other)` / `.is_not(other)`**: comprobación de identidad (`is` / `is not`); acepta constantes u otro `JitF` (`F.a.is_(F.b)`).
- **`.len()`**: `len(value)` seguro; devuelve `0` ante `None` u objetos sin longitud.
- **`.regexp(pattern, flags=0)`**: busca en cualquier posición de `str(value)` con `re.search` (acepta `str` o `re.Pattern`); devuelve `bool`, o `None` si el valor es `None`.
- **`.cast(type)`**: conversión segura `type(value)` (devuelve `None` si falla).
- **`.func(cb, *args, **kwargs)`**: transformación sin excepciones que llama a **`cb(value, *args, **kwargs)`** (el valor resuelto se pasa primero; los argumentos también pueden ser `JitF`).
- **`.attr_(name)`**: acceso validado por `str` a atributos/claves que coinciden con nombres reservados (`"resolve"`, `"extract"`, `"call_"`, `"any"`, palabras clave como `"for"`, etc.).
- **`.not_()`**: alias de `~`.

---

## 5. Captura de datos y extracción por lotes

```python
from jit_filter import F, extract_all

expr = (F.user.id.as_("uid") == 42) & (F.user.name.as_("uname") == "Alice")

# 1. Resolución booleana rápida (sin asignar diccionario)
assert expr.resolve(obj) is True

# 2. Extraer valores capturados como diccionario
assert expr.extract(obj) == {"uid": 42, "uname": "Alice"}

# 3. Resolución + captura en un solo paso (las ramas cortocircuitadas no se capturan)
matched, captured = expr.resolve_with_capture(obj)
assert matched is True
assert captured == {"uid": 42, "uname": "Alice"}

# 4. Evaluar un diccionario de expresiones JitF y constantes en una llamada
summary = extract_all({"id": F.user.id, "name": F.user.name, "schema": 1}, obj)
```

---

## 6. Tipado estático y exportaciones (`JitF`, `TypedF`, `create_typed_f`, `__version__`)

```python
from typing import cast

from jit_filter import JitF, __version__, create_typed_f

class User:
    id: int
    role: str

# Constructor tipado: el IDE autocompleta los campos del modelo (UF.role, UF.id)
UF = create_typed_f(User)
is_admin = cast(JitF, UF.role == "admin")
assert is_admin.resolve({"role": "admin"}) is True
```

> **Nota:** Estáticamente `create_typed_f(User)` tiene el tipo `User` (eso habilita el autocompletado), por lo que los verificadores de tipos ven `UF.role == "admin"` como `bool`. En tiempo de ejecución es un filtro `JitF`; envuélvelo en `typing.cast(JitF, ...)` si necesitas llamar a `.resolve()` bajo `mypy --strict`.

---

## 7. Serialización, seguridad en hilos y tolerancia a fallos

- **`pickle` y `copy` / `deepcopy`**: los filtros se serializan sin problemas para Redis, colas de tareas y `multiprocessing`.
- **Seguro para hilos y aislado**: la compilación concurrente es segura; los builtins y operadores se vinculan al importar el módulo.
- **Sin mutar `defaultdict` y compatible con arreglos**: `F.missing` y `F["missing"]` usan `.get()`; `[...]` itera arreglos tipo NumPy/Pandas sin provocar errores de `__bool__`.
- **Límite de profundidad AST**: las expresiones que superen **400** nodos AST lanzan `ValueError: AST too deep` al compilar.
