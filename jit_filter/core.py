# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Copyright (c) 2025-2026 Dmitry Gagarin aka madgagarin

from collections.abc import Callable, Mapping
from copy import deepcopy as copy_deepcopy
from itertools import count as itertools_count
from keyword import iskeyword as keyword_iskeyword
from operator import (
    add as op_add,
)
from operator import (
    floordiv as op_floordiv,
)
from operator import (
    lshift as op_lshift,
)
from operator import (
    mod as op_mod,
)
from operator import (
    mul as op_mul,
)
from operator import (
    pow as op_pow,
)
from operator import (
    rshift as op_rshift,
)
from operator import (
    sub as op_sub,
)
from operator import (
    truediv as op_truediv,
)
from operator import (
    xor as op_xor,
)
from re import (
    Pattern as RePattern,
)
from re import (
    compile as re_compile,
)
from re import (
    findall as re_findall,
)
from typing import Any, ClassVar, Generic, Self, TypeVar
from typing import cast as typing_cast

T = TypeVar("T")

_MAX_AST_DEPTH = 400
_MISSING = object()
_CTX_SEQ = itertools_count()
_builtin_getattr = getattr
_builtin_len = len
_builtin_abs = abs
_builtin_bool = bool
_builtin_str = str
_builtin_any = any
_builtin_all = all
_builtin_iter = iter
_builtin_zip = zip
_builtin_isinstance = isinstance


def _next_var() -> str:
    return f"v{next(_CTX_SEQ)}"


def _in(item: Any, container: Any) -> bool:
    try:
        return item in container
    except Exception:
        return False


def _lt(a: Any, b: Any, _bool: Callable[[Any], bool] = _builtin_bool) -> bool:
    try:
        return _bool(a < b)
    except Exception:
        return False


def _le(a: Any, b: Any, _bool: Callable[[Any], bool] = _builtin_bool) -> bool:
    try:
        return _bool(a <= b)
    except Exception:
        return False


def _gt(a: Any, b: Any, _bool: Callable[[Any], bool] = _builtin_bool) -> bool:
    try:
        return _bool(a > b)
    except Exception:
        return False


def _ge(a: Any, b: Any, _bool: Callable[[Any], bool] = _builtin_bool) -> bool:
    try:
        return _bool(a >= b)
    except Exception:
        return False


def _sm(op: Callable[[Any, Any], Any], a: Any, b: Any) -> Any:
    if a is None or b is None:
        return None
    try:
        return op(a, b)
    except Exception:
        return None


def _sg(
    obj: Any,
    attr: str,
    _isinstance: Any = _builtin_isinstance,
    _dict: type = dict,
    _getattr: Any = _builtin_getattr,
) -> Any:
    if _isinstance(obj, _dict):
        return obj.get(attr)
    return _getattr(obj, attr, None)


def _si(
    target: Any,
    key: Any,
    _isinstance: Any = _builtin_isinstance,
    _dict: type = dict,
) -> Any:
    if target is None:
        return None
    if _isinstance(target, _dict):
        try:
            return target.get(key)
        except Exception:
            return None
    try:
        return target[key]
    except Exception:
        return None


def _slp(target: Any, *args: Any) -> Any:
    if target is None:
        return None
    try:
        return target(*args)
    except Exception:
        return None


def _sl(target: Any, *args: Any, **kwargs: Any) -> Any:
    if target is None:
        return None
    try:
        return target(*args, **kwargs)
    except Exception:
        return None


def _sln(val: Any, _len: Any = _builtin_len) -> Any:
    try:
        return _len(val)
    except Exception:
        return 0


def _neg(v: Any) -> Any:
    if v is None:
        return None
    try:
        return -v
    except Exception:
        return None


def _pos(v: Any) -> Any:
    if v is None:
        return None
    try:
        return +v
    except Exception:
        return None


def _abs(v: Any, _abs_fn: Any = _builtin_abs) -> Any:
    if v is None:
        return 0
    try:
        return _abs_fn(v)
    except Exception:
        return None


def _re(
    pat: RePattern[str],
    v: Any,
    _str: Callable[[Any], str] = _builtin_str,
    _bool: Callable[[Any], bool] = _builtin_bool,
) -> bool | None:
    if v is None:
        return None
    try:
        return _bool(pat.search(_str(v)))
    except Exception:
        return None


def _it(val: Any, _isinstance: Any = _builtin_isinstance, _iter: Any = _builtin_iter) -> Any:
    if val is None:
        return ()
    if _isinstance(val, (list, tuple, set, frozenset)):
        return val
    try:
        _iter(val)
        return val
    except TypeError:
        return ()


def _any_d(
    val: Any,
    depth: int,
    _any: Callable[[Any], bool] = _builtin_any,
    _bool: Callable[[Any], bool] = _builtin_bool,
) -> bool:
    if depth <= 1:
        return _bool(_any(_it(val)))
    return _bool(_any(_any_d(item, depth - 1) for item in _it(val)))


def _all_d(
    val: Any,
    depth: int,
    _all: Callable[[Any], bool] = _builtin_all,
    _bool: Callable[[Any], bool] = _builtin_bool,
) -> bool:
    if depth <= 1:
        return _bool(_all(_it(val)))
    return _bool(_all(_all_d(item, depth - 1) for item in _it(val)))


def _ew_and(a: Any, b: Any, depth: int, _zip: Any = _builtin_zip) -> list[Any]:
    if depth <= 1:
        return [x and y for x, y in _zip(_it(a), _it(b), strict=False)]
    return [_ew_and(x, y, depth - 1) for x, y in _zip(_it(a), _it(b), strict=False)]


def _ew_or(a: Any, b: Any, depth: int, _zip: Any = _builtin_zip) -> list[Any]:
    if depth <= 1:
        return [x or y for x, y in _zip(_it(a), _it(b), strict=False)]
    return [_ew_or(x, y, depth - 1) for x, y in _zip(_it(a), _it(b), strict=False)]


def _ca(cap: dict[str, Any] | None, name: str, val: Any) -> Any:
    if cap is not None:
        cap[name] = val
    return val


def _ev(sub: "JitF", obj: Any, cap: dict[str, Any] | None) -> Any:
    fn = sub._compiled_func
    if fn is None:
        fn = sub._compile_lambda()
        sub._compiled_func = fn
        sub.resolve = fn
    return fn(obj, cap)


def _unwrap_it(expr: str) -> str:
    out: list[str] = []
    i = 0
    n = len(expr)
    in_quote: str | None = None
    while i < n:
        ch = expr[i]
        if in_quote is not None:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(expr[i + 1])
                i += 2
                continue
            if ch == in_quote:
                in_quote = None
            i += 1
            continue
        if ch in ("'", '"'):
            in_quote = ch
            out.append(ch)
            i += 1
            continue
        if expr.startswith("_it(", i) and (i == 0 or not (expr[i - 1].isalnum() or expr[i - 1] == "_")):
            j = i + 4
            depth = 1
            q: str | None = None
            while j < n and depth > 0:
                c = expr[j]
                if q is not None:
                    if c == "\\" and j + 1 < n:
                        j += 2
                        continue
                    if c == q:
                        q = None
                elif c in ("'", '"'):
                    q = c
                elif c == "(":
                    depth += 1
                elif c == ")":
                    depth -= 1
                j += 1
            inner = _unwrap_it(expr[i + 4 : j - 1])
            out.append(f"({inner})")
            i = j
            continue
        out.append(ch)
        i += 1
    return "".join(out)


_DEFAULT_CONTEXT: dict[str, Any] = {
    "getattr": getattr,
    "isinstance": isinstance,
    "dict": dict,
    "any": any,
    "all": all,
    "len": len,
    "bool": bool,
    "str": str,
    "abs": abs,
    "op_add": op_add,
    "op_sub": op_sub,
    "op_mul": op_mul,
    "op_truediv": op_truediv,
    "op_floordiv": op_floordiv,
    "op_mod": op_mod,
    "op_pow": op_pow,
    "op_rshift": op_rshift,
    "op_lshift": op_lshift,
    "op_xor": op_xor,
    "_in": _in,
    "_lt": _lt,
    "_le": _le,
    "_gt": _gt,
    "_ge": _ge,
    "_sm": _sm,
    "_sg": _sg,
    "_si": _si,
    "_sl": _sl,
    "_slp": _slp,
    "_sln": _sln,
    "_neg": _neg,
    "_pos": _pos,
    "_abs": _abs,
    "_re": _re,
    "_it": _it,
    "_any_d": _any_d,
    "_all_d": _all_d,
    "_ew_and": _ew_and,
    "_ew_or": _ew_or,
    "_ca": _ca,
    "_ev": _ev,
}
_DEFAULT_KEYS: frozenset[str] = frozenset(_DEFAULT_CONTEXT)


class JitF:
    """Lazy JIT-compiled declarative filter, query, and extraction builder."""

    __slots__ = (
        "_ast_depth",
        "_compiled_func",
        "_context",
        "_depth",
        "_expr",
        "_hc",
        "_is_attr",
        "_m",
        "_pre",
        "_repr",
        "resolve",
    )

    _RES: ClassVar[set[str]] = {
        "resolve",
        "resolve_with_capture",
        "extract",
        "call_",
        "as_",
        "any",
        "all",
        "in_",
        "not_in",
        "contains",
        "is_",
        "is_not",
        "len",
        "regexp",
        "func",
        "cast",
        "attr_",
        "not_",
    }

    _expr: str
    _repr: str
    _context: dict[str, Any]
    _m: bool
    _compiled_func: Callable[..., Any] | None
    _hc: bool
    _depth: int
    _ast_depth: int
    _is_attr: bool
    _pre: tuple[tuple[str, str], ...]
    resolve: Callable[[Any], Any]

    def __init__(
        self,
        expr: str = "obj",
        context: dict[str, Any] | None = None,
        repr_str: str = "F",
        is_mapped: bool = False,
        has_capture: bool = False,
        depth: int = 0,
        ast_depth: int = 0,
        is_attr: bool = False,
        pre: tuple[tuple[str, str], ...] = (),
    ) -> None:
        self._expr = expr
        self._repr = repr_str
        self._m = is_mapped
        self._hc = has_capture
        self._compiled_func = None
        self._depth = depth
        self._ast_depth = ast_depth
        self._is_attr = is_attr
        self._pre = pre
        self._context = context if context is not None else _DEFAULT_CONTEXT.copy()
        self.resolve = self._resolve_uncompiled

    def _create_new(
        self,
        e: str,
        r: str,
        cu: dict[str, Any] | None = None,
        m: bool | None = None,
        hc: bool | None = None,
        d: int | None = None,
        ad: int | None = None,
        ia: bool = False,
        pre: tuple[tuple[str, str], ...] | None = None,
    ) -> Self:
        new_ad = (self._ast_depth if ad is None else ad) + 1
        if new_ad > _MAX_AST_DEPTH:
            e = "None"
            r = self._repr if len(self._repr) <= 256 else "..."
            nc = _DEFAULT_CONTEXT.copy()
            new_pre: tuple[tuple[str, str], ...] = ()
        else:
            nc = self._context.copy()
            if cu:
                nc.update(cu)
            new_pre = self._pre if pre is None else pre
            if not (self._m if m is None else m) and not (self._hc if hc is None else hc) and e.count("(") > 60:
                pvar = f"_p{next(_CTX_SEQ)}"
                new_pre = (*new_pre, (pvar, e))
                e = pvar
        return type(self)(
            expr=e,
            context=nc,
            repr_str=r,
            is_mapped=self._m if m is None else m,
            has_capture=self._hc if hc is None else hc,
            depth=self._depth if d is None else d,
            ast_depth=new_ad,
            is_attr=ia,
            pre=new_pre,
        )

    @property
    def _var(self) -> str:
        return f"item_{self._depth}" if self._depth > 0 else "x"

    @staticmethod
    def _hoist_walrus(expr: str) -> tuple[str, tuple[tuple[str, str], ...]]:
        if ":=" not in expr:
            return expr, ()
        pvar = f"_p{next(_CTX_SEQ)}"
        return pvar, ((pvar, expr),)

    def _wrap_mapping(self, leaf_func: Callable[[str], str]) -> tuple[str, tuple[tuple[str, str], ...]]:
        src, ep = self._hoist_walrus(self._expr)
        d = self._depth
        if d <= 1:
            var = self._var
            return f"([{leaf_func(var)} for {var} in _it({src})])", ep
        expr = leaf_func(f"item_{d}")
        for k in range(d, 1, -1):
            prev_var = f"item_{k - 1}"
            curr_var = f"item_{k}"
            expr = f"[{expr} for {curr_var} in _it({prev_var})]"
        return f"([{expr} for item_1 in _it({src})])", ep

    def _wrap_mapping_with_other(
        self, oe: str, cache_other: bool, leaf_func: Callable[[str, str], str]
    ) -> tuple[str, tuple[tuple[str, str], ...]]:
        src, ep_s = self._hoist_walrus(self._expr)
        if ":=" in oe:
            oval, ep_o = self._hoist_walrus(oe)
            cache_other = False
        else:
            oval = "_v" if cache_other else oe
            ep_o = ()
        ep = ep_s + ep_o
        d = self._depth
        if d <= 1:
            var = self._var
            body = leaf_func(var, oval)
            if cache_other:
                return f"([{body} for _v in [{oe}] for {var} in _it({src})])", ep
            return f"([{body} for {var} in _it({src})])", ep
        expr = leaf_func(f"item_{d}", oval)
        for k in range(d, 1, -1):
            prev_var = f"item_{k - 1}"
            curr_var = f"item_{k}"
            expr = f"[{expr} for {curr_var} in _it({prev_var})]"
        if cache_other:
            return f"([{expr} for _v in [{oe}] for item_1 in _it({src})])", ep
        return f"([{expr} for item_1 in _it({src})])", ep

    def _wrap_other_mapping(
        self, oe: str, od: int, se: str, cache_self: bool, leaf_func: Callable[[str, str], str]
    ) -> tuple[str, tuple[tuple[str, str], ...]]:
        osrc, ep_o = self._hoist_walrus(oe)
        if ":=" in se:
            sval, ep_s = self._hoist_walrus(se)
            cache_self = False
        else:
            sval = "_v" if cache_self else se
            ep_s = ()
        ep = ep_s + ep_o
        if od <= 1:
            var = f"item_{od}" if od > 0 else "x"
            body = leaf_func(sval, var)
            if cache_self:
                return f"([{body} for _v in [{se}] for {var} in _it({osrc})])", ep
            return f"([{body} for {var} in _it({osrc})])", ep
        expr = leaf_func(sval, f"item_{od}")
        for k in range(od, 1, -1):
            prev_var = f"item_{k - 1}"
            curr_var = f"item_{k}"
            expr = f"[{expr} for {curr_var} in _it({prev_var})]"
        if cache_self:
            return f"([{expr} for _v in [{se}] for item_1 in _it({osrc})])", ep
        return f"([{expr} for item_1 in _it({osrc})])", ep

    @staticmethod
    def _attr_expr(target: str, attr_code: str) -> str:
        if target in ("obj", "x") or target.startswith("item_"):
            return (
                f"({target}.get({attr_code}) if isinstance({target}, dict) else getattr({target}, {attr_code}, None))"
            )
        if "_sl" not in target and "_ca" not in target:
            return f"(_t.get({attr_code}) if isinstance((_t := {target}), dict) else getattr(_t, {attr_code}, None))"
        return f"_sg({target}, {attr_code})"

    def __getattr__(self, item: str) -> Any:
        if item in JitF._RES or item.startswith("_"):
            return object.__getattribute__(self, item)
        if type(item) is not str or not item.isidentifier() or keyword_iskeyword(item):
            raise ValueError(f"Invalid attribute name: {item!r}")

        if self._m:
            e, ep = self._wrap_mapping(lambda var: self._attr_expr(var, repr(item)))
            return self._create_new(e, f"{self._repr}.{item}", ia=True, pre=self._pre + ep)
        e = self._attr_expr(self._expr, repr(item))
        return self._create_new(e, f"{self._repr}.{item}", ia=True)

    def attr_(self, item: str) -> Self:
        """Access an attribute or dict key safely by string name (including reserved names)."""
        if not isinstance(item, str):
            raise TypeError(f"Attribute name must be a string, got {type(item).__name__}")
        vn = _next_var()
        cu = {vn: item}
        if self._m:
            e, ep = self._wrap_mapping(lambda var: self._attr_expr(var, vn))
            return self._create_new(e, f"{self._repr}.attr_({item!r})", cu=cu, ia=True, pre=self._pre + ep)
        e = self._attr_expr(self._expr, vn)
        return self._create_new(e, f"{self._repr}.attr_({item!r})", cu=cu, ia=True)

    def __getitem__(self, key: Any) -> Self:
        if key is Ellipsis:
            ia = self._is_attr or (self._expr == "obj")
            return self._create_new(self._expr, f"{self._repr}[...]", m=True, d=self._depth + 1, ia=ia)
        vn = _next_var()
        cu = {vn: key}
        if self._m:
            e, ep = self._wrap_mapping(lambda var: f"_si({var}, {vn})")
            return self._create_new(e, f"{self._repr}[{key!r}]", cu=cu, ia=False, pre=self._pre + ep)
        e = f"_si({self._expr}, {vn})"
        return self._create_new(e, f"{self._repr}[{key!r}]", cu=cu, ia=False)

    def _collect_call_args(
        self, args: tuple[Any, ...], kwargs: dict[str, Any]
    ) -> tuple[list[str], dict[str, Any], bool, int, tuple[tuple[str, str], ...]]:
        ae: list[str] = []
        cu: dict[str, Any] = {}
        hc = self._hc
        extra_ad = 0
        extra_pre: list[tuple[str, str]] = list(self._pre)
        for a in args:
            if isinstance(a, JitF):
                cu.update(a._context)
                ae.append(a._expr)
                hc |= a._hc
                extra_ad += a._ast_depth
                extra_pre.extend(a._pre)
            else:
                vn = _next_var()
                cu[vn] = a
                ae.append(vn)
        for k, v in kwargs.items():
            if type(k) is not str or not k.isidentifier() or keyword_iskeyword(k):
                raise ValueError(f"Invalid keyword argument name: {k!r}")
            if isinstance(v, JitF):
                cu.update(v._context)
                ae.append(f"{k}={v._expr}")
                hc |= v._hc
                extra_ad += v._ast_depth
                extra_pre.extend(v._pre)
            else:
                vn = _next_var()
                cu[vn] = v
                ae.append(f"{k}={vn}")
        return ae, cu, hc, extra_ad, tuple(dict.fromkeys(extra_pre))

    def call_(self, *args: Any, **kwargs: Any) -> Self:
        """Explicitly build a callable invocation expression on the current target."""
        ae, cu, hc, extra_ad, merged_pre = self._collect_call_args(args, kwargs)
        s = ", ".join(ae)
        if kwargs:
            if self._m:
                e, ep = self._wrap_mapping(lambda var: f"_sl({var}, {s})")
                merged_pre = tuple(dict.fromkeys(merged_pre + ep))
            else:
                e = f"_sl({self._expr}, {s})"
        elif s:
            if self._m:
                e, ep = self._wrap_mapping(lambda var: f"_slp({var}, {s})")
                merged_pre = tuple(dict.fromkeys(merged_pre + ep))
            else:
                e = f"_slp({self._expr}, {s})"
        elif self._m:
            e, ep = self._wrap_mapping(lambda var: f"_slp({var})")
            merged_pre = tuple(dict.fromkeys(merged_pre + ep))
        else:
            e = f"_slp({self._expr})"
        return self._create_new(
            e, f"{self._repr}(...)", cu=cu, hc=hc, ad=self._ast_depth + extra_ad, ia=False, pre=merged_pre
        )

    def __call__(self, obj: Any = _MISSING, /, *args: Any, **kwargs: Any) -> Any:
        if not self._is_attr and not args and not kwargs and obj is not _MISSING:
            return self.resolve(obj)
        if obj is _MISSING:
            return self.call_(**kwargs)
        return self.call_(obj, *args, **kwargs)

    @staticmethod
    def _format_binop(op_n: str, a1: str, a2: str) -> str:
        if op_n == "eq":
            return f"({a1} == {a2})"
        if op_n == "ne":
            return f"({a1} != {a2})"
        if op_n == "contains":
            return f"_in({a2}, {a1})"
        if op_n in ("lt", "le", "gt", "ge"):
            return f"_{op_n}({a1}, {a2})"
        return f"_sm(op_{op_n}, {a1}, {a2})"

    def _build_op(self, other: Any, op_n: str, fmt: str, sw: bool = False) -> Self:
        cu: dict[str, Any] = {}
        hc = self._hc
        om = False
        od = 0
        other_ad = 0
        merged_pre = self._pre
        is_other_f = isinstance(other, JitF)
        if is_other_f:
            cu.update(other._context)
            oe, orp = other._expr, other._repr
            hc |= other._hc
            om = other._m
            od = other._depth
            other_ad = other._ast_depth
            if other._pre:
                merged_pre = tuple(dict.fromkeys(merged_pre + other._pre))
        else:
            vn = _next_var()
            cu[vn] = other
            oe, orp = vn, repr(other)

        if self._m and om:
            im = False
            new_d = 0
            a1, a2 = (oe, self._expr) if sw else (self._expr, oe)
            b_expr = self._format_binop(op_n, a1, a2)
        elif self._m:
            im = True
            new_d = self._depth
            b_expr, ep = self._wrap_mapping_with_other(
                oe,
                is_other_f,
                lambda var, oval: self._format_binop(op_n, oval, var) if sw else self._format_binop(op_n, var, oval),
            )
            if ep:
                merged_pre = tuple(dict.fromkeys(merged_pre + ep))
        elif om:
            im = True
            new_d = od
            b_expr, ep = self._wrap_other_mapping(
                oe,
                od,
                self._expr,
                True,
                lambda sval, var: self._format_binop(op_n, var, sval) if sw else self._format_binop(op_n, sval, var),
            )
            if ep:
                merged_pre = tuple(dict.fromkeys(merged_pre + ep))
        else:
            im = False
            new_d = 0
            a1, a2 = (oe, self._expr) if sw else (self._expr, oe)
            b_expr = self._format_binop(op_n, a1, a2)

        return self._create_new(
            b_expr,
            fmt.format(self=self._repr, other=orp),
            cu=cu,
            hc=hc,
            m=im,
            d=new_d,
            ad=self._ast_depth + other_ad,
            ia=False,
            pre=merged_pre,
        )

    def __eq__(self, o: Any) -> Self:  # type: ignore[override]
        return self._build_op(o, "eq", "({self} == {other})")

    def __ne__(self, o: Any) -> Self:  # type: ignore[override]
        return self._build_op(o, "ne", "({self} != {other})")

    def __lt__(self, o: Any) -> Self:
        return self._build_op(o, "lt", "({self} < {other})")

    def __le__(self, o: Any) -> Self:
        return self._build_op(o, "le", "({self} <= {other})")

    def __gt__(self, o: Any) -> Self:
        return self._build_op(o, "gt", "({self} > {other})")

    def __ge__(self, o: Any) -> Self:
        return self._build_op(o, "ge", "({self} >= {other})")

    def __add__(self, o: Any) -> Self:
        return self._build_op(o, "add", "({self} + {other})")

    def __radd__(self, o: Any) -> Self:
        return self._build_op(o, "add", "({other} + {self})", True)

    def __sub__(self, o: Any) -> Self:
        return self._build_op(o, "sub", "({self} - {other})")

    def __rsub__(self, o: Any) -> Self:
        return self._build_op(o, "sub", "({other} - {self})", True)

    def __mul__(self, o: Any) -> Self:
        return self._build_op(o, "mul", "({self} * {other})")

    def __rmul__(self, o: Any) -> Self:
        return self._build_op(o, "mul", "({other} * {self})", True)

    def __truediv__(self, o: Any) -> Self:
        return self._build_op(o, "truediv", "({self} / {other})")

    def __rtruediv__(self, o: Any) -> Self:
        return self._build_op(o, "truediv", "({other} / {self})", True)

    def __floordiv__(self, o: Any) -> Self:
        return self._build_op(o, "floordiv", "({self} // {other})")

    def __rfloordiv__(self, o: Any) -> Self:
        return self._build_op(o, "floordiv", "({other} // {self})", True)

    def __mod__(self, o: Any) -> Self:
        return self._build_op(o, "mod", "({self} % {other})")

    def __rmod__(self, o: Any) -> Self:
        return self._build_op(o, "mod", "({other} % {self})", True)

    def __pow__(self, o: Any) -> Self:
        return self._build_op(o, "pow", "({self} ** {other})")

    def __rpow__(self, o: Any) -> Self:
        return self._build_op(o, "pow", "({other} ** {self})", True)

    def __rshift__(self, o: Any) -> Self:
        return self._build_op(o, "rshift", "({self} >> {other})")

    def __rrshift__(self, o: Any) -> Self:
        return self._build_op(o, "rshift", "({other} >> {self})", True)

    def __lshift__(self, o: Any) -> Self:
        return self._build_op(o, "lshift", "({self} << {other})")

    def __rlshift__(self, o: Any) -> Self:
        return self._build_op(o, "lshift", "({other} << {self})", True)

    def __xor__(self, o: Any) -> Self:
        return self._build_op(o, "xor", "({self} ^ {other})")

    def __rxor__(self, o: Any) -> Self:
        return self._build_op(o, "xor", "({other} ^ {self})", True)

    def _build_logic(self, o: Any, kw: str, sym: str, ew_fn: str, sw: bool = False) -> Self:
        cu: dict[str, Any] = {}
        hc = self._hc
        om = False
        od = 0
        other_ad = 0
        merged_pre = self._pre
        is_other_f = isinstance(o, JitF)
        if is_other_f:
            cu.update(o._context)
            oe, orp = o._expr, o._repr
            hc |= o._hc
            om = o._m
            od = o._depth
            other_ad = o._ast_depth
            if o._pre:
                merged_pre = tuple(dict.fromkeys(merged_pre + o._pre))
        else:
            vn = _next_var()
            cu[vn] = o
            oe, orp = vn, repr(o)

        if not self._m and not om:
            im = False
            new_d = 0
            if not sw and is_other_f and o._pre:
                cu = {}
                vn = _next_var()
                cu[vn] = o
                merged_pre = self._pre
                e = f"({self._expr} {kw} _ev({vn}, obj, _cap))"
            elif sw and self._pre:
                vn = _next_var()
                cu[vn] = self
                merged_pre = o._pre if is_other_f else ()
                e = f"({oe} {kw} _ev({vn}, obj, _cap))"
            else:
                a1, a2 = (oe, self._expr) if sw else (self._expr, oe)
                e = f"({a1} {kw} {a2})"
        elif self._m and om:
            im = True
            new_d = max(self._depth, od)
            a1, a2 = (oe, self._expr) if sw else (self._expr, oe)
            e = f"{ew_fn}({a1}, {a2}, {new_d})"
        elif self._m:
            im = True
            new_d = self._depth
            e, ep = self._wrap_mapping_with_other(
                oe,
                is_other_f,
                lambda var, oval: f"({oval} {kw} {var})" if sw else f"({var} {kw} {oval})",
            )
            if ep:
                merged_pre = tuple(dict.fromkeys(merged_pre + ep))
        else:
            im = True
            new_d = od
            e, ep = self._wrap_other_mapping(
                oe,
                od,
                self._expr,
                True,
                lambda sval, var: f"({var} {kw} {sval})" if sw else f"({sval} {kw} {var})",
            )
            if ep:
                merged_pre = tuple(dict.fromkeys(merged_pre + ep))

        repr_str = f"({orp} {sym} {self._repr})" if sw else f"({self._repr} {sym} {orp})"
        return self._create_new(
            e, repr_str, cu=cu, hc=hc, m=im, d=new_d, ad=self._ast_depth + other_ad, ia=False, pre=merged_pre
        )

    def __and__(self, o: Any) -> Self:
        return self._build_logic(o, "and", "&", "_ew_and")

    def __rand__(self, o: Any) -> Self:
        return self._build_logic(o, "and", "&", "_ew_and", sw=True)

    def __or__(self, o: Any) -> Self:
        return self._build_logic(o, "or", "|", "_ew_or")

    def __ror__(self, o: Any) -> Self:
        return self._build_logic(o, "or", "|", "_ew_or", sw=True)

    def __invert__(self) -> Self:
        if self._m:
            e, ep = self._wrap_mapping(lambda var: f"(not {var})")
            return self._create_new(e, f"(~{self._repr})", ia=False, pre=self._pre + ep)
        return self._create_new(f"(not {self._expr})", f"(~{self._repr})", ia=False)

    def not_(self) -> Self:
        """Invert the filter expression (equivalent to ``~``)."""
        return self.__invert__()

    def __abs__(self) -> Self:
        if self._m:
            e, ep = self._wrap_mapping(lambda var: f"_abs({var})")
            return self._create_new(e, f"abs({self._repr})", ia=False, pre=self._pre + ep)
        return self._create_new(f"_abs({self._expr})", f"abs({self._repr})", ia=False)

    def __neg__(self) -> Self:
        if self._m:
            e, ep = self._wrap_mapping(lambda var: f"_neg({var})")
            return self._create_new(e, f"(-{self._repr})", ia=False, pre=self._pre + ep)
        return self._create_new(f"_neg({self._expr})", f"(-{self._repr})", ia=False)

    def __pos__(self) -> Self:
        if self._m:
            e, ep = self._wrap_mapping(lambda var: f"_pos({var})")
            return self._create_new(e, f"(+{self._repr})", ia=False, pre=self._pre + ep)
        return self._create_new(f"_pos({self._expr})", f"(+{self._repr})", ia=False)

    def in_(self, it: Any) -> Self:
        """Check whether the resolved value is a member of ``it``."""
        return self._build_op(it, "contains", "({self} in {other})", True)

    def not_in(self, it: Any) -> Self:
        """Check whether the resolved value is not a member of ``it``."""
        return ~self.in_(it)

    def contains(self, it: Any) -> Self:
        """Check whether the resolved value contains ``it``."""
        return self._build_op(it, "contains", "({self}.contains({other}))")

    def _build_is(self, v: Any, op_kw: str, repr_kw: str) -> Self:
        cu: dict[str, Any] = {}
        hc = self._hc
        om = False
        od = 0
        other_ad = 0
        merged_pre = self._pre
        is_other_f = isinstance(v, JitF)
        if is_other_f:
            cu.update(v._context)
            oe, orp = v._expr, v._repr
            hc |= v._hc
            om = v._m
            od = v._depth
            other_ad = v._ast_depth
            if v._pre:
                merged_pre = tuple(dict.fromkeys(merged_pre + v._pre))
        else:
            vn = _next_var()
            cu[vn] = v
            oe, orp = vn, repr(v)

        if self._m and om:
            im = False
            new_d = 0
            e = f"({self._expr} {op_kw} {oe})"
        elif self._m:
            im = True
            new_d = self._depth
            e, ep = self._wrap_mapping_with_other(oe, is_other_f, lambda var, oval: f"({var} {op_kw} {oval})")
            if ep:
                merged_pre = tuple(dict.fromkeys(merged_pre + ep))
        elif om:
            im = True
            new_d = od
            e, ep = self._wrap_other_mapping(oe, od, self._expr, True, lambda sval, var: f"({sval} {op_kw} {var})")
            if ep:
                merged_pre = tuple(dict.fromkeys(merged_pre + ep))
        else:
            im = False
            new_d = 0
            e = f"({self._expr} {op_kw} {oe})"

        return self._create_new(
            e,
            f"({self._repr} {repr_kw} {orp})",
            cu=cu,
            hc=hc,
            m=im,
            d=new_d,
            ad=self._ast_depth + other_ad,
            ia=False,
            pre=merged_pre,
        )

    def is_(self, v: Any) -> Self:
        """Check object identity with ``v`` using Python's ``is`` operator."""
        return self._build_is(v, "is", "is")

    def is_not(self, v: Any) -> Self:
        """Check object non-identity with ``v`` using Python's ``is not`` operator."""
        return self._build_is(v, "is not", "is not")

    def len(self) -> Self:
        """Return ``len(value)``, or ``0`` if the value has no length."""
        if self._m:
            e, ep = self._wrap_mapping(lambda var: f"_sln({var})")
            return self._create_new(e, f"len({self._repr})", ia=False, pre=self._pre + ep)
        return self._create_new(f"_sln({self._expr})", f"len({self._repr})", ia=False)

    def any(self) -> Self:
        """Return ``True`` if any element in the mapped sequence is truthy."""
        e = f"any(_it({self._expr}))" if self._depth <= 1 else f"_any_d({self._expr}, {self._depth})"
        return self._create_new(e, f"{self._repr}.any()", m=False, d=0, ia=False)

    def all(self) -> Self:
        """Return ``True`` if all elements in the mapped sequence are truthy."""
        e = f"all(_it({self._expr}))" if self._depth <= 1 else f"_all_d({self._expr}, {self._depth})"
        return self._create_new(e, f"{self._repr}.all()", m=False, d=0, ia=False)

    def regexp(self, p: str | RePattern[str], flags: int = 0) -> Self:
        """Match the resolved value against regex pattern ``p`` via ``re.search``."""
        compiled = p if isinstance(p, RePattern) else re_compile(p, flags)
        vn = _next_var()
        cu = {vn: compiled}
        if self._m:
            e, ep = self._wrap_mapping(lambda var: f"_re({vn}, {var})")
            return self._create_new(e, f"{self._repr}.regexp({p!r})", cu=cu, ia=False, pre=self._pre + ep)
        return self._create_new(f"_re({vn}, {self._expr})", f"{self._repr}.regexp({p!r})", cu=cu, ia=False)

    def func(self, cb: Callable[..., Any], *args: Any, **kwargs: Any) -> Self:
        """Apply callable ``cb(value, *args, **kwargs)`` safely without raising."""
        vn = _next_var()
        ae, cu, hc, extra_ad, merged_pre = self._collect_call_args(args, kwargs)
        cu[vn] = cb
        extra_args = (", " + ", ".join(ae)) if ae else ""
        helper = "_sl" if kwargs else "_slp"
        if self._m:
            e, ep = self._wrap_mapping(lambda var: f"{helper}({vn}, {var}{extra_args})")
            merged_pre = tuple(dict.fromkeys(merged_pre + ep))
        else:
            e = f"{helper}({vn}, {self._expr}{extra_args})"
        cb_name = getattr(cb, "__name__", repr(cb))
        return self._create_new(
            e,
            f"{self._repr}.func({cb_name})",
            cu=cu,
            hc=hc,
            ad=self._ast_depth + extra_ad,
            ia=False,
            pre=merged_pre,
        )

    def cast(self, t: type[Any]) -> Self:
        """Cast the resolved value using ``t(value)``, returning ``None`` on error."""
        vn = _next_var()
        t_name = getattr(t, "__name__", repr(t))
        if self._m:
            e, ep = self._wrap_mapping(lambda var: f"_slp({vn}, {var})")
            return self._create_new(e, f"{t_name}({self._repr})", cu={vn: t}, ia=False, pre=self._pre + ep)
        return self._create_new(f"_slp({vn}, {self._expr})", f"{t_name}({self._repr})", cu={vn: t}, ia=False)

    def as_(self, n: str) -> Self:
        """Capture the intermediate value under key ``n`` for ``extract`` / ``resolve_with_capture``."""
        if not isinstance(n, str):
            raise TypeError(f"Capture name must be a string, got {type(n).__name__}")
        name = str(n)
        vn = _next_var()
        return self._create_new(
            f"_ca(_cap, {vn}, {self._expr})",
            f"{self._repr}.as_({name!r})",
            cu={vn: name},
            hc=True,
            ia=False,
        )

    def _compile_lambda(self) -> Callable[..., Any]:
        if self._ast_depth > _MAX_AST_DEPTH:
            raise ValueError("AST too deep")
        tokens = set(re_findall(r"[a-zA-Z_][a-zA-Z0-9_]*", self._expr))
        for _, pexpr in self._pre:
            tokens.update(re_findall(r"[a-zA-Z_][a-zA-Z0-9_]*", pexpr))
        used_keys = [k for k in self._context if k in tokens]
        args_str = ", ".join(f"{k}={k}" for k in used_keys)
        if args_str:
            args_str = ", " + args_str
        lines = [f"def _fn(obj, _cap=None{args_str}):"]
        for pvar, pexpr in self._pre:
            lines.append(f"    {pvar} = {pexpr}")
        if "_it(" in self._expr and not self._hc and "_sl" not in self._expr:
            fast_expr = _unwrap_it(self._expr)
            lines.append("    try:")
            lines.append(f"        return {fast_expr}")
            lines.append("    except TypeError:")
            lines.append(f"        return {self._expr}")
        else:
            lines.append(f"    return {self._expr}")
        code = "\n".join(lines)
        local_ns: dict[str, Any] = {}
        exec(compile(code, "<f>", "exec"), self._context, local_ns)
        return typing_cast(Callable[..., Any], local_ns["_fn"])

    def _resolve_uncompiled(self, obj: Any) -> Any:
        fn = self._compiled_func
        if fn is None:
            fn = self._compile_lambda()
            self._compiled_func = fn
            self.resolve = fn
        return fn(obj)

    def extract(self, obj: Any) -> dict[str, Any]:
        """Evaluate the filter on ``obj`` and return a dict of values captured with ``as_()``."""
        cap: dict[str, Any] = {}
        if self._compiled_func is None:
            fn = self._compile_lambda()
            self._compiled_func = fn
            self.resolve = fn
        self._compiled_func(obj, cap)
        return cap

    def resolve_with_capture(self, obj: Any) -> tuple[Any, dict[str, Any]]:
        """Evaluate the filter on ``obj`` once and return ``(result, captured_dict)``."""
        cap: dict[str, Any] = {}
        if self._compiled_func is None:
            fn = self._compile_lambda()
            self._compiled_func = fn
            self.resolve = fn
        res = self._compiled_func(obj, cap)
        return res, cap

    def __repr__(self) -> str:
        return f"<JitFilter: {self._repr}>"

    def __bool__(self) -> bool:
        raise TypeError("Use & or | instead of and/or")

    def __hash__(self) -> int:
        return object.__hash__(self)

    def __copy__(self) -> Self:
        return type(self)(
            expr=self._expr,
            context=self._context.copy(),
            repr_str=self._repr,
            is_mapped=self._m,
            has_capture=self._hc,
            depth=self._depth,
            ast_depth=self._ast_depth,
            is_attr=self._is_attr,
            pre=self._pre,
        )

    def __deepcopy__(self, memo: dict[int, Any]) -> Self:
        user_context = {k: v for k, v in self._context.items() if k not in _DEFAULT_KEYS}
        nc = copy_deepcopy(user_context, memo)
        nc.update(_DEFAULT_CONTEXT)
        copied = type(self)(
            expr=self._expr,
            context=nc,
            repr_str=self._repr,
            is_mapped=self._m,
            has_capture=self._hc,
            depth=self._depth,
            ast_depth=self._ast_depth,
            is_attr=self._is_attr,
            pre=self._pre,
        )
        memo[id(self)] = copied
        return copied

    def __getstate__(self) -> dict[str, Any]:
        state = {k: getattr(self, k) for k in JitF.__slots__ if k not in ("_compiled_func", "_context", "resolve")}
        state["_context"] = {k: v for k, v in self._context.items() if k not in _DEFAULT_KEYS}
        return state

    def __setstate__(self, state: dict[str, Any]) -> None:
        for k, v in state.items():
            setattr(self, k, v)
        self._compiled_func = None
        self.resolve = self._resolve_uncompiled
        self._context.update(_DEFAULT_CONTEXT)


class TypedF(Generic[T], JitF):
    """Typed variant of ``JitF`` preserving static attribute hints for type checkers."""

    __slots__ = ()


def create_typed_f(_cls: type[T]) -> T:
    """Create a typed filter builder ``F`` bound to model type ``_cls``."""
    return TypedF()  # type: ignore[return-value]


def extract_all(f_dict: Mapping[str, Any], obj: Any) -> dict[str, Any]:
    """Resolve every ``JitF`` value in ``f_dict`` against ``obj`` and keep constants as-is."""
    return {k: (v.resolve(obj) if isinstance(v, JitF) else v) for k, v in f_dict.items()}


F = JitF()
