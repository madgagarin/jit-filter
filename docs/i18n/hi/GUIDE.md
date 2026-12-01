<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/GUIDE.md">English</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ru/GUIDE.md">Русский</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/es/GUIDE.md">Español</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/zh/GUIDE.md">简体中文</a> •
  <strong>हिन्दी</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/ja/GUIDE.md">日本語</a>
</p>

<p align="center">
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/README.md">README</a> •
  <strong>API गाइड</strong> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/docs/i18n/hi/COMPARISON.md">तुलना</a> •
  <a href="https://github.com/madgagarin/jit-filter/blob/main/CHANGELOG.md">Changelog</a>
</p>

---

# JIT-Filter API गाइड

**JIT-Filter** (`jit_filter`) के लिए पूर्ण API संदर्भ।

---

## 1. बुनियादी संचालन, यूनिफ़ाइड एक्सेस और लॉजिक

एट्रिब्यूट सिंटैक्स (`F.a.b`) ऑब्जेक्ट्स/dataclass/मॉडल के एट्रिब्यूट्स और `dict` / `defaultdict` / `OrderedDict` की कीज़ दोनों को पढ़ता है:

```python
from jit_filter import F

# ऑब्जेक्ट एट्रिब्यूट और डिक्शनरी की का यूनिफ़ाइड एक्सेस
f = F.user.name == "Alice"

# स्पष्ट की, लिस्ट इंडेक्स या स्लाइस एक्सेस
f = F["user"]["items"][0] == 42
f = F.nums[1:4] == [2, 3, 4]

# मेथड कॉल (पोज़िशनल और कीवर्ड आर्ग्यूमेंट्स, F सहित)
f = F.text.lower().startswith("hello")

# अंकगणित (+, -, *, /, //, %, **, रिवर्स ऑप्स सहित) और यूनरी (-, +, abs)
f = (100 / F.val) >= 5
f = (F.val + 5) // 2 == 7
f = abs(F.delta) <= 10  # abs(None) सुरक्षित रूप से 0 देता है

# बिटवाइज़ शिफ्ट और XOR (<<, >>, ^)
f = (F.flags ^ 0b10) > 0
f = (F.mask << 2) == 8

# शॉर्ट-सर्किट लॉजिकल संयोजन (&, |, ~)
f = ((F.user.age >= 18) & (F.user.role == "admin")) | ~(F.user.is_guest == True)
```

> **महत्वपूर्ण:** फ़िल्टर को हमेशा `&`, `|` और `~` (या `.not_()`) से जोड़ें। Python के `and`, `or` और `not` तुरंत `bool` में बदलते हैं और जानबूझकर `TypeError: Use & or | instead of and/or` देते हैं।

---

## 2. नेटिव कॉलेबल्स (`filter`, `map`, `sorted`) और `.call_()`

फ़िल्टर को सीधे फ़ंक्शन की तरह कॉल किया जा सकता है, या तेज़ लूप में `.resolve` पास किया जा सकता है:

```python
adults = list(filter(F.age >= 18, users))
ids = list(map(F["id"], records))
top_users = sorted(users, key=F.score.resolve, reverse=True)

# सुझाव: हॉट लूप्स में अधिकतम गति के लिए सीधे .resolve पास करें:
fast_adults = list(filter((F.age >= 18).resolve, users))
```

> **नोट:** `F.score(arg)` जैसे सादे एट्रिब्यूट पाथ को कॉल करने से मेथड-कॉल एक्सप्रेशन (`obj.score(arg)`) बनता है। कॉलबैक के रूप में सादे एट्रिब्यूट पाथ के लिए `F.score.resolve` पास करें, जबकि ऑपरेटर (`F.age >= 18`) और की-एक्सेस (`F["id"]`) को सीधे कॉल किया जा सकता है।

डिक्शनरी की, फ़ैक्टरी मेथड या मैप की गई लिस्ट के फ़ंक्शन को कॉल करने के लिए `.call_(*args, **kwargs)` उपयोग करें:

```python
f = F["fn"].call_(10)
f = F.get_factory().call_(5)
f = F.handlers[...].call_(event)
```

---

## 3. मल्टी-लेवल मैपिंग `[...]` और एग्रीगेटर्स

`Ellipsis` (`[...]`) किसी भी गहराई `N` के नेस्टेड लिस्ट कॉम्प्रिहेंशन में कंपाइल होता है, साथ में गहराई-सजग `.any()` और `.all()`:

```python
# 1D सीक्वेंस प्रोजेक्शन और फ़िल्टरिंग
f = F.order.items[...].sku
f = (F.order.items[...].price > 100).any()

# किसी भी गहराई की नेस्टेड मैपिंग (2D, 3D, ...)
f = (F.matrix[...][...].val > 0).all()
f = (F.cube[...][...][...].val > 0).any()

# मैप्ड सीक्वेंस पर एलिमेंटवाइज़ लॉजिक और इनवर्ज़न
f = (F.items[...] > 2) & (F.items[...] < 8)
f = ~(F.items[...] == 0)
```

---

## 4. प्रेडिकेट्स और हेल्पर मेथड्स

- **`.in_(container)` / `.not_in(container)`**: सुरक्षित मेंबरशिप जांच (`item in container`)। O(1) लुकअप के लिए `set` / `frozenset` उपयोग करें।
- **`.contains(item)`**: सुरक्षित रिवर्स जांच (`item in value`)। इनवर्ज़न के लिए `~F.tags.contains("banned")` उपयोग करें।
- **`.is_(other)` / `.is_not(other)`**: आइडेंटिटी जांच (`is` / `is not`); कॉन्स्टेंट या दूसरा `JitF` स्वीकार करता है (`F.a.is_(F.b)`)।
- **`.len()`**: सुरक्षित `len(value)`; `None` या बिना लंबाई वाले ऑब्जेक्ट पर `0` देता है।
- **`.regexp(pattern, flags=0)`**: `re.search` से `str(value)` में कहीं भी खोजता है (`str` या `re.Pattern`); `bool` या `None` लौटाता है।
- **`.cast(type)`**: सुरक्षित टाइप कन्वर्ज़न `type(value)` (त्रुटि पर `None` देता है)।
- **`.func(cb, *args, **kwargs)`**: एक्सेप्शन-फ़्री कस्टम फ़ंक्शन जो **`cb(value, *args, **kwargs)`** कॉल करता है (हल की गई वैल्यू पहले पास होती है)।
- **`.attr_(name)`**: आरक्षित बिल्डर नामों (`"resolve"`, `"extract"`, `"call_"`, `"any"`, या `"for"` जैसे कीवर्ड) से टकराने वाले नामों का सुरक्षित `str` एक्सेस।
- **`.not_()`**: `~` का मेथड उपनाम।

---

## 5. डेटा कैप्चर और बैच एक्सट्रैक्शन

```python
from jit_filter import F, extract_all

expr = (F.user.id.as_("uid") == 42) & (F.user.name.as_("uname") == "Alice")

# 1. तेज़ बूलियन रिज़ॉल्यूशन (बिना डिक्शनरी आवंटन)
assert expr.resolve(obj) is True

# 2. कैप्चर की गई वैल्यू को डिक्शनरी के रूप में निकालें
assert expr.extract(obj) == {"uid": 42, "uname": "Alice"}

# 3. सिंगल-पास रिज़ॉल्यूशन + कैप्चर (शॉर्ट-सर्किट शाखाएँ कैप्चर नहीं होतीं)
matched, captured = expr.resolve_with_capture(obj)
assert matched is True
assert captured == {"uid": 42, "uname": "Alice"}

# 4. JitF एक्सप्रेशन और कॉन्स्टेंट्स की डिक्शनरी का बैच मूल्यांकन
summary = extract_all({"id": F.user.id, "name": F.user.name, "schema": 1}, obj)
```

---

## 6. स्टैटिक टाइपिंग और एक्सपोर्ट्स (`JitF`, `TypedF`, `create_typed_f`, `__version__`)

```python
from typing import cast

from jit_filter import JitF, __version__, create_typed_f

class User:
    id: int
    role: str

# टाइप्ड बिल्डर: IDE मॉडल फ़ील्ड्स (UF.role, UF.id) को ऑटोकम्प्लीट करता है
UF = create_typed_f(User)
is_admin = cast(JitF, UF.role == "admin")
assert is_admin.resolve({"role": "admin"}) is True
```

> **नोट:** स्टैटिक रूप से `create_typed_f(User)` का टाइप `User` है (इसी से ऑटोकम्प्लीट मिलता है), इसलिए टाइप चेकर्स `UF.role == "admin"` को `bool` मानते हैं। रनटाइम पर यह एक `JitF` फ़िल्टर है; `mypy --strict` के अंतर्गत `.resolve()` कॉल करने के लिए `typing.cast(JitF, ...)` का उपयोग करें।

---

## 7. सीरियलाइज़ेशन, थ्रेड सेफ़्टी और फ़ॉल्ट टॉलरेंस

- **`pickle` और `copy` / `deepcopy`**: Redis, टास्क क्यू और `multiprocessing` के लिए साफ़ तौर पर सीरियलाइज़ होता है।
- **थ्रेड-सेफ़ और आइसोलेटेड**: समवर्ती प्रथम-कॉल कंपाइलेशन रेस-सेफ़ है; बिल्टिन्स मॉड्यूल लोड पर बाइंड होते हैं।
- **`defaultdict` व एरे-सेफ़**: `F.missing` और `F["missing"]` `.get()` का उपयोग करते हैं; `[...]` NumPy/Pandas जैसे एरे पर `__bool__` त्रुटि के बिना चलता है।
- **AST डेप्थ गार्ड**: **400** से अधिक AST नोड्स वाले एक्सप्रेशन पर `ValueError: AST too deep` आता है।
