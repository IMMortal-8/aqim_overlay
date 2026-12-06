## 🕌 أَقِمْ — الإصدار v2.4.1 | Release Notes

### 🛠️ إصلاح مهم في هذا التحديث (Hotfix):
- **إصلاح التحديث الصامت التلقائي من داخل التطبيق:** كان أمر إغلاق التطبيق داخل المثبّت (`taskkill /T`) يغلق شجرة العمليات بالكامل فيغلق المثبّت نفسه قبل بدء التثبيت! تم إصلاحه بالكامل + إعادة تشغيل التطبيق تلقائياً فور انتهاء التحديث الصامت.

### ✨ جميع إضافات تحديث 2.4 (Included in v2.4.x):
- **🌎 دعم كامل للولايات المتحدة وكندا والعالم + التوقيت الصيفي التلقائي (DST):**
  - إضافة **30 مدينة عالمية جديدة** تغطي جميع المناطق الزمنية الست في أمريكا (نيويورك، واشنطن، بوسطن، ميامي، أتلانتا، ديترويت/ديربورن، كولومبوس، شيكاغو، هيوستن، دالاس، أوستن، مينيابوليس، دنفر، فينيكس، لاس فيغاس، لوس أنجلوس، سان دييغو، سان فرانسيسكو، سياتل، ألاسكا، هاواي) بالإضافة لكندا وأوروبا وماليزيا وأستراليا (المجموع الآن **69 مدينة** جاهزة).
  - محرك مناطق زمنية ذكي (`IANA Timezone + DST`) يضبط التوقيت الصيفي والشتوي تلقائياً بدقة، ويستثني الولايات التي لا تعتمد التوقيت الصيفي (مثل أريزونا وهاواي)، ويحوّل طريقة الحساب تلقائياً إلى **ISNA** لمدن أمريكا الشمالية.
- **🌍 ميزة «بحث عالمي» عن أي مدينة أو ولاية في العالم:**
  - يمكنك الآن البحث عن أي مدينة صغيرة أو مدينة جامعية في أمريكا أو أي دولة أخرى (مثل `Orlando` أو `Ann Arbor` أو `Tempe`) وضبط إحداثياتها ومنطقتها الزمنية تلقائياً بضغطة زر.
- **📡 إصلاح وتطوير زر «تحديد موقعي تلقائياً» عبر الشبكة (IP):**
  - ترقية تحديد الموقع التلقائي ليعمل عبر **3 مصادر احتياطية متتالية** (`ipwho.is` ← `ip-api.com` ← `ipinfo.io`) لتجاوز حظر Cloudflare وضمان العمل السريع على أجهزة الكمبيوتر المكتبية بدون GPS.
- **🎨 8 أشكال مخصصة للأوفرلاي داخل الألعاب (4 بطاقات + 4 أشرطة مصغّرة):**
  - **أشكال بطاقة التنبيه:** كلاسيكي، ساعة دائرية (`Ring Dial`)، تكتيكي قيمنق (`Cyber HUD`)، وشريط مدمج (`Dynamic Island`).
  - **أشكال الشريط المصغّر الدائم (Mini Pill):** كبسولة، دائرة مصغّرة (`Compact Orb`)، تكتيكي (`HUD Bar`)، ونص عائم شفاف (`Floating Text`).
  - إضافة **معاينة تفاعلية مزدوجة** وزر «معاينة الشريط المصغّر» مباشرة على الشاشة داخل تبويب «الأوفرلاي والمظهر».

---

### English Summary
- **Full US, Canada & World Support with Automatic DST:** Added 30 new cities (69 total) spanning all 6 US time zones with automatic Daylight Saving Time handling (and Arizona/Hawaii no-DST support) plus auto-ISNA selection.
- **Global City Search:** Search any town, state, or university city worldwide with automatic coordinates and IANA timezone detection.
- **Reliable Network IP Auto-Location:** Upgraded to a 3-provider fallback chain (`ipwho.is` → `ip-api.com` → `ipinfo.io`).
- **8 In-Game Overlay Shapes:** 4 notification card styles (Classic, Ring Dial, Cyber HUD, Dynamic Island) + 4 Mini Pill styles (Capsule, Compact Orb, HUD Bar, Floating Text) with live dual preview.
