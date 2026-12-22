"""Unit tests for prayer times calculation, alert milestones, and config persistence."""

from datetime import date, datetime, timedelta
from pathlib import Path

from aqim_overlay.config import AppConfig, PRAYER_KEYS
from aqim_overlay.prayer_times import (
    AlertTracker,
    calculate_prayer_times,
    evaluate_prayer_state,
)


def test_riyadh_offline_prayer_times_order_and_bounds():
    d = date(2026, 12, 5)
    times = calculate_prayer_times(d, lat=24.7136, lon=46.6753, tz_offset=3.0, method="umm_al_qura")

    ordered = ["Fajr", "Sunrise", "Dhuhr", "Asr", "Maghrib", "Isha"]
    for i in range(len(ordered) - 1):
        assert times[ordered[i]] < times[ordered[i + 1]], f"{ordered[i]} should be before {ordered[i + 1]}"

    # Reasonable winter bounds for Riyadh (UTC+3)
    assert 4 <= times["Fajr"].hour <= 6
    assert 11 <= times["Dhuhr"].hour <= 12
    assert 14 <= times["Asr"].hour <= 15
    assert 16 <= times["Maghrib"].hour <= 18
    # Umm al-Qura sets Isha = Maghrib + 90 minutes
    assert abs((times["Isha"] - times["Maghrib"]).total_seconds() - 90 * 60) <= 60


def test_state_transitions_and_milestones():
    cfg = AppConfig()
    cfg.pre_adhan_minutes = [10, 5]
    cfg.notify_at_adhan = True
    cfg.pre_iqamah_minutes = [10, 5, 2]
    cfg.sticky_last_minutes = 5

    d = date(2026, 12, 5)
    today_t = calculate_prayer_times(d, 24.7136, 46.6753, 3.0, "umm_al_qura")
    tomorrow_t = calculate_prayer_times(d + timedelta(days=1), 24.7136, 46.6753, 3.0, "umm_al_qura")

    asr = today_t["Asr"]
    iqamah_offset = cfg.iqamah_offsets["Asr"]
    tracker = AlertTracker()

    # 1. Idle (30 min before Asr)
    snap, trig = evaluate_prayer_state(asr - timedelta(minutes=30), today_t, tomorrow_t, cfg, tracker)
    assert snap.phase == "idle"
    assert snap.focus_prayer == "Asr"
    assert trig is None

    # 2. Pre-adhan 5 min milestone (fires once)
    snap, trig = evaluate_prayer_state(asr - timedelta(minutes=4, seconds=30), today_t, tomorrow_t, cfg, tracker)
    assert snap.phase == "pre_adhan"
    assert trig == "pre_adhan:5"

    snap2, trig2 = evaluate_prayer_state(asr - timedelta(minutes=4, seconds=20), today_t, tomorrow_t, cfg, tracker)
    assert snap2.phase == "pre_adhan"
    assert trig2 is None

    # 3. Adhan moment
    snap, trig = evaluate_prayer_state(asr + timedelta(seconds=5), today_t, tomorrow_t, cfg, tracker)
    assert snap.phase == "adhan"
    assert trig == "adhan"

    # 4. Urgent 5-min before Iqamah
    iqamah = asr + timedelta(minutes=iqamah_offset)
    snap, trig = evaluate_prayer_state(iqamah - timedelta(minutes=4, seconds=30), today_t, tomorrow_t, cfg, tracker)
    assert snap.phase == "iqamah_urgent"
    assert snap.urgency == "urgent"
    assert trig == "pre_iqamah:5"

    # 5. Dismiss silences further milestones for that prayer
    tracker.dismiss_prayer(snap.cycle_date, "Asr")
    snap, trig = evaluate_prayer_state(iqamah - timedelta(minutes=1, seconds=30), today_t, tomorrow_t, cfg, tracker)
    assert snap.is_dismissed is True
    assert trig is None


def test_config_round_trip(tmp_path: Path):
    cfg_path = tmp_path / "settings.json"
    cfg = AppConfig()
    cfg.city_key = "jeddah"
    cfg.opacity = 0.78
    cfg.position = "bottom_left"
    cfg.iqamah_offsets["Maghrib"] = 12
    cfg.save(cfg_path)

    loaded = AppConfig.load(cfg_path)
    assert loaded.city_key == "jeddah"
    assert abs(loaded.opacity - 0.78) < 1e-6
    assert loaded.position == "bottom_left"
    assert loaded.iqamah_offsets["Maghrib"] == 12
    for k in PRAYER_KEYS:
        assert k in loaded.iqamah_offsets


def test_al_ahsa_city_preset_and_nearest_lookup():
    from aqim_overlay.config import CITY_MAP, find_nearest_city

    assert "al_ahsa" in CITY_MAP
    ahsa = CITY_MAP["al_ahsa"]
    assert ahsa.name_ar == "الأحساء"
    assert ahsa.country_ar == "السعودية"

    # Coordinates in Hofuf / Al-Ahsa should resolve to al_ahsa
    nearest = find_nearest_city(25.38, 49.59)
    assert nearest is not None
    assert nearest.key == "al_ahsa"

    # Prayer times in Al-Ahsa (east of Riyadh) should be earlier than Riyadh
    d = date(2026, 12, 5)
    t_ahsa = calculate_prayer_times(d, ahsa.lat, ahsa.lon, ahsa.tz_offset, "umm_al_qura")
    t_riyadh = calculate_prayer_times(d, 24.7136, 46.6753, 3.0, "umm_al_qura")
    assert t_ahsa["Dhuhr"] < t_riyadh["Dhuhr"]


def test_mosque_adhan_and_iqamah_adjustments():
    from aqim_overlay.prayer_times import build_prayer_entries, get_day_prayer_times

    cfg = AppConfig()
    cfg.city_key = "al_ahsa"
    cfg.use_online_api = False
    d = date(2026, 12, 5)

    base_times, _ = get_day_prayer_times(d, cfg, allow_network=False)

    cfg.time_adjustments["Fajr"] = 3
    cfg.time_adjustments["Maghrib"] = -2
    cfg.iqamah_offsets["Fajr"] = 30
    cfg.iqamah_offsets["Maghrib"] = 12

    adj_times, _ = get_day_prayer_times(d, cfg, allow_network=False)
    assert adj_times["Fajr"] == base_times["Fajr"] + timedelta(minutes=3)
    assert adj_times["Maghrib"] == base_times["Maghrib"] - timedelta(minutes=2)

    entries = {e.key: e for e in build_prayer_entries(adj_times, cfg)}
    assert entries["Fajr"].iqamah == adj_times["Fajr"] + timedelta(minutes=30)
    assert entries["Maghrib"].iqamah == adj_times["Maghrib"] + timedelta(minutes=12)


def test_remote_update_payload_parsing():
    from aqim_overlay.updater import is_newer_version, parse_update_payload

    assert is_newer_version("2.1.0", "2.0.0") is True
    assert is_newer_version("v2.0.0", "2.0.0") is False
    assert is_newer_version("1.9.9", "2.0.0") is False

    # GitHub Releases API payload
    gh_res = parse_update_payload(
        {
            "tag_name": "v2.2.0",
            "body": "تحسينات جديدة",
            "html_url": "https://github.com/example/aqim/releases/tag/v2.2.0",
            "published_at": "2026-12-10T12:00:00Z",
            "assets": [
                {
                    "name": "aqim_overlay_2.2.0.zip",
                    "browser_download_url": "https://github.com/example/aqim/releases/download/v2.2.0/aqim.zip",
                }
            ],
        },
        current_version="2.0.0",
    )
    assert gh_res.status == "update_available"
    assert gh_res.latest_version == "2.2.0"
    assert gh_res.download_url.endswith("aqim.zip")

    # Custom manifest up-to-date payload
    custom_res = parse_update_payload(
        {
            "version": "2.0.0",
            "download_url": "https://example.com/aqim.zip",
            "changelog": "Current",
        },
        current_version="2.0.0",
    )
    assert custom_res.status == "up_to_date"


def test_ui_skin_persistence_and_validation(tmp_path: Path):
    cfg_path = tmp_path / "settings.json"
    cfg = AppConfig()
    assert cfg.ui_skin == "emerald"
    cfg.ui_skin = "royal_gold"
    cfg.save(cfg_path)
    assert AppConfig.load(cfg_path).ui_skin == "royal_gold"

    cfg.ui_skin = "not_a_real_skin"
    cfg.save(cfg_path)
    assert AppConfig.load(cfg_path).ui_skin == "emerald"

    cfg.ui_layout = "mihrab"
    cfg.save(cfg_path)
    assert AppConfig.load(cfg_path).ui_layout == "mihrab"

    cfg.ui_layout = "hud_command"
    cfg.save(cfg_path)
    assert AppConfig.load(cfg_path).ui_layout == "hud_command"

    cfg.ui_layout = "liquid_glass"
    cfg.save(cfg_path)
    assert AppConfig.load(cfg_path).ui_layout == "liquid_glass"

    cfg.ui_layout = "invalid_layout"
    cfg.save(cfg_path)
    assert AppConfig.load(cfg_path).ui_layout == "classic"


def test_us_timezones_and_dst_resolution():
    from aqim_overlay.config import CITY_MAP
    from aqim_overlay.prayer_times import get_day_prayer_times, resolve_tz_offset

    # New York observes DST: UTC-5 in winter, UTC-4 in summer
    assert resolve_tz_offset(date(2026, 1, 15), "America/New_York", -5.0) == -5.0
    assert resolve_tz_offset(date(2026, 7, 15), "America/New_York", -5.0) == -4.0

    # Los Angeles observes DST: UTC-8 in winter, UTC-7 in summer
    assert resolve_tz_offset(date(2026, 1, 15), "America/Los_Angeles", -8.0) == -8.0
    assert resolve_tz_offset(date(2026, 7, 15), "America/Los_Angeles", -8.0) == -7.0

    # Phoenix (Arizona) and Honolulu (Hawaii) do NOT observe DST
    assert resolve_tz_offset(date(2026, 7, 15), "America/Phoenix", -7.0) == -7.0
    assert resolve_tz_offset(date(2026, 7, 15), "Pacific/Honolulu", -10.0) == -10.0

    # Offline prayer times for New York in summer (ISNA) should be reasonable local times
    assert "us_nyc" in CITY_MAP and "us_la" in CITY_MAP and "us_houston" in CITY_MAP
    cfg = AppConfig(city_key="us_nyc", calc_method="isna", use_online_api=False)
    summer_times, _ = get_day_prayer_times(date(2026, 7, 15), cfg, allow_network=False)
    assert 3 <= summer_times["Fajr"].hour <= 5
    assert 12 <= summer_times["Dhuhr"].hour <= 13
    assert 19 <= summer_times["Maghrib"].hour <= 21


def test_custom_hotkey_parsing_and_persistence(tmp_path: Path):
    from aqim_overlay.win32_overlay import (
        MOD_ALT,
        MOD_CONTROL,
        MOD_NOREPEAT,
        MOD_SHIFT,
        parse_hotkey,
    )

    assert parse_hotkey("Ctrl+Alt+S") == (MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, ord("S"))
    assert parse_hotkey("F9") == (MOD_NOREPEAT, 0x78)
    assert parse_hotkey("Shift+F8") == (MOD_SHIFT | MOD_NOREPEAT, 0x77)
    assert parse_hotkey("Alt+X") == (MOD_ALT | MOD_NOREPEAT, ord("X"))
    assert parse_hotkey("Insert") == (MOD_NOREPEAT, 0x2D)
    assert parse_hotkey("") is None
    assert parse_hotkey("Ctrl+Alt") is None

    cfg_path = tmp_path / "settings.json"
    cfg = AppConfig(hotkey_toggle="F8", hotkey_dismiss="F9")
    cfg.save(cfg_path)
    loaded = AppConfig.load(cfg_path)
    assert loaded.hotkey_toggle == "F8"
    assert loaded.hotkey_dismiss == "F9"


def test_friday_hanafi_asr_and_hijri_adjustment():
    from aqim_overlay.prayer_times import build_prayer_entries, format_hijri_date_ar

    # 2026-12-04 is a Friday (weekday == 4)
    fri = date(2026, 12, 4)
    assert fri.weekday() == 4
    cfg = AppConfig(city_key="al_ahsa", use_online_api=False, friday_early_minutes=30)
    fri_times = calculate_prayer_times(fri, 25.3833, 49.5867, 3.0, "umm_al_qura", "shafi")
    sat_times = calculate_prayer_times(fri + timedelta(days=1), 25.3833, 49.5867, 3.0, "umm_al_qura", "shafi")

    entries = {e.key: e for e in build_prayer_entries(fri_times, cfg)}
    assert entries["Dhuhr"].name_ar == "الجمعة"

    # Early 30-min Friday reminder triggers pre_adhan:30
    tracker = AlertTracker()
    snap, trig = evaluate_prayer_state(
        fri_times["Dhuhr"] - timedelta(minutes=29, seconds=30), fri_times, sat_times, cfg, tracker
    )
    assert snap.focus_prayer_ar == "الجمعة"
    assert snap.phase == "pre_adhan"
    assert trig == "pre_adhan:30"

    # Hanafi Asr should be later than Shafi/Jumhoor Asr
    hanafi_times = calculate_prayer_times(fri, 25.3833, 49.5867, 3.0, "umm_al_qura", "hanafi")
    assert hanafi_times["Asr"] > fri_times["Asr"] + timedelta(minutes=20)

    # Hijri adjustment shifts day cleanly
    h0 = format_hijri_date_ar(fri, 0)
    h1 = format_hijri_date_ar(fri, 1)
    assert h0 != h1


def test_installer_and_updater_safety_guards():
    """Regression guard: ensure auto-updater & uninstaller can never break in future releases."""
    iss_path = Path(__file__).resolve().parents[2] / "installer" / "AqimOverlay.iss"
    iss_text = iss_path.read_text(encoding="utf-8")

    # 1. Never use /T with taskkill on AqimOverlay.exe (would kill the installer itself during in-app update)
    assert "/T /IM AqimOverlay.exe" not in iss_text
    assert "/IM AqimOverlay.exe" in iss_text
    assert "/IM QtWebEngineProcess.exe" in iss_text

    # 2. Must auto-relaunch after /SILENT in-place upgrade
    assert "skipifnotsilent" in iss_text

    # 3. Must clean {app} on uninstall
    assert "[UninstallDelete]" in iss_text
    assert 'Name: "{app}"' in iss_text

    # 4. updater.py must launch EXE installers detached
    updater_path = Path(__file__).resolve().parents[1] / "updater.py"
    updater_text = updater_path.read_text(encoding="utf-8")
    assert "DETACHED_PROCESS" in updater_text
    assert "CREATE_NEW_PROCESS_GROUP" in updater_text


def test_live_state_server_endpoints():
    import requests
    from aqim_overlay.live_server import LiveStateServer

    dismissed = []
    toggled = []
    srv = LiveStateServer(
        port=0,
        on_dismiss=lambda: dismissed.append(True),
        on_toggle=lambda: toggled.append(True),
    )
    assert srv.start() is True
    try:
        srv.update_state(
            {
                "visible": True,
                "urgency": "urgent",
                "phase": "iqamah_urgent",
                "prayer_ar": "العصر",
                "badge_text": "⚡ الحق! إقامة العصر",
                "countdown_text": "04:55",
                "city_name": "الأحساء",
                "progress_ratio": 0.75,
            }
        )
        base = f"http://127.0.0.1:{srv.port}"
        r_state = requests.get(f"{base}/state", timeout=3)
        assert r_state.status_code == 200
        data = r_state.json()
        assert data["visible"] is True
        assert data["city_name"] == "الأحساء"

        r_deck = requests.get(f"{base}/deck/text", timeout=3)
        assert r_deck.status_code == 200
        assert "إقامة العصر" in r_deck.text
        assert "04:55" in r_deck.text

        r_hud = requests.get(f"{base}/overlay", timeout=3)
        assert r_hud.status_code == 200
        assert "Aqim Overlay HUD" in r_hud.text

        r_dismiss = requests.post(f"{base}/dismiss", timeout=3)
        assert r_dismiss.status_code == 200
        assert dismissed == [True]

        r_toggle = requests.post(f"{base}/toggle", timeout=3)
        assert r_toggle.status_code == 200
        assert toggled == [True]
    finally:
        srv.stop()


def test_msix_manifest_and_store_compliance():
    """Verify Microsoft Store MSIX manifest, visual assets, and privacy policy."""
    import xml.etree.ElementTree as ET
    from pathlib import Path
    from aqim_overlay.config import is_msix_store_package

    root_dir = Path(__file__).resolve().parents[2]
    assert (root_dir / "PRIVACY.md").is_file()

    manifest_path = root_dir / "installer" / "msix" / "AppxManifest.xml"
    assert manifest_path.is_file()
    tree = ET.parse(manifest_path)
    xml_text = manifest_path.read_text(encoding="utf-8")
    assert 'Name="NawafAlomaireen.AqimOverlay"' in xml_text
    assert 'Publisher="CN=5524DFB7-C553-4182-B9FA-0F0CAEBA191D"' in xml_text
    assert "runFullTrust" in xml_text
    assert "internetClient" in xml_text

    assets_dir = root_dir / "installer" / "msix" / "Assets"
    for fname in (
        "StoreLogo.png",
        "Square44x44Logo.png",
        "Square150x150Logo.png",
        "Wide310x150Logo.png",
        "StoreListingIcon_300x300.png",
    ):
        assert (assets_dir / fname).is_file(), f"Missing MSIX asset: {fname}"

    # Unpackaged test runner must never be misdetected as MSIX Store package
    assert is_msix_store_package() is False


def test_english_bilingual_localization():
    """Verify full English mode produces English prayer labels, Hijri date, and alerts."""
    from aqim_overlay.prayer_times import format_hijri_date, get_day_prayer_times

    cfg = AppConfig(city_key="riyadh", ui_language="en", use_online_api=False)
    _, _, _, city_name = cfg.active_location()
    assert city_name == "Riyadh"

    friday = date(2026, 12, 11)  # Friday
    times, source = get_day_prayer_times(friday, cfg, allow_network=False)
    tomorrow, _ = get_day_prayer_times(friday + timedelta(days=1), cfg, allow_network=False)
    assert source == "Offline Calculation"

    snap, _ = evaluate_prayer_state(times["Dhuhr"] - timedelta(minutes=10), times, tomorrow, cfg)
    assert snap.focus_prayer_ar == "Jumu'ah"
    assert "Adhan" in snap.target_label

    h_en = format_hijri_date(friday, 0, lang="en")
    assert h_en.endswith("AH")


def test_discord_rich_presence_lifecycle():
    """Verify Discord Activity turns on around prayer time and auto-clears after Iqamah + 22m."""
    from aqim_overlay.discord_rpc import build_discord_activity
    from aqim_overlay.prayer_times import get_day_prayer_times

    cfg = AppConfig(city_key="riyadh", ui_language="ar", use_online_api=False, discord_rpc_enabled=True)
    d = date(2026, 12, 14)
    tt, _ = get_day_prayer_times(d, cfg, allow_network=False)
    tm, _ = get_day_prayer_times(d + timedelta(days=1), cfg, allow_network=False)

    # 1. Idle (2 hours before Dhuhr) -> None (no clutter on Discord)
    snap_idle, _ = evaluate_prayer_state(tt["Dhuhr"] - timedelta(hours=2), tt, tm, cfg)
    assert build_discord_activity(snap_idle, cfg) is None

    # 2. Active during Adhan -> Iqamah -> shows prayer status, authentic Hadith & buttons
    snap_active, _ = evaluate_prayer_state(tt["Dhuhr"] + timedelta(minutes=2), tt, tm, cfg)
    act = build_discord_activity(snap_active, cfg)
    assert act is not None
    assert "الظهر" in act["details"]
    assert "ﷺ" in act["state"]
    assert len(act["buttons"]) == 2
    assert "9P18PPPX1B5G" in act["buttons"][0]["url"]

    # 3. 25 minutes after Iqamah -> auto-clears (None)
    iqamah_dt = tt["Dhuhr"] + timedelta(minutes=cfg.iqamah_offsets["Dhuhr"])
    snap_after, _ = evaluate_prayer_state(iqamah_dt + timedelta(minutes=25), tt, tm, cfg)
    assert build_discord_activity(snap_after, cfg) is None

    # 4. Force test works anytime (and English mode)
    cfg.ui_language = "en"
    act_test = build_discord_activity(snap_idle, cfg, force_test=True)
    assert act_test is not None
    assert "Heading to pray" in act_test["details"]


def test_dynamic_island_config_hadith_and_render(tmp_path: Path):
    """Verify dynamic_island config persistence, Hadith lookup, and 3-stage QPainter rendering."""
    from aqim_overlay.config import pick_hadith_with_source

    cfg_path = tmp_path / "di_settings.json"
    cfg = AppConfig(card_style="dynamic_island", position="top_center")
    cfg.save(cfg_path)
    loaded = AppConfig.load(cfg_path)
    assert loaded.card_style == "dynamic_island"

    h_ar, s_ar = pick_hadith_with_source("adhan", "العصر", lang="ar")
    assert h_ar and s_ar
    h_en, s_en = pick_hadith_with_source("adhan", "Asr", lang="en")
    assert h_en and s_en

    # Offscreen QPainter smoke test across all 3 morph stages
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtGui import QImage
    from PySide6.QtWidgets import QApplication
    from aqim_overlay.overlay_widget import OverlayRenderState, OverlayWidget

    app = QApplication.instance() or QApplication([])
    widget = OverlayWidget(loaded)
    widget._state = OverlayRenderState(
        mode="card",
        urgency="warning",
        badge_text="🕌 حان أذان العصر",
        message_text=h_ar,
        prayer_ar="العصر",
        countdown_text="19:45",
        sub_label="متبقي على الإقامة",
        progress_ratio=0.35,
        hadith_text=h_ar,
        hadith_source=s_ar,
    )
    widget._update_geometry_from_config()

    for stage_t in ('dot', 'compact', 'expanded'):
        widget._island.jump(stage_t)
        img = QImage(widget.size(), QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(0)
        widget.render(img)
        assert not img.isNull()
        assert img.width() == widget.width() and img.height() == widget.height()
    widget.close()


