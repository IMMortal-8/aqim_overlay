"""Prayer times calculation (offline astronomical + optional Aladhan API) and alert state machine."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

import requests

from aqim_overlay.config import (
    CACHE_PATH,
    CALC_METHODS,
    PRAYER_KEYS,
    PRAYER_NAMES_AR,
    PRAYER_NAMES_EN,
    AppConfig,
    find_nearest_city,
    format_alert_message,
)

# Method angles: (fajr_angle, isha_angle_or_None, isha_minutes_after_maghrib)
_METHOD_PARAMS: Dict[str, Tuple[float, Optional[float], int]] = {
    "umm_al_qura": (18.5, None, 90),
    "mwl": (18.0, 17.0, 0),
    "isna": (15.0, 15.0, 0),
    "egypt": (19.5, 17.5, 0),
    "karachi": (18.0, 18.0, 0),
}


def _dtr(deg: float) -> float:
    return math.radians(deg)


def _rtd(rad: float) -> float:
    return math.degrees(rad)


def _fix_angle(a: float) -> float:
    return a - 360.0 * math.floor(a / 360.0)


def _fix_hour(h: float) -> float:
    return h - 24.0 * math.floor(h / 24.0)


def _julian_day(d: date) -> float:
    year = d.year
    month = d.month
    day = d.day
    if month <= 2:
        year -= 1
        month += 12
    a = math.floor(year / 100.0)
    b = 2 - a + math.floor(a / 4.0)
    return (
        math.floor(365.25 * (year + 4716))
        + math.floor(30.6001 * (month + 1))
        + day
        + b
        - 1524.5
    )


def _sun_position(jd: float) -> Tuple[float, float]:
    """Return (declination_deg, equation_of_time_hours)."""
    d = jd - 2451545.0
    g = _fix_angle(357.529 + 0.98560028 * d)
    q = _fix_angle(280.459 + 0.98564736 * d)
    l = _fix_angle(q + 1.915 * math.sin(_dtr(g)) + 0.020 * math.sin(_dtr(2.0 * g)))
    e = 23.439 - 0.00000036 * d
    ra = _rtd(math.atan2(math.cos(_dtr(e)) * math.sin(_dtr(l)), math.cos(_dtr(l)))) / 15.0
    ra = _fix_hour(ra)
    decl = _rtd(math.asin(math.sin(_dtr(e)) * math.sin(_dtr(l))))
    eqt = q / 15.0 - ra
    return decl, eqt


def _hours_to_datetime(target_date: date, hours: float) -> datetime:
    total_seconds = round(hours * 3600)
    base = datetime(target_date.year, target_date.month, target_date.day, 0, 0, 0)
    return base + timedelta(seconds=total_seconds)


def calculate_prayer_times(
    target_date: date,
    lat: float,
    lon: float,
    tz_offset: float,
    method: str = "umm_al_qura",
    asr_madhab: str = "shafi",
) -> Dict[str, datetime]:
    """Calculate prayer times offline using standard astronomical formulas."""
    fajr_angle, isha_angle, isha_offset_min = _METHOD_PARAMS.get(
        method, _METHOD_PARAMS["umm_al_qura"]
    )
    asr_factor = 2.0 if asr_madhab == "hanafi" else 1.0
    jd = _julian_day(target_date) - lon / (15.0 * 24.0)

    def _sun_angle_time(angle_deg: float, time_hours: float, ccw: bool) -> float:
        decl, _ = _sun_position(jd + time_hours / 24.0)
        noon = _mid_day(time_hours)
        num = -math.sin(_dtr(angle_deg)) - math.sin(_dtr(decl)) * math.sin(_dtr(lat))
        den = math.cos(_dtr(decl)) * math.cos(_dtr(lat))
        cos_t = max(-1.0, min(1.0, num / den))
        t = _rtd(math.acos(cos_t)) / 15.0
        return noon + (-t if ccw else t)

    def _mid_day(time_hours: float) -> float:
        _, eqt = _sun_position(jd + time_hours / 24.0)
        return _fix_hour(12.0 - eqt)

    def _asr_time(factor: float, time_hours: float) -> float:
        decl, _ = _sun_position(jd + time_hours / 24.0)
        angle = -_rtd(math.atan(1.0 / (factor + math.tan(abs(_dtr(lat - decl))))))
        return _sun_angle_time(angle, time_hours, ccw=False)

    # Iterative refinement (2 passes for solar noon & sun position accuracy)
    times = {
        "Fajr": 5.0,
        "Sunrise": 6.0,
        "Dhuhr": 12.0,
        "Asr": 15.0,
        "Maghrib": 18.0,
        "Isha": 19.5,
    }
    for _ in range(2):
        fajr_h = _sun_angle_time(fajr_angle, times["Fajr"], ccw=True)
        sunrise_h = _sun_angle_time(0.833, times["Sunrise"], ccw=True)
        dhuhr_h = _mid_day(times["Dhuhr"])
        asr_h = _asr_time(asr_factor, times["Asr"])
        maghrib_h = _sun_angle_time(0.833, times["Maghrib"], ccw=False)
        if isha_angle is not None:
            isha_h = _sun_angle_time(isha_angle, times["Isha"], ccw=False)
        else:
            isha_h = maghrib_h + (isha_offset_min / 60.0)
        times = {
            "Fajr": fajr_h,
            "Sunrise": sunrise_h,
            "Dhuhr": dhuhr_h,
            "Asr": asr_h,
            "Maghrib": maghrib_h,
            "Isha": isha_h,
        }

    # Shift from solar time to local timezone
    tz_shift = tz_offset - lon / 15.0
    result: Dict[str, datetime] = {}
    for name, solar_h in times.items():
        local_h = solar_h + tz_shift
        result[name] = _hours_to_datetime(target_date, local_h)

    # Umm al-Qura uses 120 minutes during Ramadan? No fixed detection; keep standard 90 min.
    return result


def _load_cache(cache_path: Path = CACHE_PATH) -> Dict[str, dict]:
    if not cache_path.exists():
        return {}
    try:
        return json.loads(cache_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _save_cache(cache: Dict[str, dict], cache_path: Path = CACHE_PATH) -> None:
    try:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(
            json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    except OSError:
        pass


_US_CA_DST_ZONES = {
    "America/New_York": -5.0,
    "America/Detroit": -5.0,
    "America/Toronto": -5.0,
    "America/Chicago": -6.0,
    "America/Denver": -7.0,
    "America/Los_Angeles": -8.0,
    "America/Vancouver": -8.0,
    "America/Anchorage": -9.0,
}

_US_NO_DST_ZONES = {
    "America/Phoenix": -7.0,
    "Pacific/Honolulu": -10.0,
}

_EU_DST_ZONES = {
    "Europe/London": 0.0,
    "Europe/Paris": 1.0,
    "Europe/Berlin": 1.0,
}


def _nth_sunday(year: int, month: int, n: int) -> date:
    first = date(year, month, 1)
    days_until_sun = (6 - first.weekday()) % 7
    return first + timedelta(days=days_until_sun + 7 * (n - 1))


def _last_sunday(year: int, month: int) -> date:
    if month == 12:
        nxt = date(year + 1, 1, 1)
    else:
        nxt = date(year, month + 1, 1)
    last_day = nxt - timedelta(days=1)
    days_since_sun = (last_day.weekday() + 1) % 7
    return last_day - timedelta(days=days_since_sun)


def resolve_tz_offset(target_date: date, tz_name: str, fallback_offset: float) -> float:
    """Resolve exact UTC offset (in hours) for target_date including Daylight Saving Time."""
    tz = (tz_name or "").strip()
    if tz:
        try:
            zi = ZoneInfo(tz)
            dt_noon = datetime(target_date.year, target_date.month, target_date.day, 12, 0, tzinfo=zi)
            off = dt_noon.utcoffset()
            if off is not None:
                return off.total_seconds() / 3600.0
        except Exception:
            pass

        # Pure-Python DST fallback when tzdata is not installed on Windows
        if tz in _US_NO_DST_ZONES:
            return _US_NO_DST_ZONES[tz]
        if tz in _US_CA_DST_ZONES:
            dst_start = _nth_sunday(target_date.year, 3, 2)
            dst_end = _nth_sunday(target_date.year, 11, 1)
            base = _US_CA_DST_ZONES[tz]
            return base + 1.0 if (dst_start <= target_date < dst_end) else base
        if tz in _EU_DST_ZONES:
            dst_start = _last_sunday(target_date.year, 3)
            dst_end = _last_sunday(target_date.year, 10)
            base = _EU_DST_ZONES[tz]
            return base + 1.0 if (dst_start <= target_date < dst_end) else base

    return float(fallback_offset)


def fetch_aladhan_times(
    target_date: date,
    lat: float,
    lon: float,
    method: str = "umm_al_qura",
    cache_path: Path = CACHE_PATH,
    timeout: float = 5.0,
    tz_name: str = "",
    asr_madhab: str = "shafi",
) -> Optional[Dict[str, datetime]]:
    """Fetch prayer times from Aladhan API with daily cache; return None on failure."""
    school = 1 if asr_madhab == "hanafi" else 0
    cache_key = f"{target_date.isoformat()}|{lat:.4f}|{lon:.4f}|{method}|{tz_name}|s{school}"
    cache = _load_cache(cache_path)
    if cache_key in cache:
        return _parse_timings_dict(target_date, cache[cache_key])

    method_id = CALC_METHODS.get(method, CALC_METHODS["umm_al_qura"])["aladhan_id"]
    url = f"https://api.aladhan.com/v1/timings/{target_date.strftime('%d-%m-%Y')}"
    params: Dict[str, object] = {
        "latitude": lat,
        "longitude": lon,
        "method": method_id,
        "school": school,
    }
    if tz_name:
        params["timezonestring"] = tz_name
    try:
        resp = requests.get(
            url,
            params=params,
            timeout=timeout,
        )
        resp.raise_for_status()
        payload = resp.json()
        timings = payload["data"]["timings"]
        needed = {
            k: timings[k].split(" ")[0]
            for k in ("Fajr", "Sunrise", "Dhuhr", "Asr", "Maghrib", "Isha")
        }
        # Keep only recent entries in cache
        if len(cache) > 14:
            cache = {cache_key: needed}
        else:
            cache[cache_key] = needed
        _save_cache(cache, cache_path)
        return _parse_timings_dict(target_date, needed)
    except Exception:
        return None


def _parse_timings_dict(target_date: date, timings: Dict[str, str]) -> Dict[str, datetime]:
    out: Dict[str, datetime] = {}
    for key, hhmm in timings.items():
        parts = hhmm.strip().split(":")
        h, m = int(parts[0]), int(parts[1])
        out[key] = datetime(target_date.year, target_date.month, target_date.day, h, m, 0)
    return out


def detect_location_by_ip(timeout: float = 5.0) -> dict:
    """Detect approximate city, coordinates & timezone via network IP (multi-provider fallback)."""
    headers = {"User-Agent": "AqimOverlay/2.4"}
    lat: Optional[float] = None
    lon: Optional[float] = None
    city_name = ""
    region_name = ""
    country_code = ""
    tz_name = ""
    tz_hours = 3.0

    # Provider 1: ipwho.is (HTTPS, reliable, no Cloudflare block)
    try:
        resp = requests.get("https://ipwho.is/", headers=headers, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
        if data.get("success"):
            lat = float(data["latitude"])
            lon = float(data["longitude"])
            city_name = str(data.get("city") or "").strip()
            region_name = str(data.get("region") or "").strip()
            country_code = str(data.get("country_code") or "").upper()
            tz_obj = data.get("timezone") or {}
            tz_name = str(tz_obj.get("id") or "").strip()
            if tz_obj.get("offset") is not None:
                tz_hours = float(tz_obj["offset"]) / 3600.0
    except Exception:
        lat = None

    # Provider 2: ip-api.com fallback
    if lat is None or lon is None:
        try:
            resp = requests.get(
                "http://ip-api.com/json/",
                params={"fields": "status,city,regionName,countryCode,lat,lon,timezone,offset"},
                headers=headers,
                timeout=timeout,
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("status") == "success":
                lat = float(data["lat"])
                lon = float(data["lon"])
                city_name = str(data.get("city") or "").strip()
                region_name = str(data.get("regionName") or "").strip()
                country_code = str(data.get("countryCode") or "").upper()
                tz_name = str(data.get("timezone") or "").strip()
                if data.get("offset") is not None:
                    tz_hours = float(data["offset"]) / 3600.0
        except Exception:
            lat = None

    # Provider 3: ipinfo.io fallback
    if lat is None or lon is None:
        try:
            resp = requests.get("https://ipinfo.io/json", headers=headers, timeout=timeout)
            resp.raise_for_status()
            data = resp.json()
            loc = str(data.get("loc") or "")
            if "," in loc:
                lat_s, lon_s = loc.split(",", 1)
                lat = float(lat_s)
                lon = float(lon_s)
                city_name = str(data.get("city") or "").strip()
                region_name = str(data.get("region") or "").strip()
                country_code = str(data.get("country") or "").upper()
                tz_name = str(data.get("timezone") or "").strip()
                tz_hours = resolve_tz_offset(date.today(), tz_name, round(lon / 15.0))
        except Exception:
            lat = None

    if lat is None or lon is None:
        return {
            "ok": False,
            "message": "تعذر تحديد الموقع عبر الشبكة حالياً. يرجى اختيار مدينتك من القائمة أو استخدام البحث العالمي.",
        }

    nearest = find_nearest_city(lat, lon)
    if nearest is not None:
        return {
            "ok": True,
            "matched_city_key": nearest.key,
            "city_name": nearest.name_ar,
            "country_code": country_code,
            "lat": nearest.lat,
            "lon": nearest.lon,
            "tz_offset": nearest.tz_offset,
            "tz_name": nearest.tz_name or tz_name,
        }

    display = f"{city_name}، {region_name}" if (city_name and region_name and region_name != city_name) else (city_name or "موقعي الحالي")
    return {
        "ok": True,
        "matched_city_key": "",
        "city_name": display,
        "country_code": country_code,
        "lat": round(lat, 4),
        "lon": round(lon, 4),
        "tz_offset": round(tz_hours, 2),
        "tz_name": tz_name,
    }


def search_global_cities(query: str, timeout: float = 6.0) -> dict:
    """Search any city/town/state worldwide (incl. all US states) via Open-Meteo Geocoding API."""
    q = (query or "").strip()
    if len(q) < 2:
        return {"ok": True, "results": []}
    try:
        resp = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": q, "count": 8, "language": "ar", "format": "json"},
            timeout=timeout,
        )
        resp.raise_for_status()
        raw = resp.json().get("results") or []
        today = date.today()
        out = []
        for item in raw:
            name = str(item.get("name") or "").strip()
            admin1 = str(item.get("admin1") or "").strip()
            country = str(item.get("country") or "").strip()
            country_code = str(item.get("country_code") or "").upper()
            lat = round(float(item.get("latitude")), 4)
            lon = round(float(item.get("longitude")), 4)
            tz_name = str(item.get("timezone") or "").strip()
            # Estimate base UTC offset from longitude if ZoneInfo/fallback isn't matched
            approx_offset = round(lon / 15.0)
            tz_offset = resolve_tz_offset(today, tz_name, float(approx_offset))
            label = f"{name}، {admin1}" if admin1 and admin1 != name else name
            out.append(
                {
                    "name": name,
                    "label": label,
                    "admin1": admin1,
                    "country": country,
                    "country_code": country_code,
                    "lat": lat,
                    "lon": lon,
                    "tz_name": tz_name,
                    "tz_offset": tz_offset,
                }
            )
        return {"ok": True, "results": out}
    except Exception:
        return {"ok": False, "results": [], "message": "تعذر البحث العالمي حالياً. تأكد من اتصال الإنترنت."}


def get_day_prayer_times(
    target_date: date,
    config: AppConfig,
    allow_network: bool = True,
) -> tuple[Dict[str, datetime], str]:
    """Return (timings_dict, source_label) applying user minute adjustments."""
    lat, lon, base_tz_offset, _ = config.active_location()
    tz_name = config.active_tz_name()
    tz_offset = resolve_tz_offset(target_date, tz_name, base_tz_offset)
    is_en = getattr(config, "ui_language", "ar") == "en"
    times: Optional[Dict[str, datetime]] = None
    source = "Offline Calculation" if is_en else "حساب فلكي محلي"

    if allow_network and config.use_online_api:
        times = fetch_aladhan_times(
            target_date,
            lat,
            lon,
            config.calc_method,
            tz_name=tz_name,
            asr_madhab=config.asr_madhab,
        )
        if times is not None:
            source = "Aladhan API (Online)" if is_en else "Aladhan API (متصل)"

    if times is None:
        times = calculate_prayer_times(
            target_date,
            lat,
            lon,
            tz_offset,
            config.calc_method,
            asr_madhab=config.asr_madhab,
        )

    # Apply per-prayer manual minute adjustments
    adjusted: Dict[str, datetime] = {}
    for k, dt in times.items():
        offset = int(config.time_adjustments.get(k, 0))
        adjusted[k] = dt + timedelta(minutes=offset)
    return adjusted, source


_HIJRI_MONTHS_AR = [
    "محرّم",
    "صفر",
    "ربيع الأول",
    "ربيع الآخر",
    "جمادى الأولى",
    "جمادى الآخرة",
    "رجب",
    "شعبان",
    "رمضان",
    "شوّال",
    "ذو القعدة",
    "ذو الحجة",
]


_HIJRI_MONTHS_EN = [
    "Muharram",
    "Safar",
    "Rabi' al-Awwal",
    "Rabi' al-Thani",
    "Jumada al-Ula",
    "Jumada al-Akhirah",
    "Rajab",
    "Sha'ban",
    "Ramadan",
    "Shawwal",
    "Dhu al-Qi'dah",
    "Dhu al-Hijjah",
]


def format_hijri_date(d: date, adjustment_days: int = 0, lang: str = "ar") -> str:
    """Compute an Islamic (Hijri) date string offline with optional ±2d adjustment."""
    adj_date = d + timedelta(days=int(adjustment_days))
    jd = int(math.floor(_julian_day(adj_date) + 0.5))
    l = jd - 1948440 + 10632
    n = (l - 1) // 10631
    l = l - 10631 * n + 354
    j = ((10985 - l) // 5316) * ((50 * l) // 17719) + (l // 5670) * ((43 * l) // 15238)
    l = l - ((30 - j) // 15) * ((17719 * j) // 50) - (j // 16) * ((15238 * j) // 43) + 29
    month = (24 * l) // 709
    day = l - (709 * month) // 24
    year = 30 * n + j - 30
    if lang == "en":
        month_name = _HIJRI_MONTHS_EN[max(0, min(11, month - 1))]
        return f"{day} {month_name} {year} AH"
    month_name = _HIJRI_MONTHS_AR[max(0, min(11, month - 1))]
    return f"{day} {month_name} {year} هـ"


def format_hijri_date_ar(d: date, adjustment_days: int = 0) -> str:
    """Compute an Islamic (Hijri) date string in Arabic offline with optional ±2d adjustment."""
    return format_hijri_date(d, adjustment_days=adjustment_days, lang="ar")


@dataclass
class PrayerEntry:
    key: str
    name_ar: str
    adhan: datetime
    iqamah: datetime


@dataclass
class PrayerSnapshot:
    now: datetime
    phase: str  # "idle" | "pre_adhan" | "adhan" | "iqamah_window" | "iqamah_urgent" | "iqamah_now"
    focus_prayer: str
    focus_prayer_ar: str
    seconds_remaining: int
    target_label: str
    badge_text: str
    message_text: str
    progress_ratio: float  # 0.0 -> 1.0 during iqamah window
    urgency: str  # "calm" | "warning" | "urgent"
    cycle_date: date
    is_dismissed: bool
    today_entries: List[PrayerEntry]
    next_adhan_prayer: str
    next_adhan_ar: str
    seconds_to_next_adhan: int
    sunrise: Optional[datetime] = None


class AlertTracker:
    """Tracks triggered milestones and user dismissals so alerts never spam."""

    def __init__(self) -> None:
        self._fired_milestones: set[tuple[str, str, str]] = set()
        self._dismissed_cycles: set[tuple[str, str]] = set()

    def is_dismissed(self, cycle_date: date, prayer_key: str) -> bool:
        return (cycle_date.isoformat(), prayer_key) in self._dismissed_cycles

    def dismiss_prayer(self, cycle_date: date, prayer_key: str) -> None:
        self._dismissed_cycles.add((cycle_date.isoformat(), prayer_key))

    def clear_dismissal(self, cycle_date: date, prayer_key: str) -> None:
        self._dismissed_cycles.discard((cycle_date.isoformat(), prayer_key))

    def should_fire(self, cycle_date: date, prayer_key: str, milestone_id: str) -> bool:
        if self.is_dismissed(cycle_date, prayer_key):
            return False
        token = (cycle_date.isoformat(), prayer_key, milestone_id)
        if token in self._fired_milestones:
            return False
        self._fired_milestones.add(token)
        return True

    def prune_old(self, current_date: date) -> None:
        today_str = current_date.isoformat()
        yesterday_str = (current_date - timedelta(days=1)).isoformat()
        keep = {today_str, yesterday_str}
        self._fired_milestones = {t for t in self._fired_milestones if t[0] in keep}
        self._dismissed_cycles = {c for c in self._dismissed_cycles if c[0] in keep}


def build_prayer_entries(
    day_times: Dict[str, datetime], config: AppConfig
) -> List[PrayerEntry]:
    lang = getattr(config, "ui_language", "ar")
    entries: List[PrayerEntry] = []
    for key in PRAYER_KEYS:
        adhan_dt = day_times[key]
        is_jumuah = key == "Dhuhr" and adhan_dt.weekday() == 4
        if lang == "en":
            label = "Jumu'ah" if is_jumuah else PRAYER_NAMES_EN[key]
        else:
            label = "الجمعة" if is_jumuah else PRAYER_NAMES_AR[key]
        iqamah_min = int(config.iqamah_offsets.get(key, 20))
        entries.append(
            PrayerEntry(
                key=key,
                name_ar=label,
                adhan=adhan_dt,
                iqamah=adhan_dt + timedelta(minutes=iqamah_min),
            )
        )
    return entries


def evaluate_prayer_state(
    now: datetime,
    today_times: Dict[str, datetime],
    tomorrow_times: Dict[str, datetime],
    config: AppConfig,
    tracker: Optional[AlertTracker] = None,
) -> tuple[PrayerSnapshot, Optional[str]]:
    """
    Evaluate the current prayer phase and return (snapshot, triggered_milestone_or_None).
    triggered_milestone is e.g. "pre_adhan:5", "adhan", "pre_iqamah:5", "iqamah_now".
    """
    lang = getattr(config, "ui_language", "ar")
    today_entries = build_prayer_entries(today_times, config)
    tomorrow_entries = build_prayer_entries(tomorrow_times, config)
    all_entries = today_entries + tomorrow_entries
    sunrise_dt = today_times.get("Sunrise")

    # Find next Adhan overall (for Mini Pill and info display)
    next_adhan_entry = next((e for e in all_entries if e.adhan > now), all_entries[-1])
    secs_to_next_adhan = max(0, int((next_adhan_entry.adhan - now).total_seconds()))

    # 1. Check if we are currently inside an Adhan -> Iqamah (+90s grace) window
    active_entry: Optional[PrayerEntry] = None
    for entry in all_entries:
        if entry.adhan <= now <= entry.iqamah + timedelta(seconds=90):
            active_entry = entry
            break

    max_pre_adhan = max(config.pre_adhan_minutes) if config.pre_adhan_minutes else 0

    if active_entry is not None:
        cycle_date = active_entry.adhan.date()
        is_dismissed = tracker.is_dismissed(cycle_date, active_entry.key) if tracker else False
        secs_since_adhan = (now - active_entry.adhan).total_seconds()
        secs_to_iqamah = (active_entry.iqamah - now).total_seconds()
        total_iqamah_secs = max(1.0, (active_entry.iqamah - active_entry.adhan).total_seconds())
        progress = max(0.0, min(1.0, secs_since_adhan / total_iqamah_secs))

        triggered: Optional[str] = None
        if secs_to_iqamah <= 0:
            phase = "iqamah_now"
            urgency = "urgent"
            rem = 0
            badge, msg = format_alert_message("iqamah_now", active_entry.name_ar, 0, config.message_tone, lang=lang)
            if tracker and tracker.should_fire(cycle_date, active_entry.key, "iqamah_now"):
                triggered = "iqamah_now"
        elif secs_since_adhan < 45:
            phase = "adhan"
            urgency = "warning"
            rem = int(math.ceil(secs_to_iqamah))
            badge, msg = format_alert_message("adhan", active_entry.name_ar, 0, config.message_tone, lang=lang)
            if config.notify_at_adhan and tracker and tracker.should_fire(cycle_date, active_entry.key, "adhan"):
                triggered = "adhan"
        else:
            mins_left = int(math.ceil(secs_to_iqamah / 60.0))
            rem = int(math.ceil(secs_to_iqamah))
            if secs_to_iqamah <= config.sticky_last_minutes * 60 or mins_left <= 5:
                phase = "iqamah_urgent"
                urgency = "urgent"
                badge, msg = format_alert_message(
                    "iqamah_urgent", active_entry.name_ar, mins_left, config.message_tone, lang=lang
                )
            else:
                phase = "iqamah_window"
                urgency = "warning"
                badge, msg = format_alert_message(
                    "iqamah_window", active_entry.name_ar, mins_left, config.message_tone, lang=lang
                )

            if tracker:
                for m in config.pre_iqamah_minutes:
                    # Trigger when remaining time enters (m-1)*60 .. m*60 seconds
                    if (m - 1) * 60 < secs_to_iqamah <= m * 60:
                        if tracker.should_fire(cycle_date, active_entry.key, f"pre_iqamah:{m}"):
                            triggered = f"pre_iqamah:{m}"
                        break

        snapshot = PrayerSnapshot(
            now=now,
            phase=phase,
            focus_prayer=active_entry.key,
            focus_prayer_ar=active_entry.name_ar,
            seconds_remaining=rem,
            target_label="Time until Iqamah" if lang == "en" else "متبقي على الإقامة",
            badge_text=badge,
            message_text=msg,
            progress_ratio=progress,
            urgency=urgency,
            cycle_date=cycle_date,
            is_dismissed=is_dismissed,
            today_entries=today_entries,
            next_adhan_prayer=next_adhan_entry.key,
            next_adhan_ar=next_adhan_entry.name_ar,
            seconds_to_next_adhan=secs_to_next_adhan,
            sunrise=sunrise_dt,
        )
        return snapshot, triggered

    # 2. Check if we are in a pre-adhan window (including optional early Friday reminder)
    cycle_date = next_adhan_entry.adhan.date()
    is_dismissed = tracker.is_dismissed(cycle_date, next_adhan_entry.key) if tracker else False
    triggered = None

    effective_pre_adhan = list(config.pre_adhan_minutes)
    if next_adhan_entry.name_ar in ("الجمعة", "Jumu'ah") and config.friday_early_minutes > 0:
        if config.friday_early_minutes not in effective_pre_adhan:
            effective_pre_adhan = sorted(set(effective_pre_adhan + [config.friday_early_minutes]), reverse=True)
    effective_max_pre = max(effective_pre_adhan) if effective_pre_adhan else 0

    if effective_max_pre > 0 and secs_to_next_adhan <= effective_max_pre * 60:
        mins_left = max(1, int(math.ceil(secs_to_next_adhan / 60.0)))
        phase = "pre_adhan"
        urgency = "warning" if mins_left <= 5 else "calm"
        badge, msg = format_alert_message(
            "pre_adhan", next_adhan_entry.name_ar, mins_left, config.message_tone, lang=lang
        )
        if tracker:
            for m in effective_pre_adhan:
                if (m - 1) * 60 < secs_to_next_adhan <= m * 60:
                    if tracker.should_fire(cycle_date, next_adhan_entry.key, f"pre_adhan:{m}"):
                        triggered = f"pre_adhan:{m}"
                    break
        snapshot = PrayerSnapshot(
            now=now,
            phase=phase,
            focus_prayer=next_adhan_entry.key,
            focus_prayer_ar=next_adhan_entry.name_ar,
            seconds_remaining=secs_to_next_adhan,
            target_label=(
                f"Until {next_adhan_entry.name_ar} Adhan"
                if lang == "en"
                else f"متبقي على أذان {next_adhan_entry.name_ar}"
            ),
            badge_text=badge,
            message_text=msg,
            progress_ratio=0.0,
            urgency=urgency,
            cycle_date=cycle_date,
            is_dismissed=is_dismissed,
            today_entries=today_entries,
            next_adhan_prayer=next_adhan_entry.key,
            next_adhan_ar=next_adhan_entry.name_ar,
            seconds_to_next_adhan=secs_to_next_adhan,
            sunrise=sunrise_dt,
        )
        return snapshot, triggered

    # 3. Idle state (counting down to next Adhan)
    mins_left = max(1, int(math.ceil(secs_to_next_adhan / 60.0)))
    badge, msg = format_alert_message("idle", next_adhan_entry.name_ar, mins_left, config.message_tone, lang=lang)
    snapshot = PrayerSnapshot(
        now=now,
        phase="idle",
        focus_prayer=next_adhan_entry.key,
        focus_prayer_ar=next_adhan_entry.name_ar,
        seconds_remaining=secs_to_next_adhan,
        target_label=(
            f"Next Adhan: {next_adhan_entry.name_ar}"
            if lang == "en"
            else f"الأذان القادم: {next_adhan_entry.name_ar}"
        ),
        badge_text=badge,
        message_text=msg,
        progress_ratio=0.0,
        urgency="calm",
        cycle_date=cycle_date,
        is_dismissed=is_dismissed,
        today_entries=today_entries,
        next_adhan_prayer=next_adhan_entry.key,
        next_adhan_ar=next_adhan_entry.name_ar,
        seconds_to_next_adhan=secs_to_next_adhan,
        sunrise=sunrise_dt,
    )
    return snapshot, None
