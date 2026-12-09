# سياسة الخصوصية — تطبيق أَقِمْ (Aqim Overlay Privacy Policy)

**آخر تحديث / Last Updated:** 2026-12-09  
**المطور / Developer:** Nawaf Alomaireen (`IMMortal-8`)

---

## العربية

يحترم تطبيق **أَقِمْ (Aqim Overlay)** خصوصيتك بالكامل. التطبيق مفتوح المصدر بالكامل (MIT License) ومجاني 100% بدون أي إعلانات أو تتبّع:

1. **لا نجمع أي بيانات شخصية:** لا يطلب التطبيق إنشاء حساب، ولا يجمع اسمك أو بريدك الإلكتروني أو أي معرّفات شخصية أو تحليلات استخدام (Telemetry).
2. **تخزين الإعدادات محلياً فقط:** جميع إعداداتك (المدينة المختارة، تعديلات أوقات المسجد، المظهر، الاختصارات) تُحفظ محلياً على جهازك فقط داخل مجلد `%APPDATA%\AqimOverlay`.
3. **الطلبات الشبكية الاختيارية:**
   - **مواقيت الصلاة (Aladhan API):** إذا فعّلت المزامنة عبر الإنترنت، يرسل التطبيق إحداثيات المدينة وتاريخ اليوم فقط لجلب مواقيت الصلاة ويخزّنها محلياً للعمل أوفلاين. يمكنك تعطيل المزامنة والاعتماد على الحساب الفلكي المحلي بالكامل.
   - **تحديد الموقع تلقائياً / البحث العالمي عن المدن:** يعمل فقط عند ضغطك يدوياً على زر «تحديد موقعي تلقائياً» أو «بحث عالمي» باستخدام خدمات `ipwho.is` / `ip-api.com` / `ipinfo.io` أو `Open-Meteo Geocoding` دون تخزين أي بيانات على خوادم خاصة بالمطور.
4. **الجسر المحلي (OBS & Stream Deck):** يعمل السيرفر المحلي على العنوان `127.0.0.1:47821` (داخل جهازك فقط — Loopback) ولا يستقبل أي اتصالات من الإنترنت الخارجي.
5. **التواصل:** لأي استفسار متعلق بالخصوصية، يمكنك التواصل عبر صفحة المشروع على GitHub: https://github.com/IMMortal-8/aqim_overlay/issues

---

## English

**Aqim Overlay** respects your privacy completely. The application is 100% free and open source (MIT License) with zero ads and zero telemetry:

1. **No Personal Data Collection:** Aqim Overlay does not require an account and does not collect, store, sell, or share any personal information, usage analytics, or crash telemetry.
2. **Local-Only Settings Storage:** All preferences (selected city, mosque offsets, overlay theme, hotkeys) are stored strictly locally on your device under `%APPDATA%\AqimOverlay`.
3. **Optional Network Requests:**
   - **Prayer Times (Aladhan API):** When online sync is enabled, only the chosen city coordinates and date are sent to retrieve daily prayer times, which are cached locally for offline use. You may disable online sync at any time to use pure offline astronomical calculation.
   - **Manual IP Auto-Location / Global City Search:** Triggered solely on explicit user action via third-party geolocation/geocoding APIs (`ipwho.is`, `ip-api.com`, `ipinfo.io`, `Open-Meteo`). No location data is sent to or retained by the developer.
4. **Local Loopback Bridge (OBS & Stream Deck):** The built-in HTTP bridge binds strictly to `127.0.0.1:47821` (localhost only) and is never exposed to external networks.
5. **Contact:** For any privacy questions, please open an issue at https://github.com/IMMortal-8/aqim_overlay/issues
