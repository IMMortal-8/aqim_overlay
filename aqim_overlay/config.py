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


def is_msix_store_package() -> bool:
    """Return True when running inside a packaged MSIX / Microsoft Store container."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes

        length = ctypes.c_uint32(0)
        # ERROR_INSUFFICIENT_BUFFER (122) => running inside MSIX package identity
        # APPMODEL_ERROR_NO_PACKAGE (15700) => normal unpackaged EXE / script
        rc = ctypes.windll.kernel32.GetCurrentPackageFullName(ctypes.byref(length), None)
        return rc == 122 and length.value > 0
    except Exception:
        return False


IS_STORE_PACKAGE = is_msix_store_package()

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

PRAYER_NAMES_EN: Dict[str, str] = {
    "Fajr": "Fajr",
    "Sunrise": "Sunrise",
    "Dhuhr": "Dhuhr",
    "Asr": "Asr",
    "Maghrib": "Maghrib",
    "Isha": "Isha",
}

CALC_METHODS: Dict[str, Dict[str, object]] = {
    "umm_al_qura": {"name_ar": "أم القرى (السعودية)", "name_en": "Umm Al-Qura (Saudi Arabia)", "aladhan_id": 4},
    "mwl": {"name_ar": "رابطة العالم الإسلامي", "name_en": "Muslim World League (MWL)", "aladhan_id": 3},
    "egypt": {"name_ar": "الهيئة المصرية العامة للمساحة", "name_en": "Egyptian General Authority", "aladhan_id": 5},
    "isna": {"name_ar": "الجمعية الإسلامية بأمريكا الشمالية (ISNA)", "name_en": "Islamic Society of North America (ISNA)", "aladhan_id": 2},
    "karachi": {"name_ar": "جامعة العلوم الإسلامية بكراتشي", "name_en": "University of Islamic Sciences, Karachi", "aladhan_id": 1},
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
    tz_name: str = ""


CITIES: List[CityPreset] = [
    # السعودية — المدن الرئيسية والمناطق
    CityPreset("al_ahsa", "الأحساء", "Al-Ahsa", "السعودية", 25.3833, 49.5867, 3.0, "الهفوف المبرز الحسا Hofuf Mubarraz", "Asia/Riyadh"),
    CityPreset("riyadh", "الرياض", "Riyadh", "السعودية", 24.7136, 46.6753, 3.0, "العاصمة", "Asia/Riyadh"),
    CityPreset("makkah", "مكة المكرمة", "Makkah", "السعودية", 21.3891, 39.8579, 3.0, "مكه Mecca", "Asia/Riyadh"),
    CityPreset("madinah", "المدينة المنورة", "Madinah", "السعودية", 24.5247, 39.5692, 3.0, "المدينه Medina", "Asia/Riyadh"),
    CityPreset("jeddah", "جدة", "Jeddah", "السعودية", 21.4858, 39.1925, 3.0, "جده", "Asia/Riyadh"),
    CityPreset("dammam", "الدمام", "Dammam", "السعودية", 26.4207, 50.0888, 3.0, "الشرقية", "Asia/Riyadh"),
    CityPreset("khobar", "الخبر", "Khobar", "السعودية", 26.2172, 50.1971, 3.0, "الظهران الشرقية Dhahran", "Asia/Riyadh"),
    CityPreset("dhahran", "الظهران", "Dhahran", "السعودية", 26.2361, 50.0393, 3.0, "الشرقية", "Asia/Riyadh"),
    CityPreset("jubail", "الجبيل", "Jubail", "السعودية", 27.0174, 49.6225, 3.0, "الشرقية", "Asia/Riyadh"),
    CityPreset("qatif", "القطيف", "Qatif", "السعودية", 26.5196, 50.0115, 3.0, "الشرقية", "Asia/Riyadh"),
    CityPreset("hafr_albatin", "حفر الباطن", "Hafr Al-Batin", "السعودية", 28.4328, 45.9708, 3.0, "الشرقية", "Asia/Riyadh"),
    CityPreset("taif", "الطائف", "Taif", "السعودية", 21.2703, 40.4158, 3.0, "الطايف", "Asia/Riyadh"),
    CityPreset("buraidah", "بريدة", "Buraidah", "السعودية", 26.3260, 43.9750, 3.0, "القصيم Qassim", "Asia/Riyadh"),
    CityPreset("unaizah", "عنيزة", "Unaizah", "السعودية", 26.0840, 43.9935, 3.0, "القصيم Qassim", "Asia/Riyadh"),
    CityPreset("hail", "حائل", "Hail", "السعودية", 27.5114, 41.7208, 3.0, "حايل", "Asia/Riyadh"),
    CityPreset("abha", "أبها", "Abha", "السعودية", 18.2164, 42.5053, 3.0, "عسير Asir", "Asia/Riyadh"),
    CityPreset("khamis_mushait", "خميس مشيط", "Khamis Mushait", "السعودية", 18.3061, 42.7297, 3.0, "عسير", "Asia/Riyadh"),
    CityPreset("tabuk", "تبوك", "Tabuk", "السعودية", 28.3835, 36.5662, 3.0, "الشمال", "Asia/Riyadh"),
    CityPreset("jazan", "جازان", "Jazan", "السعودية", 16.8892, 42.5511, 3.0, "جيزان Jizan", "Asia/Riyadh"),
    CityPreset("najran", "نجران", "Najran", "السعودية", 17.4933, 44.1277, 3.0, "", "Asia/Riyadh"),
    CityPreset("albaha", "الباحة", "Al-Baha", "السعودية", 20.0129, 41.4677, 3.0, "الباحه", "Asia/Riyadh"),
    CityPreset("sakaka", "سكاكا", "Sakaka", "السعودية", 29.9697, 40.2064, 3.0, "الجوف Al-Jouf", "Asia/Riyadh"),
    CityPreset("arar", "عرعر", "Arar", "السعودية", 30.9753, 41.0381, 3.0, "الحدود الشمالية", "Asia/Riyadh"),
    CityPreset("yanbu", "ينبع", "Yanbu", "السعودية", 24.0895, 38.0618, 3.0, "", "Asia/Riyadh"),
    CityPreset("alkharj", "الخرج", "Al-Kharj", "السعودية", 24.1556, 47.3120, 3.0, "", "Asia/Riyadh"),
    # الخليج والعالم العربي
    CityPreset("dubai", "دبي", "Dubai", "الإمارات", 25.2048, 55.2708, 4.0, "الامارات UAE", "Asia/Dubai"),
    CityPreset("abudhabi", "أبوظبي", "Abu Dhabi", "الإمارات", 24.4539, 54.3773, 4.0, "الامارات UAE", "Asia/Dubai"),
    CityPreset("sharjah", "الشارقة", "Sharjah", "الإمارات", 25.3463, 55.4209, 4.0, "الامارات", "Asia/Dubai"),
    CityPreset("kuwait", "الكويت", "Kuwait City", "الكويت", 29.3759, 47.9774, 3.0, "", "Asia/Kuwait"),
    CityPreset("doha", "الدوحة", "Doha", "قطر", 25.2854, 51.5310, 3.0, "الدوحه Qatar", "Asia/Qatar"),
    CityPreset("manama", "المنامة", "Manama", "البحرين", 26.2285, 50.5860, 3.0, "المنامه Bahrain", "Asia/Bahrain"),
    CityPreset("muscat", "مسقط", "Muscat", "عُمان", 23.5880, 58.3829, 4.0, "عمان Oman", "Asia/Muscat"),
    CityPreset("cairo", "القاهرة", "Cairo", "مصر", 30.0444, 31.2357, 2.0, "القاهره Egypt", "Africa/Cairo"),
    CityPreset("alexandria", "الإسكندرية", "Alexandria", "مصر", 31.2001, 29.9187, 2.0, "الاسكندرية", "Africa/Cairo"),
    CityPreset("amman", "عمّان", "Amman", "الأردن", 31.9454, 35.9284, 3.0, "عمان الاردن Jordan", "Asia/Amman"),
    CityPreset("baghdad", "بغداد", "Baghdad", "العراق", 33.3152, 44.3661, 3.0, "Iraq", "Asia/Baghdad"),
    CityPreset("beirut", "بيروت", "Beirut", "لبنان", 33.8938, 35.5018, 2.0, "Lebanon", "Asia/Beirut"),
    CityPreset("rabat", "الرباط", "Rabat", "المغرب", 34.0209, -6.8416, 1.0, "Morocco", "Africa/Casablanca"),
    CityPreset("tunis", "تونس", "Tunis", "تونس", 36.8065, 10.1815, 1.0, "Tunisia", "Africa/Tunis"),
    # أمريكا وكندا — جميع المناطق الزمنية الست مع دعم التوقيت الصيفي التلقائي (DST)
    CityPreset("us_nyc", "نيويورك", "New York, NY", "أمريكا", 40.7128, -74.0060, -5.0, "USA America NY Eastern أمريكا", "America/New_York"),
    CityPreset("us_dc", "واشنطن", "Washington, DC", "أمريكا", 38.9072, -77.0369, -5.0, "USA DC Virginia Maryland أمريكا", "America/New_York"),
    CityPreset("us_boston", "بوسطن", "Boston, MA", "أمريكا", 42.3601, -71.0589, -5.0, "USA Massachusetts أمريكا", "America/New_York"),
    CityPreset("us_miami", "ميامي", "Miami, FL", "أمريكا", 25.7617, -80.1918, -5.0, "USA Florida Orlando Tampa فلوريدا أمريكا", "America/New_York"),
    CityPreset("us_atlanta", "أتلانتا", "Atlanta, GA", "أمريكا", 33.7490, -84.3880, -5.0, "USA Georgia أمريكا", "America/New_York"),
    CityPreset("us_detroit", "ديترويت / ديربورن", "Detroit / Dearborn, MI", "أمريكا", 42.3314, -83.0458, -5.0, "USA Michigan Dearborn Ann Arbor ميشيغان أمريكا", "America/Detroit"),
    CityPreset("us_columbus", "كولومبوس", "Columbus, OH", "أمريكا", 39.9612, -82.9988, -5.0, "USA Ohio أوهايو أمريكا", "America/New_York"),
    CityPreset("us_chicago", "شيكاغو", "Chicago, IL", "أمريكا", 41.8781, -87.6298, -6.0, "USA Illinois Central أمريكا", "America/Chicago"),
    CityPreset("us_houston", "هيوستن", "Houston, TX", "أمريكا", 29.7604, -95.3698, -6.0, "USA Texas تكساس أمريكا", "America/Chicago"),
    CityPreset("us_dallas", "دالاس", "Dallas, TX", "أمريكا", 32.7767, -96.7970, -6.0, "USA Texas Plano تكساس أمريكا", "America/Chicago"),
    CityPreset("us_austin", "أوستن", "Austin, TX", "أمريكا", 30.2672, -97.7431, -6.0, "USA Texas تكساس أمريكا", "America/Chicago"),
    CityPreset("us_minneapolis", "مينيابوليس", "Minneapolis, MN", "أمريكا", 44.9778, -93.2650, -6.0, "USA Minnesota مينيسوتا أمريكا", "America/Chicago"),
    CityPreset("us_denver", "دنفر", "Denver, CO", "أمريكا", 39.7392, -104.9903, -7.0, "USA Colorado Mountain كولورادو أمريكا", "America/Denver"),
    CityPreset("us_phoenix", "فينيكس", "Phoenix, AZ", "أمريكا", 33.4484, -112.0740, -7.0, "USA Arizona Tempe أريزونا أمريكا", "America/Phoenix"),
    CityPreset("us_lasvegas", "لاس فيغاس", "Las Vegas, NV", "أمريكا", 36.1699, -115.1398, -8.0, "USA Nevada نيفادا أمريكا", "America/Los_Angeles"),
    CityPreset("us_la", "لوس أنجلوس", "Los Angeles, CA", "أمريكا", 34.0522, -118.2437, -8.0, "USA California Pacific كاليفورنيا أمريكا", "America/Los_Angeles"),
    CityPreset("us_sandiego", "سان دييغو", "San Diego, CA", "أمريكا", 32.7157, -117.1611, -8.0, "USA California كاليفورنيا أمريكا", "America/Los_Angeles"),
    CityPreset("us_sf", "سان فرانسيسكو", "San Francisco, CA", "أمريكا", 37.7749, -122.4194, -8.0, "USA California Bay Area كاليفورنيا أمريكا", "America/Los_Angeles"),
    CityPreset("us_seattle", "سياتل", "Seattle, WA", "أمريكا", 47.6062, -122.3321, -8.0, "USA Washington State سياتل أمريكا", "America/Los_Angeles"),
    CityPreset("us_anchorage", "أنكوريج (ألاسكا)", "Anchorage, AK", "أمريكا", 61.2181, -149.9003, -9.0, "USA Alaska ألاسكا أمريكا", "America/Anchorage"),
    CityPreset("us_honolulu", "هونولولو (هاواي)", "Honolulu, HI", "أمريكا", 21.3069, -157.8583, -10.0, "USA Hawaii هاواي أمريكا", "Pacific/Honolulu"),
    CityPreset("ca_toronto", "تورونتو", "Toronto, ON", "كندا", 43.6532, -79.3832, -5.0, "Canada كندا", "America/Toronto"),
    CityPreset("ca_vancouver", "فانكوفر", "Vancouver, BC", "كندا", 49.2827, -123.1207, -8.0, "Canada كندا", "America/Vancouver"),
    # أوروبا والعالم
    CityPreset("uk_london", "لندن", "London", "بريطانيا", 51.5072, -0.1276, 0.0, "UK Britain England أوروبا", "Europe/London"),
    CityPreset("uk_manchester", "مانشستر", "Manchester", "بريطانيا", 53.4808, -2.2426, 0.0, "UK Britain أوروبا", "Europe/London"),
    CityPreset("fr_paris", "باريس", "Paris", "فرنسا", 48.8566, 2.3522, 1.0, "France أوروبا", "Europe/Paris"),
    CityPreset("de_berlin", "برلين", "Berlin", "ألمانيا", 52.5200, 13.4050, 1.0, "Germany أوروبا", "Europe/Berlin"),
    CityPreset("tr_istanbul", "إسطنبول", "Istanbul", "تركيا", 41.0082, 28.9784, 3.0, "Turkey تركيا", "Europe/Istanbul"),
    CityPreset("my_kl", "كوالالمبور", "Kuala Lumpur", "ماليزيا", 3.1390, 101.6869, 8.0, "Malaysia ماليزيا", "Asia/Kuala_Lumpur"),
    CityPreset("au_sydney", "سيدني", "Sydney", "أستراليا", -33.8688, 151.2093, 10.0, "Australia أستراليا", "Australia/Sydney"),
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
    custom_tz_name: str = ""
    calc_method: str = "umm_al_qura"
    asr_madhab: str = "shafi"  # "shafi" (Jumhoor, 1x shadow) | "hanafi" (2x shadow)
    hijri_adjustment: int = 0  # -2 .. +2 days
    time_format: str = "12h"  # "12h" | "24h"
    friday_early_minutes: int = 30  # Early Jumu'ah reminder on Fridays (0 = off)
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
    card_style: str = "classic"  # "classic" | "ring_badge" | "cyber_hud" | "banner_slim" | "dynamic_island"
    pill_style: str = "capsule"  # "capsule" | "compact_orb" | "hud_bar" | "floating_text" | "dynamic_island"
    message_tone: str = "faith"  # "faith" | "gamer" | "classic"
    show_quran_hadith: bool = True
    monitor_index: int = -1  # -1 = primary/auto, 0..N = specific monitor
    fallback_to_secondary_monitor: bool = True
    windows_notification_on_fullscreen: bool = True

    # Audio, UI & startup
    sound_enabled: bool = True
    sound_volume: int = 80  # 10 .. 100
    sound_profile: str = "soft"  # "soft" | "crystal" | "deep"
    discord_rpc_enabled: bool = True
    start_minimized: bool = False
    startup_with_windows: bool = False
    ui_theme: str = "dark"  # "dark" | "light" | "system"
    ui_skin: str = "emerald"  # "emerald" | "royal_gold" | "cyber_purple"
    ui_layout: str = "classic"  # "classic" | "mihrab" | "hud_command" | "liquid_glass"
    ui_language: str = "ar"  # "ar" | "en"
    hotkey_toggle: str = "Ctrl+Alt+P"
    hotkey_dismiss: str = "Ctrl+Alt+S"
    onboarding_completed: bool = False
    last_seen_version: str = ""

    # Remote updates
    auto_check_updates: bool = True
    update_manifest_url: str = DEFAULT_UPDATE_URL

    def active_location(self) -> tuple[float, float, float, str]:
        if self.use_custom_coords:
            fallback = "Custom Location" if self.ui_language == "en" else "موقع مخصص"
            label = (self.custom_city_name or "").strip() or fallback
            return (
                float(self.custom_lat),
                float(self.custom_lon),
                float(self.custom_tz_offset),
                label,
            )
        city = CITY_MAP.get(self.city_key, CITY_MAP["riyadh"])
        display_name = city.city_en if self.ui_language == "en" else city.name_ar
        return city.lat, city.lon, city.tz_offset, display_name

    def active_tz_name(self) -> str:
        if self.use_custom_coords:
            return (self.custom_tz_name or "").strip()
        city = CITY_MAP.get(self.city_key, CITY_MAP["riyadh"])
        return city.tz_name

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
        if data.get("ui_language") not in ("ar", "en"):
            data["ui_language"] = "ar"
        if data.get("card_style") not in ("classic", "ring_badge", "cyber_hud", "banner_slim", "dynamic_island"):
            data["card_style"] = "classic"
        if data.get("pill_style") not in ("capsule", "compact_orb", "hud_bar", "floating_text", "dynamic_island"):
            data["pill_style"] = "capsule"
        if data.get("asr_madhab") not in ("shafi", "hanafi"):
            data["asr_madhab"] = "shafi"
        if data.get("time_format") not in ("12h", "24h"):
            data["time_format"] = "12h"
        if data.get("sound_profile") not in ("soft", "crystal", "deep"):
            data["sound_profile"] = "soft"
        data["hijri_adjustment"] = max(-2, min(2, int(data.get("hijri_adjustment", 0))))
        data["friday_early_minutes"] = max(0, min(90, int(data.get("friday_early_minutes", 30))))
        data["sound_volume"] = max(10, min(100, int(data.get("sound_volume", 80))))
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


# Curated authentic Hadiths & Quranic verses with verified sources for Dynamic Island
DYNAMIC_ISLAND_HADITHS_AR: Dict[str, List[tuple[str, str]]] = {
    "pre_adhan": [
        ("قال ﷺ: «أَحَبُّ الأَعْمَالِ إِلَى اللَّهِ الصَّلَاةُ عَلَى وَقْتِهَا»", "متفق عليه"),
        ("﴿حَافِظُوا عَلَى الصَّلَوَاتِ وَالصَّلَاةِ الْوُسْطَىٰ وَقُومُوا لِلَّهِ قَانِتِينَ﴾", "سورة البقرة : ٢٣٨"),
        ("قال ﷺ: «مَنْ تَوَضَّأَ لِلصَّلَاةِ فَأَسْبَغَ الوُضُوءَ ثُمَّ مَشَى إِلَى الصَّلَاةِ المَكْتُوبَةِ غَفَرَ اللَّهُ لَهُ ذَنْبَهُ»", "رواه مسلم"),
    ],
    "adhan": [
        ("قال ﷺ: «أَرِحْنَا بِهَا يَا بِلَالُ» — قُم إلى راحتك وطمأنينتك", "رواه أبو داود"),
        ("﴿إِنَّ الصَّلَاةَ كَانَتْ عَلَى الْمُؤْمِنِينَ كِتَابًا مَّوْقُوتًا﴾", "سورة النساء : ١٠٣"),
        ("قال ﷺ: «أَحَبُّ الأَعْمَالِ إِلَى اللَّهِ الصَّلَاةُ عَلَى وَقْتِهَا»", "متفق عليه"),
        ("قال ﷺ: «الصَّلَاةُ نُورٌ»", "رواه مسلم"),
    ],
    "iqamah_window": [
        ("قال ﷺ: «صَلَاةُ الجَمَاعَةِ تَفْضُلُ صَلَاةَ الفَذِّ بِسَبْعٍ وَعِشْرِينَ دَرَجَةً»", "متفق عليه"),
        ("قال ﷺ: «أَوَّلُ مَا يُحَاسَبُ بِهِ العَبْدُ يَوْمَ القِيَامَةِ الصَّلَاةُ»", "صحيح الجامع"),
        ("﴿وَأَقِيمُوا الصَّلَاةَ وَآتُوا الزَّكَاةَ وَارْكَعُوا مَعَ الرَّاكِعِينَ﴾", "سورة البقرة : ٤٣"),
    ],
    "iqamah_urgent": [
        ("قال ﷺ: «صَلَاةُ الجَمَاعَةِ تَفْضُلُ صَلَاةَ الفَذِّ بِسَبْعٍ وَعِشْرِينَ دَرَجَةً»", "متفق عليه"),
        ("قال ﷺ: «لَوْ يَعْلَمُ النَّاسُ مَا فِي النِّدَاءِ وَالصَّفِّ الأَوَّلِ لَاسْتَهَمُوا عَلَيْهِ»", "متفق عليه"),
        ("قال ﷺ: «أَحَبُّ الأَعْمَالِ إِلَى اللَّهِ الصَّلَاةُ عَلَى وَقْتِهَا»", "متفق عليه"),
    ],
    "iqamah_now": [
        ("﴿قَدْ أَفْلَحَ الْمُؤْمِنُونَ ۝ الَّذِينَ هُمْ فِي صَلَاتِهِمْ خَاشِعُونَ﴾", "سورة المؤمنون : ١-٢"),
        ("قال ﷺ: «أَقْرَبُ مَا يَكُونُ العَبْدُ مِنْ رَبِّهِ وَهُوَ سَاجِدٌ»", "رواه مسلم"),
    ],
    "idle": [
        ("قال ﷺ: «أَحَبُّ الأَعْمَالِ إِلَى اللَّهِ الصَّلَاةُ عَلَى وَقْتِهَا»", "متفق عليه"),
        ("قال ﷺ: «مَنْ صَلَّى البَرْدَيْنِ دَخَلَ الجَنَّةَ»", "متفق عليه"),
        ("﴿إِنَّ الصَّلَاةَ كَانَتْ عَلَى الْمُؤْمِنِينَ كِتَابًا مَّوْقُوتًا﴾", "سورة النساء : ١٠٣"),
    ],
}

DYNAMIC_ISLAND_HADITHS_EN: Dict[str, List[tuple[str, str]]] = {
    "pre_adhan": [
        ('Prophet ﷺ: "The most beloved deed to Allah is prayer performed on time."', "Bukhari & Muslim"),
        ('"Maintain with care the obligatory prayers and the middle prayer."', "Quran 2:238"),
    ],
    "adhan": [
        ('Prophet ﷺ: "O Bilal, call to prayer and give us comfort by it."', "Abu Dawud"),
        ('"Indeed, prayer has been decreed upon the believers at specified times."', "Quran 4:103"),
        ('Prophet ﷺ: "Prayer is light."', "Sahih Muslim"),
    ],
    "iqamah_window": [
        ('Prophet ﷺ: "Prayer in congregation is twenty-seven degrees superior to praying alone."', "Bukhari & Muslim"),
        ('Prophet ﷺ: "The first matter a servant will be asked about on the Day of Judgment is prayer."', "Authentic"),
    ],
    "iqamah_urgent": [
        ('Prophet ﷺ: "Prayer in congregation is twenty-seven degrees superior to praying alone."', "Bukhari & Muslim"),
        ('Prophet ﷺ: "The most beloved deed to Allah is prayer performed on time."', "Bukhari & Muslim"),
    ],
    "iqamah_now": [
        ('"Certainly will the believers have succeeded: those who are humble in their prayer."', "Quran 23:1-2"),
        ('Prophet ﷺ: "The closest a servant comes to his Lord is while prostrating."', "Sahih Muslim"),
    ],
    "idle": [
        ('Prophet ﷺ: "The most beloved deed to Allah is prayer performed on time."', "Bukhari & Muslim"),
        ('Prophet ﷺ: "Whoever prays the two cool prayers (Fajr & Asr) will enter Paradise."', "Bukhari & Muslim"),
    ],
}


def pick_hadith_with_source(stage: str, prayer_name: str, lang: str = "ar") -> tuple[str, str]:
    """Return (authentic_quote, source_reference) tailored to prayer & stage."""
    if lang == "en":
        if prayer_name == "Jumu'ah":
            return (
                "Blessed Friday — remember early arrival, Surah Al-Kahf, and Salawat upon the Prophet ﷺ.",
                "Sunnah of Jumu'ah",
            )
        if prayer_name in ("Fajr", "Asr") and stage in ("pre_adhan", "idle"):
            return (
                'Prophet ﷺ: "Whoever prays the two cool prayers (Fajr & Asr) will enter Paradise."',
                "Bukhari & Muslim",
            )
        pool = DYNAMIC_ISLAND_HADITHS_EN.get(stage) or DYNAMIC_ISLAND_HADITHS_EN["idle"]
        idx = sum(ord(ch) for ch in prayer_name) % len(pool)
        return pool[idx]

    if prayer_name == "الجمعة":
        return (
            "يوم الجمعة — لا تنسَ التبكير وقراءة سورة الكهف والإكثار من الصلاة على النبي ﷺ",
            "سنن الجمعة",
        )
    if prayer_name in ("الفجر", "العصر") and stage in ("pre_adhan", "idle"):
        return ("قال ﷺ: «مَنْ صَلَّى البَرْدَيْنِ دَخَلَ الجَنَّةَ»", "متفق عليه")
    pool = DYNAMIC_ISLAND_HADITHS_AR.get(stage) or DYNAMIC_ISLAND_HADITHS_AR["idle"]
    idx = sum(ord(ch) for ch in prayer_name) % len(pool)
    return pool[idx]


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
    # Special authentic Hadith for Jumu'ah (Friday)
    if prayer_ar == "الجمعة":
        return "يوم الجمعة — لا تنسَ التبكير وقراءة سورة الكهف والصلاة على النبي ﷺ"
    # Special authentic Hadith for Fajr & Asr (البردين)
    if prayer_ar in ("الفجر", "العصر") and stage in ("pre_adhan", "idle"):
        return "قال ﷺ: «مَنْ صَلَّى البَرْدَيْنِ دَخَلَ الجَنَّةَ»"
    quotes = PRAYER_REMINDERS_QUOTES.get(stage) or PRAYER_REMINDERS_QUOTES["idle"]
    idx = sum(ord(ch) for ch in prayer_ar) % len(quotes)
    return quotes[idx]


PRAYER_REMINDERS_QUOTES_EN: Dict[str, List[str]] = {
    "pre_adhan": [
        '"Indeed, prayer has been decreed upon the believers at specified times." (Quran 4:103)',
        '"Maintain with care the obligatory prayers and the middle prayer." (Quran 2:238)',
        'Prophet ﷺ: "The most beloved deed to Allah is prayer performed on time."',
    ],
    "adhan": [
        '"Indeed, prayer has been decreed upon the believers at specified times." (Quran 4:103)',
        'Prophet ﷺ: "O Bilal, call to prayer and give us comfort by it."',
        '"Establish prayer. Indeed, prayer prohibits immorality and wrongdoing." (Quran 29:45)',
    ],
    "iqamah_window": [
        'Prophet ﷺ: "Prayer in congregation is twenty-seven degrees superior to praying alone."',
        'Prophet ﷺ: "The most beloved deed to Allah is prayer performed on time."',
    ],
    "iqamah_urgent": [
        'Prophet ﷺ: "Prayer in congregation is twenty-seven degrees superior to praying alone."',
        'Prophet ﷺ: "The most beloved deed to Allah is prayer performed on time."',
    ],
    "iqamah_now": [
        '"Certainly will the believers have succeeded: those who are humble in their prayer." (Quran 23:1-2)',
        'Prophet ﷺ: "The closest a servant comes to his Lord is while prostrating."',
    ],
    "idle": [
        '"Indeed, prayer has been decreed upon the believers at specified times." (Quran 4:103)',
        'Prophet ﷺ: "The most beloved deed to Allah is prayer performed on time."',
        'Prophet ﷺ: "Whoever prays the two cool prayers (Fajr & Asr) will enter Paradise."',
    ],
}


def _pick_quote_en(stage: str, prayer_en: str) -> str:
    if prayer_en == "Jumu'ah":
        return "Blessed Friday — remember early arrival, Surah Al-Kahf, and Salawat upon the Prophet ﷺ."
    if prayer_en in ("Fajr", "Asr") and stage in ("pre_adhan", "idle"):
        return 'Prophet ﷺ: "Whoever prays the two cool prayers (Fajr & Asr) will enter Paradise."'
    quotes = PRAYER_REMINDERS_QUOTES_EN.get(stage) or PRAYER_REMINDERS_QUOTES_EN["idle"]
    idx = sum(ord(ch) for ch in prayer_en) % len(quotes)
    return quotes[idx]


def format_alert_message(
    stage: str,
    prayer_ar: str,
    minutes_left: int = 0,
    tone: str = "faith",
    lang: str = "ar",
) -> tuple[str, str]:
    """Return (badge_title, body_message) in Arabic or English for the given reminder stage."""
    if lang == "en":
        mins = max(1, minutes_left)
        m_txt = "1 min" if mins == 1 else f"{mins} mins"
        quote = _pick_quote_en(stage, prayer_ar)

        if tone == "faith":
            if stage == "pre_adhan":
                return (f"🕌 {prayer_ar} Adhan soon ({m_txt})", quote)
            if stage == "adhan":
                return (f"🕌 Time for {prayer_ar} Adhan", PRAYER_REMINDERS_QUOTES_EN["adhan"][0])
            if stage == "iqamah_window":
                return (f"⏱️ {prayer_ar} Iqamah in {m_txt}", quote)
            if stage == "iqamah_urgent":
                return (f"⚡ {prayer_ar} Iqamah ({m_txt})", PRAYER_REMINDERS_QUOTES_EN["iqamah_urgent"][0])
            if stage == "iqamah_now":
                return (f"🤲 {prayer_ar} Prayer Started", PRAYER_REMINDERS_QUOTES_EN["iqamah_now"][0])
            return (f"🕌 Next Prayer: {prayer_ar}", quote)

        if tone == "classic":
            if stage == "pre_adhan":
                return (f"{prayer_ar} Adhan Approaching", f"{m_txt} until {prayer_ar} Adhan • {quote}")
            if stage == "adhan":
                return (f"{prayer_ar} Adhan Now", PRAYER_REMINDERS_QUOTES_EN["adhan"][0])
            if stage == "iqamah_urgent":
                return (f"{prayer_ar} Iqamah", f"{m_txt} remaining • {PRAYER_REMINDERS_QUOTES_EN['iqamah_urgent'][1]}")
            if stage == "iqamah_window":
                return (f"Waiting for {prayer_ar} Iqamah", f"{m_txt} left until {prayer_ar} Iqamah.")
            if stage == "iqamah_now":
                return (f"{prayer_ar} Iqamah Now", PRAYER_REMINDERS_QUOTES_EN["iqamah_now"][0])
            return (f"Next Prayer: {prayer_ar}", quote)

        # Gamer-friendly English tone
        if stage == "pre_adhan":
            if minutes_left <= 5:
                return (
                    f"⏳ {prayer_ar} Adhan in {m_txt}",
                    f"Don't queue a new match! {prayer_ar} Adhan in {m_txt}.",
                )
            return (f"🕒 {prayer_ar} Reminder", f"{m_txt} until {prayer_ar} Adhan — {quote}")
        if stage == "adhan":
            return (f"🕌 {prayer_ar} Adhan!", "Matches can wait — time to make Wudu and prepare for prayer.")
        if stage == "iqamah_window":
            return (f"⏱️ {prayer_ar} Iqamah", f"{m_txt} left until Iqamah • {quote}")
        if stage == "iqamah_urgent":
            return (f"⚡ Hurry! {prayer_ar} Iqamah", f"{m_txt} left until prayer starts! Catch the congregation.")
        if stage == "iqamah_now":
            return (f"🤲 {prayer_ar} Prayer Started", "May Allah accept your prayer!")
        return (f"🕌 {prayer_ar}", quote)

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
