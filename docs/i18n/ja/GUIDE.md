<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/GUIDE.md">English</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/GUIDE.md">Русский</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/GUIDE.md">Español</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/GUIDE.md">简体中文</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/GUIDE.md">हिन्दी</a> •
  <strong>日本語</strong>
</p>

<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/README.md">README</a> •
  <strong>API ガイド</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/COMPARISON.md">アーキテクチャ比較</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md">Changelog</a>
</p>

---

# JIT-Filter API ガイド

**JIT-Filter** (`jit_filter`) の完全 API リファレンスです。

---

## 1. 基本操作、統一アクセス、論理演算

属性構文 (`F.a.b`) は、オブジェクト／dataclass／モデルの属性と `dict` / `defaultdict` / `OrderedDict` のキーの両方を透過的に解決します:

```python
from jit_filter import F

# オブジェクト属性および辞書キーの統一アクセス
f = F.user.name == "Alice"

# 明示的なキー、リストインデックス、スライスアクセス
f = F["user"]["items"][0] == 42
f = F.nums[1:4] == [2, 3, 4]

# メソッド呼び出し（位置引数、キーワード引数、F オペランド対応）
f = F.text.lower().startswith("hello")

# 算術演算 (+, -, *, /, //, %, **、逆順演算含む) と単項演算 (-, +, abs)
f = (100 / F.val) >= 5
f = (F.val + 5) // 2 == 7
f = abs(F.delta) <= 10  # abs(None) は安全に 0 を返します

# ビットシフトと XOR (<<, >>, ^)
f = (F.flags ^ 0b10) > 0
f = (F.mask << 2) == 8

# 短絡論理合成 (&, |, ~)
f = ((F.user.age >= 18) & (F.user.role == "admin")) | ~(F.user.is_guest == True)
```

> **重要:** フィルタの結合には必ず `&`、`|`、`~`（または `.not_()`）を使用してください。Python 標準の `and`、`or`、`not` は即座に `bool` 変換を行うため、意図的に `TypeError: Use & or | instead of and/or` を送出します。

---

## 2. ネイティブ呼び出し (`filter`, `map`, `sorted`) と `.call_()`

フィルタは関数として直接呼び出せるほか、高頻度ループでは `.resolve` を渡して `__call__` ラッパを省略できます:

```python
adults = list(filter(F.age >= 18, users))
ids = list(map(F["id"], records))
top_users = sorted(users, key=F.score.resolve, reverse=True)

# ヒント: ホットループで最大スループットを得るには .resolve を直接渡します:
fast_adults = list(filter((F.age >= 18).resolve, users))
```

> **注記:** `F.score(arg)` のように裸の属性パスを呼び出すと、メソッド呼び出し式（`obj.score(arg)`）が構築されます。コールバックとして裸の属性パスを渡す場合は `F.score.resolve` を指定してください。演算子を含む式（`F.age >= 18`）や添字アクセス（`F["id"]`）はそのまま呼び出せます。

辞書キー、ファクトリメソッドの戻り値、またはマップされたリスト内の関数を呼び出すには `.call_(*args, **kwargs)` を使います:

```python
f = F["fn"].call_(10)
f = F.get_factory().call_(5)
f = F.handlers[...].call_(event)
```

---

## 3. 多段階マッピング `[...]` とアグリゲータ

`Ellipsis` (`[...]`) は任意深度 `N` のネストされたリスト内包表記にコンパイルされ、深度対応の `.any()` と `.all()` を備えます:

```python
# 1 次元シーケンスの射影とフィルタリング
f = F.order.items[...].sku
f = (F.order.items[...].price > 100).any()

# 任意深度のネストマッピング (2D, 3D, ...)
f = (F.matrix[...][...].val > 0).all()
f = (F.cube[...][...][...].val > 0).any()

# マップされたシーケンスの要素ごとの論理演算と反転
f = (F.items[...] > 2) & (F.items[...] < 8)
f = ~(F.items[...] == 0)
```

---

## 4. 述語とヘルパーメソッド

- **`.in_(container)` / `.not_in(container)`**: 安全な包含判定（`item in container`）。O(1) 判定には `set` / `frozenset` を推奨します。
- **`.contains(item)`**: 安全な逆包含判定（`item in value`）。否定には `~F.tags.contains("banned")` を使います。
- **`.is_(other)` / `.is_not(other)`**: 同一性判定（`is` / `is not`）；定数または別の `JitF`（`F.a.is_(F.b)`）を指定できます。
- **`.len()`**: 安全な `len(value)`；`None` や長さを持たないオブジェクトには `0` を返します。
- **`.regexp(pattern, flags=0)`**: `re.search` により `str(value)` の任意位置を検索（文字列または `re.Pattern`）；`bool`（`None` 入力時は `None`）を返します。
- **`.cast(type)`**: 安全な型変換 `type(value)`（失敗時は例外を送出せず `None` を返します）。
- **`.func(cb, *args, **kwargs)`**: 例外フリーのカスタム変換。**`cb(value, *args, **kwargs)`** の順で呼び出します（解決された値が第 1 引数、追加引数に `JitF` も指定可能）。
- **`.attr_(name)`**: 予約済みメソッド名（`"resolve"`、`"extract"`、`"call_"`、`"any"`）や Python キーワード（`"for"` など）と衝突する属性／キーへの検証済み `str` アクセス。
- **`.not_()`**: `~` 演算子のメソッドエイリアス。

---

## 5. データキャプチャと一括抽出

```python
from jit_filter import F, extract_all

expr = (F.user.id.as_("uid") == 42) & (F.user.name.as_("uname") == "Alice")

# 1. 高速な真偽値解決（辞書割り当てゼロ）
assert expr.resolve(obj) is True

# 2. キャプチャされた値を辞書として抽出
assert expr.extract(obj) == {"uid": 42, "uname": "Alice"}

# 3. 1 パスでの解決 + キャプチャ（短絡評価された分岐はキャプチャされません）
matched, captured = expr.resolve_with_capture(obj)
assert matched is True
assert captured == {"uid": 42, "uname": "Alice"}

# 4. JitF 式と定数の辞書を一括評価
summary = extract_all({"id": F.user.id, "name": F.user.name, "schema": 1}, obj)
```

---

## 6. 静的型付けとエクスポート (`JitF`, `TypedF`, `create_typed_f`, `__version__`)

```python
from typing import cast

from jit_filter import JitF, __version__, create_typed_f

class User:
    id: int
    role: str

# 型付きビルダー: IDE がモデルフィールド (UF.role, UF.id) を補完します
UF = create_typed_f(User)
is_admin = cast(JitF, UF.role == "admin")
assert is_admin.resolve({"role": "admin"}) is True
```

> **注記:** 静的には `create_typed_f(User)` は `User` 型として扱われるため（これにより IDE 補完が有効になります）、型チェッカは `UF.role == "admin"` を `bool` と認識します。実行時は `JitF` フィルタであるため、`mypy --strict` 環境で `.resolve()` を呼ぶ場合は `typing.cast(JitF, ...)` でラップしてください。

---

## 7. シリアライズ、スレッド安全性、フォールトトレランス

- **`pickle` と `copy` / `deepcopy`**: Redis、タスクキュー、`multiprocessing` 向けに問題なくシリアライズできます。
- **スレッドセーフ＆隔離**: 並列な初回コンパイルも競合なく安全であり、組み込み関数と演算子はロード時に束縛されます。
- **`defaultdict` 非破壊＆配列対応**: `F.missing` や `F["missing"]` は `.get()` を使用し、`[...]` は NumPy/Pandas 風配列で `__bool__` エラーを起こさずに反復します。
- **AST 深度ガード**: **400** ノードを超える AST はコンパイル時に `ValueError: AST too deep` を送出します。
