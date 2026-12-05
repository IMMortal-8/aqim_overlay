<div align="center" dir="rtl">

# 🕌 أَقِمْ — Aqim Overlay

**تذكير الصلاة الذكي للاعبين ومستخدمي الكمبيوتر — مفتوح المصدر بالكامل (Open Source)**

[![License: MIT](https://img.shields.io/badge/License-MIT-10b981.svg?style=for-the-badge)](LICENSE)
[![Open Source](https://img.shields.io/badge/Open%20Source-100%25-0ea5e9.svg?style=for-the-badge)](https://github.com/IMMortal-8/aqim_overlay)
[![Version](https://img.shields.io/badge/Version-2.0.0-f59e0b.svg?style=for-the-badge)](https://github.com/IMMortal-8/aqim_overlay/releases)
[![Platform](https://img.shields.io/badge/Platform-Windows-6366f1.svg?style=for-the-badge)](#التثبيت-والتشغيل)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776ab.svg?style=for-the-badge)](#التثبيت-والتشغيل)

أوفرلاي عربي خفيف وأنيق بواجهة ويب حديثة يذكّرك بمواقيت الصلاة قبل الأذان وقبل الإقامة أثناء اللعب أو العمل **بدون إزعاج أو إخراجك من اللعبة** — مجاني ومفتوح المصدر للجميع.

</div>

---

## ✨ أبرز المميزات

- **🌍 مشروع مفتوح المصدر بالكامل (Open Source — MIT):** الكود مفتوح للجميع للمراجعة، التطوير، والمساهمة بكل شفافية وأمان.
- **🎨 واجهة ويب عصرية ومرتبة:** تصميم عربي حديث (`RTL`) يدعم الوضع الداكن والفاتح والتلقائي، مع عرض التاريخ الهجري والميلادي ووقت الشروق ومواقيت الصلوات الخمس.
- **👋 جولة تعريفية تفاعلية عند أول تشغيل:** ترحّب بك وتساعدك على اختيار مدينتك وضبط أوقات مسجدك ووضع الأوفرلاي خلال ثوانٍ.
- **📍 اختيار المدينة بسهولة (39+ مدينة + تحديد تلقائي):** يشمل **الأحساء**، الرياض، جدة، مكة المكرمة، المدينة المنورة، الدمام، الخبر، وبقية مدن السعودية والخليج والعالم العربي، مع بحث فوري وتحديد تلقائي للموقع وإحداثيات مخصصة.
- **🕌 تخصيص كامل لأوقات مسجدك (الأذان والإقامة):** لأن بعض المساجد تتقدم أو تتأخر في الأذان أو الإقامة، يمكنك تعديل وقت الأذان (+/- دقائق) ومدة الإقامة لكل صلاة على حدة مع معاينة مباشرة للوقت الفعلي وقوالب سريعة.
- **🎮 لا يسرق التحكم من اللعبة (`Click-Through & No-Activate`):** الأوفرلاي شفاف لنقرات الماوس ولا يأخذ التركيز من لعبتك أبداً.
- **🎭 5 ثيمات للأوفرلاي + معاينة تفاعلية:** زجاجي داكن، ليلي زمردي، ذهبي ملكي، أرجواني قيمنق، وبسيط شفاف، مع مخطط شاشة تفاعلي لاختيار الزاوية.
- **⌨️ اختصارات عالمية داخل الألعاب:**
  - `Ctrl + Alt + P` : إظهار أو إخفاء الأوفرلاي.
  - `Ctrl + Alt + S` : صليت / إخفاء تنبيه الصلاة الحالية.
- **📡 يعمل أونلاين وأوفلاين:** يزامن المواقيت يومياً عبر Aladhan API ويحتفظ بنسخة محلية مع حساب فلكي دقيق كخيار احتياطي.
- **🔄 نظام التحديث عن بعد (Remote Auto-Updater):** يتحقق من وجود إصدارات جديدة من GitHub Releases تلقائياً أو يدوياً، وينزّل التحديث ويثبّته مع الحفاظ الكامل على إعداداتك (`settings.json`).

---

## 🚀 التحميل والتثبيت

### للمستخدمين العاديين (موصى به — بدون بايثون!)
لا تحتاج لتنزيل بايثون أو أي ملفات إضافية:
1. افتح صفحة [**الإصدارات (Releases)**](https://github.com/IMMortal-8/aqim_overlay/releases/latest).
2. حمّل ملف التثبيت الجاهز **`AqimOverlay_Setup_2.0.0.exe`**.
3. اضغط عليه واتبع خطوات التثبيت السريعة (ثوانٍ معدودة، بدون الحاجة لصلاحيات مسؤول)، وسيشتغل التطبيق مباشرة مع اختصار على سطح المكتب وقائمة ابدأ!

---

### للمطورين (التشغيل من الكود المصدري)
- نظام **Windows 10 / 11** و **Python 3.10** أو أحدث:
1. استنسخ المشروع من GitHub:
   ```powershell
   git clone https://github.com/IMMortal-8/aqim_overlay.git
   cd aqim_overlay
   ```
2. ثبّت المكتبات المطلوبة:
   ```powershell
   pip install -r requirements.txt
   ```
3. شغّل التطبيق عبر النقر المزدوج على `run.bat` أو من الطرفية:
   ```powershell
   python main.py
   ```
4. لبناء نسخة `EXE` ومثبّت ويندوز محلياً: شغّل `build_installer.bat`.

> **💡 نصيحة للاعبين:** لظهور الأوفرلاي فوق الألعاب بسلاسة، يُنصح بضبط اللعبة على وضع **Borderless Windowed (ملء الشاشة بلا حدود)**.

---

## 🔄 التحديث عن بعد (Remote Updates)

التطبيق مضبوط افتراضياً ليتحقق من أحدث الإصدارات من GitHub Releases لهذا المستودع:
```
https://api.github.com/repos/IMMortal-8/aqim_overlay/releases/latest
```
كما يمكنك تغيير رابط التحديث من تبويب **الإعدادات والتحديث** داخل التطبيق لاستخدام أي مستودع GitHub آخر أو ملف `version.json` مخصص:

```json
{
  "version": "2.1.0",
  "download_url": "https://example.com/aqim_overlay_2.1.0.zip",
  "release_url": "https://example.com/releases/2.1.0",
  "published_at": "2026-12-10",
  "sha256": "",
  "changelog": "- تحسينات جديدة\n- إصلاحات للأخطاء"
}
```

عند دفع أي Tag جديد يبدأ بـ `v` (مثل `v2.0.0`)، يقوم GitHub Actions في `.github/workflows/release.yml` تلقائياً بتجهيز حزمة `.zip` ونشر إصدار جديد جاهز للتحديث عن بعد.

---

## 🧪 تشغيل الاختبارات

```powershell
$env:PYTHONPATH=".."
python -m pytest -v tests/
```

---

## 🤝 المساهمة (Open Source & Contributing)

هذا المشروع **مفتوح المصدر (Open Source)** ونرحب بأي مساهمة أو اقتراح لتحسينه!
- وجدت خطأ أو عندك فكرة؟ افتح **Issue** جديدة.
- تبي تضيف ميزة أو تصلّح مشكلة؟ سوي **Fork** للمستودع وأرسل **Pull Request**.
- لا تنسَ دعم المشروع بـ ⭐ **Star** على GitHub إذا أعجبك!

---

## 📜 الرخصة (License)

مرخّص تحت رخصة **MIT** — يمكنك استخدامه وتعديله ومشاركته بحرية. راجع ملف [LICENSE](LICENSE) لمزيد من التفاصيل.

---

<div align="center">

### English Summary

**Aqim Overlay (`أَقِمْ`)** is a 100% **Open Source (MIT)** Arabic prayer-time overlay and desktop companion built for Windows gamers and PC users. It features a modern RTL Web UI (`PySide6 WebEngine`), an interactive first-run onboarding wizard, 39+ Saudi/Gulf/Arab cities (including Al-Ahsa) with IP auto-detection, per-prayer Adhan & Iqamah mosque adjustments, a click-through non-activating gaming HUD overlay, offline astronomical fallback, and a built-in remote auto-updater powered by GitHub Releases.

---

### 👨‍💻 المطور (Developer)

من تطوير **نواف — Nawwaf (immortal)**  
🎮 **Discord:** `pci9`

</div>
