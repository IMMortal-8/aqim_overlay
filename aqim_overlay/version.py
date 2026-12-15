"""Application version and remote update defaults for Aqim Overlay."""

from __future__ import annotations

APP_NAME = "AqimOverlay"
APP_DISPLAY_NAME_AR = "أَقِمْ"
APP_VERSION = "2.7.0"

# Default remote update manifest URL (GitHub Releases API — used by standalone GitHub edition).
# Users or maintainers can change this anytime from the Updates tab in settings.
DEFAULT_UPDATE_URL = "https://api.github.com/repos/IMMortal-8/aqim_overlay/releases/latest"

# Official Microsoft Store product identity (used when running as MSIX Store package).
MS_STORE_PRODUCT_ID = "9P18PPPX1B5G"
MS_STORE_URL = f"https://apps.microsoft.com/detail/{MS_STORE_PRODUCT_ID}"
MS_STORE_PROTOCOL_URL = f"ms-windows-store://pdp/?productid={MS_STORE_PRODUCT_ID}"

# Highlights shown once to existing users in the "What's New" modal right after updating
WHATS_NEW_HIGHLIGHTS = {
    "version": APP_VERSION,
    "title_ar": "ما الجديد في هذا التحديث",
    "title_en": "What's New in This Update",
    "subtitle_ar": "أضفنا ميزات جديدة وتحسينات مهمة لتجربتك مع أَقِمْ:",
    "subtitle_en": "We've added new features and polish to improve your Aqim Overlay experience:",
    "items": [
        {
            "icon": "🎮",
            "title_ar": "حالة الديسكورد التلقائية (Discord Activity)",
            "desc_ar": "تتحدث حالتك في Discord تلقائياً وقت الصلاة إلى «رايح أصلي» مع حديث نبوي صحيح من البخاري ومسلم وعدّاد الإقامة، وتختفي تلقائياً بعدها (مع زر تشغيل/إيقاف وتجربة فورية).",
            "title_en": "Automatic Discord Activity (Rich Presence)",
            "desc_en": 'Automatically shows "Heading to pray" with an authentic Hadith and live Iqamah countdown on your Discord profile, then clears automatically (toggleable anytime in Alerts & Audio).',
        },
        {
            "icon": "✨",
            "title_ar": "نافذة «ما الجديد» بعد كل تحديث",
            "desc_ar": "من الآن فصاعداً، بعد كل تحديث تلقائي من Microsoft Store أو GitHub ستظهر لك خلاصة سريعة بأهم الإضافات الجديدة.",
            "title_en": 'Automatic "What\'s New" Highlights',
            "desc_en": "After every Microsoft Store or GitHub update, you'll see a clean summary of everything new right on first launch.",
        },
        {
            "icon": "🌍",
            "title_ar": "دعم كامل للغتين العربية والإنجليزية + ودجتات OBS",
            "desc_ar": "تبديل فوري بين العربية والإنجليزية (RTL ↔ LTR) من الشريط العلوي، مع 4 ودجتات جاهزة للبث المباشر.",
            "title_en": "Full Bilingual UI (Arabic & English) + OBS Widgets",
            "desc_en": "Instant 1-click language switching in the top bar plus 4 ready-to-use transparent OBS / Streamlabs stream widgets.",
        },
    ],
}
