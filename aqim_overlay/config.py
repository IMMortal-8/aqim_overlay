"""Configuration, city presets, and Arabic gamer/classic messaging for Aqim Overlay."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
import math
import os
from pathlib import Path
import sys
from typing import Dict, List, Optional

from aqim_overlay.version import DEFAULT_UPDATE_URL

IS_FROZEN = bool(getattr(sys, "frozen", False))

if IS_FROZEN:
    # PyInstaller bundles read-only data (web/, assets/) inside _MEIPASS
    BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    _appdata = Path(os.environ.get("APPDATA") or Path.home())
    DATA_DIR = _appdata / "AqimOverlay"
    DATA_DIR.mkdir(parents=True, exist_ok=True)
else:
    BUNDLE_DIR = Path(__file__).resolve().parent
    DATA_DIR = BUNDLE_DIR

APP_DIR = BUNDLE_DIR
SETTINGS_PATH = DATA_DIR / "settings.json"
CACHE_PATH = DATA_DIR / "cache.json"
ASSETS_DIR = BUNDLE_DIR / "assets"
WEB_DIR = BUNDLE_DIR / "web"

PRAYER_KEYS = ("Fajr", "Dhuhr", "Asr", "Maghrib", "Isha")

PRAYER_NAMES_AR: Dict[str, str] = {
    "Fajr": "الفجر",
    "Sunrise": "الشروق",
    "Dhuhr": "الظهر",
    "Asr": "العصر",
    "Maghrib": "المغرب",
    "Isha": "العشاء",
}

CALC_METHODS: Dict[str, Dict[str, object]] = {
    "umm_al_qura": {"name_ar": "أم القرى (السعودية)", "aladhan_id": 4},
    "mwl": {"name_ar": "رابطة العالم الإسلامي", "aladhan_id": 3},
    "egypt": {"name_ar": "الهيئة المصرية العامة للمساحة", "aladhan_id": 5},
    "isna": {"name_ar": "الجمعية الإسلامية بأمريكا الشمالية (ISNA)", "aladhan_id": 2},
    "karachi": {"name_ar": "جامعة العلوم الإسلامية بكراتشي", "aladhan_id": 1},
}


@dataclass(frozen=True)
class CityPreset:
    key: str
    name_ar: str
    city_en: str
    country_ar: str
    lat: float
    lon: float
    tz_offset: float
    aliases: str = ""


CITIES: List[CityPreset] = [
    # السعودية — المدن الرئيسية والمناطق
    CityPreset("al_ahsa", "الأحساء", "Al-Ahsa", "السعودية", 25.3833, 49.5867, 3.0, "الهفوف المبرز الحسا Hofuf Mubarraz"),
    CityPreset("riyadh", "الرياض", "Riyadh", "السعودية", 24.7136, 46.6753, 3.0, "العاصمة"),
    CityPreset("makkah", "مكة المكرمة", "Makkah", "السعودية", 21.3891, 39.8579, 3.0, "مكه Mecca"),
    CityPreset("madinah", "المدينة المنورة", "Madinah", "السعودية", 24.5247, 39.5692, 3.0, "المدينه Medina"),
    CityPreset("jeddah", "جدة", "Jeddah", "السعودية", 21.4858, 39.1925, 3.0, "جده"),
    CityPreset("dammam", "الدمام", "Dammam", "السعودية", 26.4207, 50.0888, 3.0, "الشرقية"),
    CityPreset("khobar", "الخبر", "Khobar", "السعودية", 26.2172, 50.1971, 3.0, "الظهران الشرقية Dhahran"),
    CityPreset("dhahran", "الظهران", "Dhahran", "السعودية", 26.2361, 50.0393, 3.0, "الشرقية"),
    CityPreset("jubail", "الجبيل", "Jubail", "السعودية", 27.0174, 49.6225, 3.0, "الشرقية"),
    CityPreset("qatif", "القطيف", "Qatif", "السعودية", 26.5196, 50.0115, 3.0, "الشرقية"),
    CityPreset("hafr_albatin", "حفر الباطن", "Hafr Al-Batin", "السعودية", 28.4328, 45.9708, 3.0, "الشرقية"),
    CityPreset("taif", "الطائف", "Taif", "السعودية", 21.2703, 40.4158, 3.0, "الطايف"),
    CityPreset("buraidah", "بريدة", "Buraidah", "السعودية", 26.3260, 43.9750, 3.0, "القصيم Qassim"),
    CityPreset("unaizah", "عنيزة", "Unaizah", "السعودية", 26.0840, 43.9935, 3.0, "القصيم Qassim"),
    CityPreset("hail", "حائل", "Hail", "السعودية", 27.5114, 41.7208, 3.0, "حايل"),
    CityPreset("abha", "أبها", "Abha", "السعودية", 18.2164, 42.5053, 3.0, "عسير Asir"),
    CityPreset("khamis_mushait", "خميس مشيط", "Khamis Mushait", "السعودية", 18.3061, 42.7297, 3.0, "عسير"),
    CityPreset("tabuk", "تبوك", "Tabuk", "السعودية", 28.3835, 36.5662, 3.0, "الشمال"),
    CityPreset("jazan", "جازان", "Jazan", "السعودية", 16.8892, 42.5511, 3.0, "جيزان Jizan"),
    CityPreset("najran", "نجران", "Najran", "السعودية", 17.4933, 44.1277, 3.0, ""),
    CityPreset("albaha", "الباحة", "Al-Baha", "السعودية", 20.0129, 41.4677, 3.0, "الباحه"),
    CityPreset("sakaka", "سكاكا", "Sakaka", "السعودية", 29.9697, 40.2064, 3.0, "الجوف Al-Jouf"),
    CityPreset("arar", "عرعر", "Arar", "السعودية", 30.9753, 41.0381, 3.0, "الحدود الشمالية"),
    CityPreset("yanbu", "ينبع", "Yanbu", "السعودية", 24.0895, 38.0618, 3.0, ""),
    CityPreset("alkharj", "الخرج", "Al-Kharj", "السعودية", 24.1556, 47.3120, 3.0, ""),
    # الخليج والعالم العربي
    CityPreset("dubai", "دبي", "Dubai", "الإمارات", 25.2048, 55.2708, 4.0, "الامارات UAE"),
    CityPreset("abudhabi", "أبوظبي", "Abu Dhabi", "الإمارات", 24.4539, 54.3773, 4.0, "الامارات UAE"),
    CityPreset("sharjah", "الشارقة", "Sharjah", "الإمارات", 25.3463, 55.4209, 4.0, "الامارات"),
    CityPreset("kuwait", "الكويت", "Kuwait City", "الكويت", 29.3759, 47.9774, 3.0, ""),
    CityPreset("doha", "الدوحة", "Doha", "قطر", 25.2854, 51.5310, 3.0, "الدوحه Qatar"),
    CityPreset("manama", "المنامة", "Manama", "البحرين", 26.2285, 50.5860, 3.0, "المنامه Bahrain"),
    CityPreset("muscat", "مسقط", "Muscat", "عُمان", 23.5880, 58.3829, 4.0, "عمان Oman"),
    CityPreset("cairo", "القاهرة", "Cairo", "مصر", 30.0444, 31.2357, 2.0, "القاهره Egypt"),
    CityPreset("alexandria", "الإسكندرية", "Alexandria", "مصر", 31.2001, 29.9187, 2.0, "الاسكندرية"),
    CityPreset("amman", "عمّان", "Amman", "الأردن", 31.9454, 35.9284, 3.0, "عمان الاردن Jordan"),
    CityPreset("baghdad", "بغداد", "Baghdad", "العراق", 33.3152, 44.3661, 3.0, "Iraq"),
    CityPreset("beirut", "بيروت", "Beirut", "لبنان", 33.8938, 35.5018, 2.0, "Lebanon"),
    CityPreset("rabat", "الرباط", "Rabat", "المغرب", 34.0209, -6.8416, 1.0, "Morocco"),
    CityPreset("tunis", "تونس", "Tunis", "تونس", 36.8065, 10.1815, 1.0, "Tunisia"),
]

CITY_MAP: Dict[str, CityPreset] = {c.key: c for c in CITIES}


def find_nearest_city(lat: float, lon: float, max_km: float = 65.0) -> Optional[CityPreset]:
    """Return the closest CityPreset within max_km using the Haversine formula, or None."""
    best_city: Optional[CityPreset] = None
    best_dist = float("inf")
    r_earth = 6371.0
    lat1 = math.radians(lat)
    lon1 = math.radians(lon)
    for city in CITIES:
        lat2 = math.radians(city.lat)
        lon2 = math.radians(city.lon)
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
        dist = 2 * r_earth * math.asin(min(1.0, math.sqrt(a)))
        if dist < best_dist:
            best_dist = dist
            best_city = city
    if best_city is not None and best_dist <= max_km:
        return best_city
    return None


def _default_iqamah_offsets() -> Dict[str, int]:
    return {
        "Fajr": 25,
        "Dhuhr": 20,
        "Asr": 20,
        "Maghrib": 10,
        "Isha": 20,
    }


def _default_adjustments() -> Dict[str, int]:
    return {k: 0 for k in PRAYER_KEYS}


@dataclass
class AppConfig:
    # Location & calculation
    city_key: str = "riyadh"
    use_custom_coords: bool = False
    custom_city_name: str = "موقع مخصص"
    custom_lat: float = 24.7136
    custom_lon: float = 46.6753
    custom_tz_offset: float = 3.0
    calc_method: str = "umm_al_qura"
    use_online_api: bool = True
    time_adjustments: Dict[str, int] = field(default_factory=_default_adjustments)

    # Iqamah offsets (minutes after Adhan)
    iqamah_offsets: Dict[str, int] = field(default_factory=_default_iqamah_offsets)

    # Reminder triggers
    pre_adhan_minutes: List[int] = field(default_factory=lambda: [10, 5])
    notify_at_adhan: bool = True
    pre_iqamah_minutes: List[int] = field(default_factory=lambda: [10, 5, 2])
    sticky_last_minutes: int = 5
    toast_duration_sec: int = 12

    # Overlay appearance
    overlay_enabled: bool = True
    display_mode: str = "smart"  # "smart" | "always_pill" | "toast_only"
    position: str = "top_right"  # "top_right" | "top_left" | "bottom_right" | "bottom_left" | "top_center"
    margin_x: int = 24
    margin_y: int = 24
    opacity: float = 0.92
    scale: str = "medium"  # "small" | "medium" | "large"
    theme: str = "glass_dark"  # "glass_dark" | "emerald_night" | "royal_gold" | "cyber_purple" | "minimal"
    message_tone: str = "faith"  # "faith" | "gamer" | "classic"
    show_quran_hadith: bool = True
    monitor_index: int = -1  # -1 = primary/auto, 0..N = specific monitor
    fallback_to_secondary_monitor: bool = True
    windows_notification_on_fullscreen: bool = True

    # Audio, UI & startup
    sound_enabled: bool = True
    start_minimized: bool = False
    startup_with_windows: bool = False
    ui_theme: str = "dark"  # "dark" | "light" | "system"
    ui_skin: str = "emerald"  # "emerald" | "royal_gold" | "cyber_purple"
    ui_layout: str = "classic"  # "classic" | "mihrab" | "hud_command" | "liquid_glass"
    onboarding_completed: bool = False

    # Remote updates
    auto_check_updates: bool = True
    update_manifest_url: str = DEFAULT_UPDATE_URL

    def active_location(self) -> tuple[float, float, float, str]:
        if self.use_custom_coords:
            label = (self.custom_city_name or "").strip() or "موقع مخصص"
            return (
                float(self.custom_lat),
                float(self.custom_lon),
                float(self.custom_tz_offset),
                label,
            )
        city = CITY_MAP.get(self.city_key, CITY_MAP["riyadh"])
        return city.lat, city.lon, city.tz_offset, city.name_ar

    @classmethod
    def load(cls, path: Path = SETTINGS_PATH) -> "AppConfig":
        if not path.exists():
            return cls()
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return cls()

        defaults = cls()
        data = asdict(defaults)
        for key, value in raw.items():
            if key in data:
                if isinstance(data[key], dict) and isinstance(value, dict):
                    merged = dict(data[key])
                    merged.update(value)
                    data[key] = merged
                else:
                    data[key] = value
        # Normalize lists and bounds
        data["pre_adhan_minutes"] = sorted(
            {int(m) for m in data["pre_adhan_minutes"] if int(m) > 0}, reverse=True
        )
        data["pre_iqamah_minutes"] = sorted(
            {int(m) for m in data["pre_iqamah_minutes"] if int(m) > 0}, reverse=True
        )
        if data.get("ui_skin") not in ("emerald", "royal_gold", "cyber_purple"):
            data["ui_skin"] = "emerald"
        if data.get("ui_layout") not in ("classic", "mihrab", "hud_command", "liquid_glass"):
            data["ui_layout"] = "classic"
        data["opacity"] = max(0.45, min(1.0, float(data["opacity"])))
        data["toast_duration_sec"] = max(4, min(60, int(data["toast_duration_sec"])))
        data["sticky_last_minutes"] = max(0, min(20, int(data["sticky_last_minutes"])))
        return cls(**data)

    def save(self, path: Path = SETTINGS_PATH) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(asdict(self), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


def _format_minutes_ar(minutes: int) -> str:
    if minutes <= 1:
        return "دقيقة"
    if minutes == 2:
        return "دقيقتين"
    if 3 <= minutes <= 10:
        return f"{minutes} دقائق"
    return f"{minutes} دقيقة"


# Verified Quranic verses and authentic Hadiths for prayer reminders
PRAYER_REMINDERS_QUOTES: Dict[str, List[str]] = {
    "pre_adhan": [
        "﴿إِنَّ الصَّلَاةَ كَانَتْ عَلَى الْمُؤْمِنِينَ كِتَابًا مَّوْقُوتًا﴾",
        "﴿حَافِظُوا عَلَى الصَّلَوَاتِ وَالصَّلَاةِ الْوُسْطَىٰ﴾",
        "قال ﷺ: «أَحَبُّ الأَعْمَالِ إِلَى اللَّهِ الصَّلَاةُ عَلَى وَقْتِهَا»",
    ],
    "adhan": [
        "﴿إِنَّ الصَّلَاةَ كَانَتْ عَلَى الْمُؤْمِنِينَ كِتَابًا مَّوْقُوتًا﴾",
        "قال ﷺ: «أَرِحْنَا بِهَا يَا بِلَالُ» — حيّ على الصلاة",
        "﴿وَأَقِمِ الصَّلَاةَ إِنَّ الصَّلَاةَ تَنْهَىٰ عَنِ الْفَحْشَاءِ وَالْمُنكَرِ﴾",
    ],
    "iqamah_window": [
        "قال ﷺ: «صَلَاةُ الجَمَاعَةِ تَفْضُلُ صَلَاةَ الفَذِّ بِسَبْعٍ وَعِشْرِينَ دَرَجَةً»",
        "قال ﷺ: «أَحَبُّ الأَعْمَالِ إِلَى اللَّهِ الصَّلَاةُ عَلَى وَقْتِهَا»",
        "﴿وَأَقِيمُوا الصَّلَاةَ وَآتُوا الزَّكَاةَ وَارْكَعُوا مَعَ الرَّاكِعِينَ﴾",
    ],
    "iqamah_urgent": [
        "قال ﷺ: «صَلَاةُ الجَمَاعَةِ تَفْضُلُ صَلَاةَ الفَذِّ بِسَبْعٍ وَعِشْرِينَ دَرَجَةً»",
        "قال ﷺ: «أَحَبُّ الأَعْمَالِ إِلَى اللَّهِ الصَّلَاةُ عَلَى وَقْتِهَا»",
        "﴿إِنَّ الصَّلَاةَ كَانَتْ عَلَى الْمُؤْمِنِينَ كِتَابًا مَّوْقُوتًا﴾",
    ],
    "iqamah_now": [
        "﴿قَدْ أَفْلَحَ الْمُؤْمِنُونَ ۝ الَّذِينَ هُمْ فِي صَلَاتِهِمْ خَاشِعُونَ﴾",
        "قال ﷺ: «أَقْرَبُ مَا يَكُونُ العَبْدُ مِنْ رَبِّهِ وَهُوَ سَاجِدٌ»",
    ],
    "idle": [
        "﴿إِنَّ الصَّلَاةَ كَانَتْ عَلَى الْمُؤْمِنِينَ كِتَابًا مَّوْقُوتًا﴾",
        "قال ﷺ: «أَحَبُّ الأَعْمَالِ إِلَى اللَّهِ الصَّلَاةُ عَلَى وَقْتِهَا»",
        "قال ﷺ: «مَنْ صَلَّى البَرْدَيْنِ دَخَلَ الجَنَّةَ»",
    ],
}


def _pick_quote(stage: str, prayer_ar: str) -> str:
    # Special authentic Hadith for Fajr & Asr (البردين)
    if prayer_ar in ("الفجر", "العصر") and stage in ("pre_adhan", "idle"):
        return "قال ﷺ: «مَنْ صَلَّى البَرْدَيْنِ دَخَلَ الجَنَّةَ»"
    quotes = PRAYER_REMINDERS_QUOTES.get(stage) or PRAYER_REMINDERS_QUOTES["idle"]
    idx = sum(ord(ch) for ch in prayer_ar) % len(quotes)
    return quotes[idx]


def format_alert_message(
    stage: str,
    prayer_ar: str,
    minutes_left: int = 0,
    tone: str = "faith",
) -> tuple[str, str]:
    """Return (badge_title, body_message) in Arabic for the given reminder stage."""
    m_txt = _format_minutes_ar(max(1, minutes_left))
    quote = _pick_quote(stage, prayer_ar)

    if tone == "faith":
        if stage == "pre_adhan":
            return (f"🕌 اقترب أذان {prayer_ar} ({m_txt})", quote)
        if stage == "adhan":
            return (f"🕌 حان أذان {prayer_ar}", "﴿إِنَّ الصَّلَاةَ كَانَتْ عَلَى الْمُؤْمِنِينَ كِتَابًا مَّوْقُوتًا﴾")
        if stage == "iqamah_window":
            return (f"⏱️ إقامة {prayer_ar} بعد {m_txt}", quote)
        if stage == "iqamah_urgent":
            return (f"⚡ إقامة {prayer_ar} ({m_txt})", "قال ﷺ: «صَلَاةُ الجَمَاعَةِ تَفْضُلُ صَلَاةَ الفَذِّ بِسَبْعٍ وَعِشْرِينَ دَرَجَةً»")
        if stage == "iqamah_now":
            return (f"🤲 أُقيمت صلاة {prayer_ar}", "﴿قَدْ أَفْلَحَ الْمُؤْمِنُونَ ۝ الَّذِينَ هُمْ فِي صَلَاتِهِمْ خَاشِعُونَ﴾")
        return (f"🕌 الصلاة القادمة: {prayer_ar}", quote)

    if tone == "classic":
        if stage == "pre_adhan":
            return (f"اقترب أذان {prayer_ar}", f"تبقّى {m_txt} على أذان {prayer_ar} • {quote}")
        if stage == "adhan":
            return (f"حان أذان {prayer_ar}", "﴿إِنَّ الصَّلَاةَ كَانَتْ عَلَى الْمُؤْمِنِينَ كِتَابًا مَّوْقُوتًا﴾")
        if stage == "iqamah_urgent":
            return (f"إقامة {prayer_ar}", f"تبقّى {m_txt} • قال ﷺ: «أَحَبُّ الأَعْمَالِ إِلَى اللَّهِ الصَّلَاةُ عَلَى وَقْتِهَا»")
        if stage == "iqamah_window":
            return (f"انتظار إقامة {prayer_ar}", f"باقي {m_txt} على إقامة صلاة {prayer_ar}.")
        if stage == "iqamah_now":
            return (f"أُقيمت صلاة {prayer_ar}", "﴿قَدْ أَفْلَحَ الْمُؤْمِنُونَ ۝ الَّذِينَ هُمْ فِي صَلَاتِهِمْ خَاشِعُونَ﴾")
        return (f"الصلاة القادمة: {prayer_ar}", quote)

    # Gamer-friendly tone enriched with concise reminders & verses
    if stage == "pre_adhan":
        if minutes_left <= 5:
            return (
                f"⏳ قرب أذان {prayer_ar}",
                f"لا تدخل قيم جديد! أذان {prayer_ar} بعد {m_txt} • ﴿إِنَّ الصَّلَاةَ كَانَتْ عَلَى الْمُؤْمِنِينَ كِتَابًا مَّوْقُوتًا﴾",
            )
        return (
            f"🕒 تنبيه قبل {prayer_ar}",
            f"باقي {m_txt} على أذان {prayer_ar} — {quote}",
        )
    if stage == "adhan":
        return (
            f"🕌 أذّن {prayer_ar}!",
            "﴿إِنَّ الصَّلَاةَ كَانَتْ عَلَى الْمُؤْمِنِينَ كِتَابًا مَّوْقُوتًا﴾ — القيم يتعوّض، جهّز نفسك وتوضّأ.",
        )
    if stage == "iqamah_window":
        return (
            f"⏱️ إقامة {prayer_ar}",
            f"باقي {m_txt} على الإقامة • قال ﷺ: «أَحَبُّ الأَعْمَالِ إِلَى اللَّهِ الصَّلَاةُ عَلَى وَقْتِهَا»",
        )
    if stage == "iqamah_urgent":
        return (
            f"⚡ الحق! إقامة {prayer_ar}",
            f"باقي {m_txt} وتقام الصلاة! قال ﷺ: «صَلَاةُ الجَمَاعَةِ تَفْضُلُ صَلَاةَ الفَذِّ بِسَبْعٍ وَعِشْرِينَ دَرَجَةً»",
        )
    if stage == "iqamah_now":
        return (
            f"🤲 أُقيمت صلاة {prayer_ar}",
            "﴿قَدْ أَفْلَحَ الْمُؤْمِنُونَ ۝ الَّذِينَ هُمْ فِي صَلَاتِهِمْ خَاشِعُونَ﴾ — تقبّل الله منّا ومنك!",
        )
    return (f"🕌 {prayer_ar}", quote)
