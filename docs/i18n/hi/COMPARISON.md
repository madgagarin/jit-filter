<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/COMPARISON.md">English</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/COMPARISON.md">Русский</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/COMPARISON.md">Español</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/COMPARISON.md">简体中文</a> •
  <strong>हिन्दी</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/COMPARISON.md">日本語</a>
</p>

<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/README.md">README</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/GUIDE.md">API गाइड</a> •
  <strong>तुलना</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md">Changelog</a>
</p>

---

# आर्किटेक्चर तुलना: JIT-Filter बनाम Python विकल्प

नेस्टेड Python ऑब्जेक्ट्स और डिक्शनरी को फ़िल्टर या क्वेरी करते समय डेवलपर्स आमतौर पर चार तरीकों में से चुनते हैं। **JIT-Filter** डिक्लेरेटिव फ़िल्टर सिंटैक्स को कंपाइल्ड Python बाइटकोड गति के साथ जोड़ता है।

> **नोट:** **aiogram 3.x** के लिए `magic-filter` के साथ सीधी तुलना देखनी है? [`wonder-filter` तुलना](https://github.com/madgagarin/wonder-filter/blob/main/docs/COMPARISON.md) देखें।

---

## 1. तरीकों की तुलना

| क्षमता | मैनुअल `lambda` / `if-else` | `operator` (`attrgetter` / `itemgetter`) | स्ट्रिंग क्वेरी DSL (`jmespath`, `jsonpath-ng`) | AST-इंटरप्रेटेड बिल्डर्स (`glom`, `rule-engine`, `magic-filter`) | **JIT-Filter** |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **निष्पादन मॉडल** | नेटिव Python बाइटकोड | C बिल्टइन | ट्री इंटरप्रेटर | ट्री इंटरप्रेटर | **लेज़ी JIT -> नेटिव Python बाइटकोड** |
| **यूनिफ़ाइड `object` + `dict` `.` एक्सेस** | नहीं (मैनुअल) | नहीं (अलग API) | नहीं (केवल `dict`/JSON) | आंशिक (`glom` हाँ, `magic-filter` नहीं) | **हाँ** |
| **`None`-सेफ़ और एक्सेप्शन-फ़्री** | नहीं (मैनुअल `try/except`) | नहीं (त्रुटि देता है) | हाँ | आंशिक | **हाँ** |
| **डायनामिक संयोजन (`&`, `\|`, `~`)** | नहीं | नहीं | नहीं (स्ट्रिंग जोड़ना) | हाँ | **हाँ** |
| **`pickle` / Redis / `multiprocessing`** | नहीं (`lambda` विफल) | हाँ | हाँ | आंशिक | **हाँ** |
| **लॉग में पठनीय `repr`** | नहीं (`<lambda>`) | आंशिक | हाँ | हाँ | **हाँ (`<JitFilter: ...>`)** |
| **IDE ऑटोकम्प्लीट / Python मेथड्स** | हाँ | नहीं | नहीं | आंशिक | **हाँ (`TypedF`, `.startswith()`, `.func()`)** |
| **सिंगल-पास फ़िल्टर + कैप्चर** | नहीं | नहीं | नहीं | नहीं | **हाँ (`.resolve_with_capture()`)** |
| **बाहरी निर्भरताएँ** | **0** | **0** | बाहरी पैकेज | बाहरी पैकेज | **0** |

---

## 2. कोड की सीधी तुलना

कार्य: ऐसे रिकॉर्ड मैच करें (जो **`dict`, dataclass या Pydantic मॉडल** हो सकते हैं) जहाँ `user.age >= 18` और `user.role == "admin"` हो।

### हाथ से लिखा सुरक्षित Python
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
*तेज़ है, लेकिन लंबा है और `lambda` के रूप में `pickle` नहीं हो सकता।*

### स्ट्रिंग क्वेरी DSL (`jmespath`)
```python
import jmespath

expr = jmespath.compile("user.age >= `18` && user.role == 'admin'")
matched = expr.search(record)  # Python ऑब्जेक्ट्स/dataclass पर विफल; jit-filter से ~29x धीमा
```

### स्पेक बिल्डर (`glom`)
```python
from glom import glom

spec = {"age": "user.age", "role": "user.role"}
res = glom(record, spec)  # हर कॉल पर spec इंटरप्रेट करता है; jit-filter से ~90x धीमा
```

### JIT-Filter
```python
from jit_filter import F

is_adult_admin = (F.user.age >= 18) & (F.user.role == "admin")
matched = is_adult_admin.resolve(record)  # dict व ऑब्जेक्ट दोनों पर चलता है, picklable, ~83% मैनुअल गति
```

---

## 3. मापा गया प्रदर्शन (Python 3.14)

### A. मैनुअल Python के विरुद्ध (`benchmarks/vs_native_python.py`)
* **नेस्टेड सुरक्षित क्वेरी** (`(F.user.age >= 18) & (F.user.role == 'admin')`): **~3.6M ops/sec** (हाथ से लिखे सुरक्षित फ़ंक्शन का **~83%**).
* **नेस्टेड सीक्वेंस मैपिंग** (`(F.items[...].price > 100).any()`): **~1.6M ops/sec** (मैनुअल सुरक्षित लूप का **~74%**).
* **सिंगल-पास फ़िल्टर + कैप्चर** (`resolve_with_capture`): **~1.9M ops/sec**.

### B. Python क्वेरी इकोसिस्टम के विरुद्ध (`benchmarks/vs_ecosystem.py`)
* **नेस्टेड `dict` क्वेरी** (`user.age >= 18 and user.role == 'admin'`):
  * प्री-कंपाइल्ड `jmespath` से **~29x–33x तेज़**
  * `glom` से **~90x–101x तेज़**
  * `magic-filter` से **~16x–19x तेज़**
* **नेस्टेड ऑब्जेक्ट + मेथड क्वेरी** (`customer.tier == 'gold' & total >= 100 & code.startswith('ORD-')`):
  * `glom` से **~108x–113x तेज़**
  * `magic-filter` से **~8x–9x तेज़**
* **सीक्वेंस फ़ील्ड प्रोजेक्शन** (`items[*].sku`):
  * प्री-कंपाइल्ड `jmespath` से **~11x तेज़**
  * `glom` से **~91x–102x तेज़**

---

## 4. कब क्या उपयोग करें

* **जब** बिना किसी शर्त या `None` के एक समान रिकॉर्ड से एक फ़ील्ड निकालना हो, तो **`operator.itemgetter` / `attrgetter`** उपयोग करें।
* **जब** क्वेरी **बाहरी क्लाइंट्स से HTTP/JSON के ज़रिए अविश्वसनीय स्ट्रिंग** के रूप में आ रही हो और डेटा केवल JSON/डिक्शनरी हो, तो **`jmespath`** उपयोग करें।
* **जब** **aiogram 3.x** बॉट बना रहे हों और `magic-filter` संगतता व हैंडलर DI इंजेक्शन चाहिए, तो **[`wonder-filter`](https://github.com/madgagarin/wonder-filter)** उपयोग करें।
* **जब** डिक्शनरी, dataclass या डोमेन ऑब्जेक्ट्स पर **लगभग-नेटिव गति, ज़ीरो डिपेंडेंसी, `pickle` सपोर्ट और सुरक्षित फ़िल्टरिंग** चाहिए, तो **`jit-filter`** उपयोग करें।
