<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/COMPARISON.md">English</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/COMPARISON.md">Русский</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/COMPARISON.md">Español</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/COMPARISON.md">简体中文</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/COMPARISON.md">हिन्दी</a> •
  <strong>日本語</strong>
</p>

<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/README.md">README</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/GUIDE.md">API ガイド</a> •
  <strong>アーキテクチャ比較</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md">Changelog</a>
</p>

---

# アーキテクチャ比較: JIT-Filter と Python の代替手段

Python でネストされたオブジェクトや辞書をフィルタ・クエリ・抽出する際、開発者は通常 4 つのアプローチから選択します。**JIT-Filter** は宣言的なフィルタ構文とコンパイル済み Python バイトコードの速度を両立します。

> **注記:** **aiogram 3.x** における `magic-filter` との詳細な機能比較については、[`wonder-filter` 比較ドキュメント](https://github.com/madgagarin/wonder-filter/blob/main/docs/COMPARISON.md)をご覧ください。

---

## 1. アプローチ比較

| 機能 | 手書き `lambda` / `if-else` | `operator` (`attrgetter` / `itemgetter`) | 文字列クエリ DSL (`jmespath`, `jsonpath-ng`) | AST インタプリタ (`glom`, `rule-engine`, `magic-filter`) | **JIT-Filter** |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **実行モデル** | ネイティブ Python バイトコード | C 組み込み関数 | ツリーインタプリタ | ツリーインタプリタ | **遅延 JIT -> ネイティブ Python バイトコード** |
| **`object` + `dict` の統一 `.` アクセス** | 非対応 (手動) | 非対応 (別 API) | 非対応 (`dict`/JSON のみ) | 一部 (`glom` 対応, `magic-filter` 非対応) | **対応** |
| **`None` セーフ＆例外フリー** | 非対応 (手動 `try/except`) | 非対応 (例外送出) | 対応 | 一部対応 | **対応** |
| **動的合成 (`&`, `\|`, `~`)** | 非対応 | 非対応 | 非対応 (文字列結合) | 対応 | **対応** |
| **`pickle` / Redis / `multiprocessing`** | 非対応 (`lambda` 不可) | 対応 | 対応 | 一部 | **対応** |
| **ログでの可読な `repr`** | 非対応 (`<lambda>`) | 一部 | 対応 | 対応 | **対応 (`<JitFilter: ...>`)** |
| **IDE 補完 / Python メソッド** | 対応 | 非対応 | 非対応 | 一部 | **対応 (`TypedF`, `.startswith()`, `.func()`)** |
| **1 パスフィルタ + キャプチャ** | 非対応 | 非対応 | 非対応 | 非対応 | **対応 (`.resolve_with_capture()`)** |
| **外部依存関係** | **0** | **0** | 外部パッケージ | 外部パッケージ | **0** |

---

## 2. 同一タスクでのコード比較

課題：`user.age >= 18` かつ `user.role == "admin"` であるレコード（`None` や欠損フィールドを含む可能性のある **`dict`、dataclass、または Pydantic モデル**）を判定する。

### 手書きの安全な Python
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
*高速ですが冗長で動的に合成しにくく、`lambda` で書くと `pickle` 不可となります。*

### 文字列クエリ DSL (`jmespath`)
```python
import jmespath

expr = jmespath.compile("user.age >= `18` && user.role == 'admin'")
matched = expr.search(record)  # Python オブジェクト/dataclass には非対応；jit-filter より約 29x 低速
```

### Spec ビルダー (`glom`)
```python
from glom import glom

spec = {"age": "user.age", "role": "user.role"}
res = glom(record, spec)  # 呼び出し毎に spec を解釈；jit-filter より約 90x 低速
```

### JIT-Filter
```python
from jit_filter import F

is_adult_admin = (F.user.age >= 18) & (F.user.role == "admin")
matched = is_adult_admin.resolve(record)  # 辞書とオブジェクト両対応、pickle 可、手書き速度の約 83%
```

---

## 3. 実測パフォーマンス (Python 3.14)

### A. 手書き Python との比較 (`benchmarks/vs_native_python.py`)
* **ネスト安全クエリ** (`(F.user.age >= 18) & (F.user.role == 'admin')`): **~3.6M ops/sec**（同等の手書き安全関数の **約 83%**）。
* **ネストシーケンスマッピング** (`(F.items[...].price > 100).any()`): **~1.6M ops/sec**（手書き安全ループの **約 74%**）。
* **1 パスフィルタ + キャプチャ** (`resolve_with_capture`): **~1.9M ops/sec**。

### B. Python クエリエコシステムとの比較 (`benchmarks/vs_ecosystem.py`)
* **ネスト辞書クエリ** (`user.age >= 18 and user.role == 'admin'`):
  * プリコンパイル済み `jmespath` より **約 29x–33x 高速**
  * `glom` より **約 90x–101x 高速**
  * `magic-filter` より **約 16x–19x 高速**
* **ネストオブジェクト + メソッドクエリ** (`customer.tier == 'gold' & total >= 100 & code.startswith('ORD-')`):
  * `glom` より **約 108x–113x 高速**
  * `magic-filter` より **約 8x–9x 高速**
* **シーケンスフィールド射影** (`items[*].sku`):
  * プリコンパイル済み `jmespath` より **約 11x 高速**
  * `glom` より **約 91x–102x 高速**

---

## 4. 使い分けの指針

* `None` や条件分岐のない均一なレコードから単一のフラットなフィールドのみを取得する場合は、**`operator.itemgetter` / `attrgetter`** を使ってください。
* クエリ文字列が**外部クライアントから HTTP/JSON 経由で信頼できない文字列として渡され**、かつデータが純粋な JSON/辞書である場合は、**`jmespath`** を使ってください。
* **aiogram 3.x** ボットで `magic-filter` 互換性と 1 パスハンドラ DI が必要な場合は、**[`wonder-filter`](https://github.com/madgagarin/wonder-filter)** を使ってください。
* Python の辞書、dataclass、ドメインオブジェクトに対して、**ネイティブに近い速度、依存関係ゼロ、`pickle` 対応、例外フリーの安全性**を備えた合成可能なフィルタ・ルーター・抽出処理を書く場合は、**`jit-filter`** を使ってください。
