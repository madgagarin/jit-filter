# Security Policy

## Supported Versions

| Version | Supported |
| :--- | :---: |
| `1.x` | Yes |

## Security Model

JIT-Filter dynamically compiles Python filter expressions constructed in Python code via `F`. To ensure safe runtime evaluation:

- **Input validation**: Attribute names (`__getattr__`), keyword arguments (`call_`, `func`), `.attr_()`, and `.as_()` capture names are strictly validated and passed via isolated context variables rather than string interpolation.
- **Builtin isolation**: Builtin functions and operators are bound at module import time.
- **AST depth guard**: Expressions exceeding 400 AST nodes raise `ValueError: AST too deep` during compilation to prevent stack exhaustion and exponential AST bombs.

> **Important:** Do not pass untrusted end-user strings directly to `eval()` / `exec()` to build `F` expressions. If you accept query strings over HTTP from untrusted clients, use a string-based query DSL such as `jmespath`.

## Reporting a Vulnerability

If you discover a security vulnerability, please report it privately via [GitHub Security Advisories](https://github.com/madgagarin/jit-filter/security/advisories/new) or email `madgagarin@gmail.com`. Please do not open a public issue for undisclosed vulnerabilities.
