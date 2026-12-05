<div align="center">

# 🕌 أَقِمْ — Aqim Overlay

**تذكير الصلاة الذكي للاعبين ومستخدمي الكمبيوتر — مفتوح المصدر (100% Open Source)**  
**Smart Arabic Prayer-Time Gaming Overlay for Windows — 100% Open Source (MIT)**

<br />

<a href="https://github.com/IMMortal-8/aqim_overlay/releases/latest/download/AqimOverlay_Setup.exe">
  <img src="https://img.shields.io/badge/%E2%AC%87%EF%B8%8F%20%D8%AA%D8%AD%D9%85%D9%8A%D9%84%20%D9%84%D9%84%D9%88%D9%8A%D9%86%D8%AF%D9%88%D8%B2%20%7C%20Download%20EXE-v2.0.0%20(No%20Python%20Needed)-10b981?style=for-the-badge&logo=windows&logoColor=white" alt="تحميل للويندوز — Download EXE" height="48" />
</a>

<br /><br />

[![License: MIT](https://img.shields.io/badge/License-MIT-0ea5e9.svg?style=flat-square)](LICENSE)
[![Open Source](https://img.shields.io/badge/Open%20Source-100%25-10b981.svg?style=flat-square)](https://github.com/IMMortal-8/aqim_overlay)
[![Platform](https://img.shields.io/badge/Windows-10%20%2F%2011-6366f1.svg?style=flat-square)](https://github.com/IMMortal-8/aqim_overlay/releases/latest)
[![Auto Updates](https://img.shields.io/badge/Remote%20Updates-Enabled-f59e0b.svg?style=flat-square)](https://github.com/IMMortal-8/aqim_overlay/releases)

<sub>اضغط زر التحميل أعلاه لتحميل ملف التثبيت المباشر `AqimOverlay_Setup.exe` — يعمل فوراً بدون بايثون • Click above to download the direct Windows installer (no Python required).</sub>

</div>

---

## 📸 صور من التطبيق والأوفرلاي | App & Overlay Preview

<div align="center">
  <img src="docs/screenshots/overlay_hud.png" alt="Aqim Overlay HUD States" width="96%" />
  <br /><br />
  <img src="docs/screenshots/dashboard.png" alt="Aqim Overlay Dashboard" width="96%" />
  <br /><br />
  <img src="docs/screenshots/mosque_settings.png" alt="Mosque Adhan and Iqamah Adjustments" width="96%" />
  <br /><br />
  <img src="docs/screenshots/overlay_studio.png" alt="Overlay Studio" width="96%" />
  <br /><br />
  <img src="docs/screenshots/onboarding.png" alt="First-Run Onboarding" width="96%" />
</div>

---

## ✨ أبرز المميزات | Highlights

| 🇸🇦 العربية | 🇬🇧 English |
| :--- | :--- |
| **مفتوح المصدر بالكامل (MIT):** مجاني للجميع وبشفافية كاملة. | **100% Open Source (MIT):** Free, transparent, and community-friendly. |
| **واجهة ويب عصرية + جولة تعريفية:** داكن/فاتح مع التاريخ الهجري والميلادي ووقت الشروق. | **Modern Web UI & Onboarding:** Dark/light themes, Hijri/Gregorian date, and Sunrise. |
| **39+ مدينة (تشمل الأحساء) + تحديد تلقائي:** بحث فوري أو تحديد تلقائي أو إحداثيات مخصصة. | **39+ Cities (incl. Al-Ahsa) + Auto-Detect:** Instant search, IP detection, or custom coords. |
| **تعديل أوقات المسجد (الأذان والإقامة):** تحكّم دقيق بدقائق الأذان والإقامة لكل صلاة. | **Mosque Adhan & Iqamah Adjustments:** Per-prayer minute offsets and quick presets. |
| **لا يسرق التحكم (`Click-Through`):** شفاف للماوس ولا يخرجك من اللعبة (`Ctrl+Alt+P` / `Ctrl+Alt+S`). | **Click-Through Gaming HUD:** Never steals focus (`Ctrl+Alt+P` toggle, `Ctrl+Alt+S` dismiss). |
| **دعم Xbox Game Bar + OBS Overlay:** جاهز للعمل فوق ألعاب Fullscreen (عبر Game Bar Widget) أو كـ Browser Source في البثوث. | **Xbox Game Bar & OBS Ready:** Includes UWP Game Bar Widget source for Exclusive Fullscreen + local HUD (`127.0.0.1:47821/overlay`). |
| **تحديث تلقائي عن بعد + يعمل أوفلاين:** يتحدث تلقائياً من GitHub Releases ويعمل بدون إنترنت. | **Remote Auto-Updater & Offline Mode:** Updates from GitHub Releases and works offline. |

---

<details>
<summary><strong>🛠️ للمطورين: التشغيل والبناء من الكود المصدري | For Developers (Run & Build from Source)</strong></summary>

```powershell
git clone https://github.com/IMMortal-8/aqim_overlay.git
cd aqim_overlay
pip install -r installer/requirements.txt
python -m aqim_overlay.main
```

- **Tests / الاختبارات:** `python -m pytest -v aqim_overlay/tests/`
- **Build EXE & Installer / بناء المثبّت:** `.\installer\build_installer.bat`

</details>

---

<div align="center">

### 👨‍💻 المطور | Developer

من تطوير **نواف — Nawwaf (immortal)** • **Discord:** `pci9`  
مرخّص تحت رخصة **[MIT Open Source License](LICENSE)** — ادعم المشروع بـ ⭐ **Star**!

</div>
