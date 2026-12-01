<div align="center">

# JIT-Filter

**Python 3.11+ के लिए ज़ीरो-डिपेंडेंसी, लेज़ी JIT-कंपाइल्ड ऑब्जेक्ट और डिक्शनरी क्वेरी, फ़िल्टरिंग और एक्सट्रैक्शन इंजन।**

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
  <strong>हिन्दी</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/README.md">日本語</a>
</p>

<p align="center">
  <strong>README</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/GUIDE.md">API गाइड</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/COMPARISON.md">तुलना</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md">Changelog</a>
</p>

</div>

> **नोट:** क्या आप **aiogram 3.x** के साथ Telegram बॉट बना रहे हैं? [`wonder-filter`](https://github.com/madgagarin/wonder-filter) देखें — `magic-filter` संगतता और सिंगल-पास `.as_()` हैंडलर DI इंजेक्शन वाला साथी एडैप्टर।

---

## JIT-Filter क्यों चुनें?

Python में नेस्टेड डेटा को फ़िल्टर और एक्सट्रैक्ट करते समय आमतौर पर सुविधा और गति के बीच समझौता करना पड़ता है:

* **मैनुअल `lambda` फ़ंक्शन** तेज़ होते हैं, लेकिन `None` या मिश्रित `dict`/`object` डेटा पर नाज़ुक होते हैं, **`pickle` नहीं हो सकते**, `&` / `|` / `~` से जुड़ नहीं सकते और लॉग में केवल `<lambda>` दिखते हैं।
* **डिक्लेरेटिव क्वेरी लाइब्रेरी** (`jmespath`, `glom`, AST-आधारित फ़िल्टर) सुरक्षित होती हैं, लेकिन हर रिकॉर्ड पर Python में AST ट्री घुमाती हैं — जिससे **10x–100x** CPU ओवरहेड बढ़ता है या केवल JSON स्ट्रिंग तक सीमित रहना पड़ता है।

**JIT-Filter परिचित `F`-एक्सप्रेशन सिंटैक्स** (Django `F()/Q()` और Polars से प्रेरित) **को Python ऑब्जेक्ट्स और डिक्शनरी पर लाता है, और पहली कॉल पर ही उसे नेटिव Python बाइटकोड में कंपाइल करता है।**

---

## यह कैसे काम करता है

जब आप एक डिक्लेरेटिव एक्सप्रेशन लिखते हैं:

```python
rule = (F.user.age >= 18) & (F.user.role == "admin")
```

पहली `.resolve(obj)` कॉल पर, JIT-Filter इसे एक बार में आइसोलेटेड Python बाइटकोड फ़ंक्शन में कंपाइल कर देता है जिसमें `LOAD_FAST` लोकल्स और यूनिफ़ाइड `dict`/`object` एक्सेस होता है:

```python
def _fn(obj, _cap=None, getattr=getattr, isinstance=isinstance, dict=dict, _ge=_ge, v0=18, v1="admin"):
    return (
        _ge(((_t.get("age") if isinstance((_t := (obj.get("user") if isinstance(obj, dict) else getattr(obj, "user", None))), dict) else getattr(_t, "age", None))), v0)
        and (((_t.get("role") if isinstance((_t := (obj.get("user") if isinstance(obj, dict) else getattr(obj, "user", None))), dict) else getattr(_t, "role", None))) == v1)
    )
```

इसके बाद की सभी कॉलें सीधे नेटिव Python बाइटकोड गति से चलती हैं — बिना AST ट्रैवर्सल, बिना बाहरी निर्भरता और पूर्ण `pickle` सपोर्ट के साथ।

---

## मुख्य विशेषताएँ

- **यूनिफ़ाइड ऑब्जेक्ट और डिक्शनरी एक्सेस**: `F.user.profile.id` ऑब्जेक्ट्स/dataclass/Pydantic मॉडल और `dict` / `defaultdict` / `OrderedDict` कीज़ दोनों को पढ़ता है (`defaultdict` को बदले बिना)।
- **नेटिव कॉलेबल्स**: फ़िल्टर को सीधे `filter(F.age >= 18, users)` या `map(F["id"], rows)` में पास करें, या तेज़ लूप में `f.resolve` उपयोग करें। डिक्शनरी/लिस्ट में रखे फ़ंक्शन चलाने के लिए `.call_(*args, **kwargs)` का उपयोग करें।
- **मल्टी-लेवल मैपिंग `[...]`**: किसी भी गहराई की नेस्टेड लिस्ट मैपिंग (`(F.matrix[...][...].val > 0).all()`), जो नेटिव लिस्ट कॉम्प्रिहेंशन में कंपाइल होती है।
- **सिंगल-पास डेटा कैप्चर**: `.as_("name")`, `.extract(obj)`, `.resolve_with_capture(obj) -> (result, captured)` या `extract_all(mapping, obj)` से बैच एक्सट्रैक्शन।
- **पूर्ण Python ऑपरेटर और स्टैटिक टाइपिंग**: अंकगणित (`//` सहित), बिटवाइज़ (`<<`, `>>`, `^`), शॉर्ट-सर्किट `&` / `|` / `~`, `in_` / `not_in` / `contains`, `is_` / `is_not`, `regexp()`, `cast()`, `func()`, और `create_typed_f(Model)` के साथ IDE ऑटोकम्प्लीट।
- **प्रोडक्शन-रेडी**: ज़ीरो डिपेंडेंसी, थ्रेड-सेफ़, `pickle` / `deepcopy` सपोर्ट, NumPy-जैसे एरे संगत, `None`/टाइप त्रुटियों पर एक्सेप्शन-फ़्री, और कोड इंजेक्शन व AST बॉम्ब (`> 400`) से सुरक्षित।

---

## त्वरित शुरुआत

```bash
pip install jit-filter
```

```python
from jit_filter import F

# 1. डिक्शनरी और ऑब्जेक्ट्स के लिए पुनः प्रयोज्य क्वेरी बनाएँ
is_priority_order = (F.customer.age >= 18) & (F.customer.tier == "gold") & (F.items[...].price > 100).any()

orders = [
    {"customer": {"age": 28, "tier": "gold"}, "items": [{"price": 45}, {"price": 150}]},
    {"customer": {"age": 16, "tier": "gold"}, "items": [{"price": 200}]},
]

matched_orders = list(filter(is_priority_order, orders))
assert len(matched_orders) == 1

# 2. सिंगल-पास वैलिडेशन + वैल्यू एक्सट्रैक्शन
rule = (F.customer.tier.as_("tier") == "gold") & (F.items[...].price.as_("prices")).any()
ok, captured = rule.resolve_with_capture(orders[0])
assert ok is True
assert captured == {"tier": "gold", "prices": [45, 150]}

# 3. sorted() और map() में सीधे की/एट्रिब्यूट एक्सट्रैक्शन
top_orders = sorted(orders, key=F.items[0].price.resolve, reverse=True)
assert top_orders[0]["items"][0]["price"] == 200
```

---

## मापा गया प्रदर्शन

Python 3.14 पर बेंचमार्क परिणाम:

| परिदृश्य | JIT-Filter थ्रूपुट | तुलना |
| :--- | :---: | :--- |
| **नेस्टेड `dict`/ऑब्जेक्ट क्वेरी** (`(F.user.age >= 18) & (F.user.role == 'admin')`) | **~3.3M–3.8M ops/sec** | हाथ से लिखे सुरक्षित Python फ़ंक्शन का **~83%**; `jmespath` से **~29x–33x तेज़**; `glom` से **~90x–101x**; `magic-filter` से **~16x–19x तेज़** |
| **नेस्टेड ऑब्जेक्ट + मेथड** (`customer.tier == 'gold' & total >= 100 & code.startswith('ORD-')`) | **~1.4M–1.5M ops/sec** | `glom` से **~108x–113x तेज़**; `magic-filter` से **~8x–9x तेज़** |
| **सीक्वेंस मैपिंग** (`(F.items[...].price > 100).any()` / `items[*].sku`) | **~1.6M–2.8M ops/sec** | मैनुअल सुरक्षित लूप का **~74%**; `jmespath` से **~11x तेज़**; `glom` से **~91x–102x तेज़** |
| **सिंगल-पास फ़िल्टर + कैप्चर** (`resolve_with_capture`) | **~1.9M ops/sec** | एक ही पास में वैलिडेशन और डिक्शनरी एक्सट्रैक्शन |

> **सुझाव:** स्थानीय स्तर पर बेंचमार्क चलाएँ:
> ```bash
> # ज़ीरो-डिपेंडेंसी बेंचमार्क (मैनुअल Python और operator मॉड्यूल के विरुद्ध):
> python benchmarks/vs_native_python.py
>
> # इकोसिस्टम बेंचमार्क (jmespath, glom, magic-filter इंस्टॉल करता है):
> pip install -e ".[bench]"
> python benchmarks/vs_ecosystem.py
> ```

---

## दस्तावेज़ और समुदाय

* **[API गाइड](https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/GUIDE.md)**: ऑपरेटर्स, `[...]`, `.as_()`, `.call_()`, `extract_all()`, और `create_typed_f()` का पूरा संदर्भ।
* **[आर्किटेक्चर तुलना](https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/COMPARISON.md)**: `lambda`, `operator`, `jmespath`, और `glom` से `jit-filter` की तुलना।
* **[Changelog](https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md)** • **[Contributing](https://github.com/madgagarin/jit-filter/blob/main/CONTRIBUTING.md)** • **[Security Policy](https://github.com/madgagarin/jit-filter/blob/main/SECURITY.md)**
* **[wonder-filter](https://github.com/madgagarin/wonder-filter)**: `aiogram 3.x` के लिए साथी एडैप्टर पैकेज।

---

## लाइसेंस

यह प्रोजेक्ट **Mozilla Public License 2.0 (MPL 2.0)** के अंतर्गत लाइसेंस प्राप्त है। विवरण के लिए [LICENSE](https://github.com/madgagarin/jit-filter/blob/main/LICENSE) देखें।

Copyright (c) 2025-2026 Dmitry Gagarin aka madgagarin.
