"""Application version and remote update defaults for Aqim Overlay."""

from __future__ import annotations

APP_NAME = "AqimOverlay"
APP_DISPLAY_NAME_AR = "أَقِمْ"
APP_VERSION = "2.8.0"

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
            "icon": "✨",
            "title_ar": "الجزيرة التفاعلية (Dynamic Island) بأنيميشن أبل",
            "desc_ar": "نمط جديد كلياً يتحول بفيزياء نابض حقيقية من دويرة صغيرة إلى كبسولة ثم بطاقة حديث وآية بتصميم أسود عميق وحلقة ضوئية وتدرّج كشف للحديث.",
            "title_en": "Apple-Style Dynamic Island Overlay",
            "desc_en": "A brand-new spring-physics Dynamic Island style that morphs smoothly from a dot into a compact capsule and an expanded Hadith card with an obsidian finish, aurora rim, and live progress ring.",
        },
        {
            "icon": "🌙",
            "title_ar": "جزيرة مصغّرة دائمة (Mini Dynamic Island)",
            "desc_ar": "نفس التصميم الفاخر متاح الآن أيضاً كشريط مصغّر دائم بأرقام ثابتة العرض، ويتمدد تلقائياً للبطاقة عند دخول التنبيه ثم يعود كبسولة.",
            "title_en": "Persistent Mini Dynamic Island",
            "desc_en": "The same obsidian Dynamic Island design is now available as an always-on mini pill with tabular digits that expands automatically during alerts and collapses back.",
        },
        {
            "icon": "🎮",
            "title_ar": "حالة الديسكورد التلقائية + نافذة «ما الجديد»",
            "desc_ar": "تحديث تلقائي لحالتك في Discord وقت الصلاة مع حديث نبوي صحيح وعدّاد الإقامة، وملخص تلقائي للميزات الجديدة بعد كل تحديث.",
            "title_en": "Automatic Discord Activity + What's New",
            "desc_en": "Auto-updates your Discord status around prayer time with an authentic Hadith and Iqamah timer, plus a concise summary on first launch after each update.",
        },
    ],
}
