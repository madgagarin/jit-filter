<div align="center">

# JIT-Filter

**Python 3.11+ 向けの依存関係ゼロ・遅延 JIT コンパイル型オブジェクト／辞書クエリ・フィルタ・抽出エンジン。**

[![CI](https://github.com/madgagarin/jit-filter/actions/workflows/tests.yml/badge.svg)](https://github.com/madgagarin/jit-filter/actions/workflows/tests.yml)
[![PyPI version](https://img.shields.io/pypi/v/jit-filter.svg)](https://pypi.org/project/jit-filter/)
[![Python versions](https://img.shields.io/pypi/pyversions/jit-filter.svg)](https://pypi.org/project/jit-filter/)
[![Dependencies: Zero](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](https://github.com/madgagarin/jit-filter/blob/main/pyproject.toml)
[![Typing: Typed](https://img.shields.io/badge/typing-typed-blue.svg)](https://github.com/madgagarin/jit-filter/blob/main/jit_filter/py.typed)
[![License: MPL-2.0](https://img.shields.io/github/license/madgagarin/jit-filter.svg)](https://github.com/madgagarin/jit-filter/blob/main/LICENSE)

<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/README.md">English</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/README.md">Русский</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/README.md">Español</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/README.md">简体中文</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/README.md">हिन्दी</a> •
  <strong>日本語</strong>
</p>

<p align="center">
  <strong>README</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/GUIDE.md">API ガイド</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/COMPARISON.md">アーキテクチャ比較</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md">Changelog</a>
</p>

</div>

> **注記:** **aiogram 3.x** で Telegram ボットを開発していますか？`magic-filter` 互換性と 1 パス `.as_()` ハンドラ DI 注入を提供するコンパニオンアダプタ [`wonder-filter`](https://github.com/madgagarin/wonder-filter) をご覧ください。

---

## なぜ JIT-Filter なのか？

Python でネストされたデータ構造をフィルタリング・抽出する場合、通常は記述のしやすさと実行速度のトレードオフに直面します。

* **手書きの `lambda`** は高速ですが、`None` や `dict`/`object` 混在データに脆く、**`pickle` でシリアライズできず**、`&` / `|` / `~` での合成もできず、ログにも `<lambda>` としか表示されません。
* **宣言的クエリライブラリ**（`jmespath`、`glom`、AST ベースのルールエンジン）は表現力が高く `None` セーフですが、毎回 Python で AST を走査するため **10x–100x** の CPU オーバーヘッドが発生したり、JSON 文字列 DSL に限定されたりします。

**JIT-Filter は馴染み深い `F` 式構文**（Django `F()/Q()` や Polars に着想）**をメモリ上の Python オブジェクトと辞書にもたらし、初回呼び出し時にネイティブ Python バイトコードへコンパイルします。**

---

## 仕組み

宣言的な式を書くと:

```python
rule = (F.user.age >= 18) & (F.user.role == "admin")
```

初回の `.resolve(obj)` 呼び出し時に、JIT-Filter は `LOAD_FAST` ローカル変数と統一 `dict`/`object` アクセスを備えた隔離された Python バイトコード関数へ 1 回だけコンパイルします:

```python
def _fn(obj, _cap=None, getattr=getattr, isinstance=isinstance, dict=dict, _ge=_ge, v0=18, v1="admin"):
    return (
        _ge(((_t.get("age") if isinstance((_t := (obj.get("user") if isinstance(obj, dict) else getattr(obj, "user", None))), dict) else getattr(_t, "age", None))), v0)
        and (((_t.get("role") if isinstance((_t := (obj.get("user") if isinstance(obj, dict) else getattr(obj, "user", None))), dict) else getattr(_t, "role", None))) == v1)
    )
```

2 回目以降は AST 走査なし・依存関係ゼロ・`pickle` 完全対応のままネイティブ Python バイトコード速度で直接実行されます。

---

## 主な機能

- **オブジェクトと辞書の統一アクセス**: `F.user.profile.id` により、オブジェクト／dataclass／Pydantic モデルの属性と `dict` / `defaultdict` / `OrderedDict` のキーを透過的に解決します（`defaultdict` を変更しません）。
- **ネイティブ呼び出し対応**: `filter(F.age >= 18, users)` や `map(F["id"], rows)` にそのまま渡せ、高頻度ループでは `f.resolve` を使って最高スループットを引き出せます。辞書やリスト内の呼び出し可能オブジェクトには `.call_(*args, **kwargs)` を使います。
- **多段階マッピング `[...]`**: 任意深度のネストされたシーケンスマッピング（`(F.matrix[...][...].val > 0).all()`）をネイティブリスト内包表記にコンパイルします。
- **1 パスデータキャプチャ**: `.as_("name")`、`.extract(obj)`、`.resolve_with_capture(obj) -> (result, captured)`、または `extract_all(mapping, obj)` による一括抽出をサポート。
- **Python 演算子フル対応と静的型付け**: 算術演算（`//` 含む）、ビット演算（`<<`、`>>`、`^`）、短絡評価 `&` / `|` / `~`、`in_` / `not_in` / `contains`、`is_` / `is_not`、`regexp(pattern, flags=0)`、`cast()`、`func()`、さらに `create_typed_f(Model)` による IDE 補完。
- **プロダクション品質**: 依存関係ゼロ、スレッドセーフ、`pickle` / `deepcopy` 対応、NumPy 等の配列ライク反復可能オブジェクト対応、`None`/型エラー時の例外フリー、コードインジェクションおよび AST ボム（`> 400`）対策済み。

---

## クイックスタート

```bash
pip install jit-filter
```

```python
from jit_filter import F

# 1. 辞書とオブジェクトの両方で使える再利用可能なクエリを合成
is_priority_order = (F.customer.age >= 18) & (F.customer.tier == "gold") & (F.items[...].price > 100).any()

orders = [
    {"customer": {"age": 28, "tier": "gold"}, "items": [{"price": 45}, {"price": 150}]},
    {"customer": {"age": 16, "tier": "gold"}, "items": [{"price": 200}]},
]

matched_orders = list(filter(is_priority_order, orders))
assert len(matched_orders) == 1

# 2. 1 パスでの検証と値キャプチャ
rule = (F.customer.tier.as_("tier") == "gold") & (F.items[...].price.as_("prices")).any()
ok, captured = rule.resolve_with_capture(orders[0])
assert ok is True
assert captured == {"tier": "gold", "prices": [45, 150]}

# 3. sorted() や map() での直接抽出
top_orders = sorted(orders, key=F.items[0].price.resolve, reverse=True)
assert top_orders[0]["items"][0]["price"] == 200
```

---

## 実測パフォーマンス

Python 3.14 でのベンチマーク結果:

| シナリオ | JIT-Filter スループット | 比較 |
| :--- | :---: | :--- |
| **ネスト辞書／オブジェクトクエリ** (`(F.user.age >= 18) & (F.user.role == 'admin')`) | **~3.3M–3.8M ops/sec** | 手書き安全関数の **~83%** の速度；`jmespath` より **~29x–33x 高速**；`glom` より **~90x–101x**；`magic-filter` より **~16x–19x 高速** |
| **ネストオブジェクト + メソッド** (`customer.tier == 'gold' & total >= 100 & code.startswith('ORD-')`) | **~1.4M–1.5M ops/sec** | `glom` より **~108x–113x 高速**；`magic-filter` より **~8x–9x 高速** |
| **シーケンスマッピング** (`(F.items[...].price > 100).any()` / `items[*].sku`) | **~1.6M–2.8M ops/sec** | 手書き安全ループの **~74%** の速度；`jmespath` より **~11x 高速**；`glom` より **~91x–102x 高速** |
| **1 パスフィルタ + キャプチャ** (`resolve_with_capture`) | **~1.9M ops/sec** | 1 回の呼び出しで条件判定と辞書抽出を実行 |

> **ヒント:** ローカルでベンチマークを実行:
> ```bash
> # 依存関係ゼロ（手書き Python および operator モジュールとの比較）:
> python benchmarks/vs_native_python.py
>
> # エコシステム比較（jmespath, glom, magic-filter をインストール）:
> pip install -e ".[bench]"
> python benchmarks/vs_ecosystem.py
> ```

---

## ドキュメントとコミュニティ

* **[API ガイド](https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/GUIDE.md)**: 演算子、`[...]`、`.as_()`、`.call_()`、`extract_all()`、`create_typed_f()` の完全リファレンス。
* **[アーキテクチャ比較](https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/COMPARISON.md)**: `lambda`、`operator`、`jmespath`、`glom` と `jit-filter` の比較。
* **[Changelog](https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md)** • **[Contributing](https://github.com/madgagarin/jit-filter/blob/main/CONTRIBUTING.md)** • **[Security Policy](https://github.com/madgagarin/jit-filter/blob/main/SECURITY.md)**
* **[wonder-filter](https://github.com/madgagarin/wonder-filter)**: `aiogram 3.x` 向けコンパニオンアダプタ。

---

## ライセンス

本プロジェクトは **Mozilla Public License 2.0 (MPL 2.0)** のもとで公開されています。詳細は [LICENSE](https://github.com/madgagarin/jit-filter/blob/main/LICENSE) をご覧ください。

Copyright (c) 2025-2026 Dmitry Gagarin aka madgagarin.
