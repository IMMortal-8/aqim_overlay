# دليل نشر تطبيق أَقِمْ على Microsoft Store (Partner Center Checklist)

كل البيانات التالية جاهزة للنسخ واللصق مباشرة في **Microsoft Partner Center** لضمان قبول التطبيق من أول مراجعة:

---

## 1. Pricing and availability (التسعير والتوفر)
- **Price:** Free (مجاني)
- **Markets:** All markets
- **Distribution:** Make this product available and discoverable in the Store

## 2. Properties (الخصائص)
- **Category:** `Lifestyle` أو `Utilities & tools`
- **Privacy Policy URL:**  
  `https://github.com/IMMortal-8/aqim_overlay/blob/main/PRIVACY.md`
- **Website:**  
  `https://github.com/IMMortal-8/aqim_overlay`
- **Support Contact:**  
  `https://github.com/IMMortal-8/aqim_overlay/issues`

## 3. Age ratings (التصنيف العمري)
- اختر **All other app types** ← جاوب **No** على جميع أسئلة العنف/المحتوى الحساس ← يطلع التصنيف تلقائياً **3+ / Everyone (E)**.

## 4. Packages (الحزمة)
- ارفع الملف **`AqimOverlay.msix`** (يُبنى تلقائياً مع كل Release في GitHub Actions، أو محلياً عبر `python installer/msix/build_msix.py`).
- **لا تحتاج توقيع الملف يدوياً**؛ مايكروسوفت توقّعه رسمياً بشهادتها أثناء المراجعة.

## 5. Store listings (صفحة المتجر — عربي + إنجليزي)

### أ) اللغة العربية (`Arabic — العربية`)
- **Product name:** `أقم - تذكير الصلاة`
- **Description:**
```
أَقِمْ هو رفيقك الذكي لمواقيت الصلاة والأذان والإقامة على ويندوز — مصمم خصيصاً للاعبين والستريمرز والعمل اليومي بخلفية خفيفة لا تقاطع لعبك.

أبرز المميزات:
• أوفرلاي شفاف لنقرات الماوس (Click-Through) لا يأخذ التركيز من اللعبة.
• 8 أشكال للأوفرلاي (4 بطاقات تنبيه + 4 أشرطة مصغّرة) و4 أنماط كاملة للواجهة.
• 69 مدينة جاهزة (السعودية والخليج والعالم العربي وأمريكا وكندا وأوروبا) + بحث عالمي عن أي مدينة + دعم التوقيت الصيفي التلقائي (DST).
• تخصيص كامل لأوقات الأذان والإقامة لكل صلاة لتطابق مسجدك بالدقيقة.
• وضع يوم الجمعة التلقائي، اختيار مذهب العصر (الجمهور / الحنفي)، تعديل التاريخ الهجري، ونظام 12/24 ساعة.
• 4 ودجتات جاهزة للبث المباشر (OBS & Streamlabs) + دعم إضافة Stream Deck / Mirabox N4.
• اختصارات كيبورد قابلة للتخصيص، 3 نغمات تنبيه هادئة مع تحكم بمستوى الصوت، ويعمل أوفلاين بالكامل.
```
- **Search terms:** `مواقيت الصلاة`, `أذان`, `إقامة`, `تذكير الصلاة`, `أوفرلاي`, `صلاة`, `قيمنق`

### ب) اللغة الإنجليزية (`English`)
- **Product name:** `Aqim Overlay`
- **Description:**
```
Aqim Overlay is a lightweight, open-source Islamic prayer times, Adhan, and Iqamah companion for Windows — built for gamers, streamers, and everyday desktop focus.

Key Features:
• Click-through non-intrusive HUD overlay that never interrupts gameplay.
• 8 overlay shapes (4 notification cards + 4 mini pills) and 4 full UI layouts with dark/light modes.
• 69 built-in cities worldwide (Saudi Arabia, Gulf, Arab World, US & Canada with automatic DST, Europe) plus global city search.
• Per-prayer Mosque Adhan and Iqamah time adjustments.
• Automatic Friday (Jumu'ah) mode, Shafi/Hanafi Asr calculation, Hijri date adjustment, and 12h/24h time formats.
• 4 ready-to-use OBS & Streamlabs Browser Source widgets plus Stream Deck / Mirabox N4 plugin support.
• Customizable global hotkeys, 3 gentle chime profiles with volume control, and full offline calculation support.
```
- **Search terms:** `prayer times`, `adhan`, `iqamah`, `islamic`, `gaming overlay`, `obs widget`, `muslim`

- **Store Icon:** ارفع `installer/msix/Assets/StoreListingIcon_300x300.png`
- **Screenshots:** ارفع الصور من `docs/screenshots/dashboard.png` و `docs/screenshots/mosque_settings.png`

## 6. Submission options -> Notes for certification (مهم جداً للقبول من أول مرة!)
انسخ هذا النص في خانة **Notes for certification**:
```
Aqim Overlay is a desktop Win32 application packaged via MSIX (Desktop Bridge) using the runFullTrust capability to render a click-through always-on-top prayer time overlay (HWND_TOPMOST + WS_EX_TRANSPARENT), register user-configurable global hotkeys, and host a localhost-only (127.0.0.1:47821) read-only HTTP bridge for OBS Browser Source and Stream Deck companion plugins.
When running as a Microsoft Store MSIX package, the in-app external updater is automatically disabled and updates are handled exclusively by the Microsoft Store.
No user account or login is required to test the application.
```
