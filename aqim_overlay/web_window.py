"""Modern WebEngine-hosted main window and QWebChannel bridge for Aqim Overlay."""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
from typing import Any, Dict, Optional

from PySide6.QtCore import QObject, Qt, QThread, QUrl, Signal, Slot
from PySide6.QtGui import QColor, QDesktopServices, QGuiApplication
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineCore import QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QFileDialog, QMainWindow

from aqim_overlay.config import (
    ASSETS_DIR,
    CALC_METHODS,
    CITIES,
    IS_STORE_PACKAGE,
    PRAYER_KEYS,
    PRAYER_NAMES_AR,
    PRAYER_NAMES_EN,
    WEB_DIR,
    AppConfig,
)
from aqim_overlay.overlay_widget import format_countdown
from aqim_overlay.prayer_times import (
    PrayerSnapshot,
    detect_location_by_ip,
    format_hijri_date,
    format_hijri_date_ar,
    search_global_cities,
)
from aqim_overlay.updater import (
    check_for_updates,
    download_update_package,
    prepare_and_launch_updater,
)
from aqim_overlay.version import APP_VERSION, MS_STORE_PROTOCOL_URL, WHATS_NEW_HIGHLIGHTS

_WEEKDAYS_AR = [
    "الإثنين",
    "الثلاثاء",
    "الأربعاء",
    "الخميس",
    "الجمعة",
    "السبت",
    "الأحد",
]

_MONTHS_AR = [
    "يناير",
    "فبراير",
    "مارس",
    "أبريل",
    "مايو",
    "يونيو",
    "يوليو",
    "أغسطس",
    "سبتمبر",
    "أكتوبر",
    "نوفمبر",
    "ديسمبر",
]


_WEEKDAYS_EN = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

_MONTHS_EN = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]


def _format_time_12h(dt: Optional[datetime], lang: str = "ar") -> str:
    if dt is None:
        return "--:--"
    h = dt.hour % 12 or 12
    if lang == "en":
        suffix = "AM" if dt.hour < 12 else "PM"
    else:
        suffix = "ص" if dt.hour < 12 else "م"
    return f"{h:02d}:{dt.minute:02d} {suffix}"


def _format_gregorian(dt: datetime, lang: str = "ar") -> str:
    if lang == "en":
        wd = _WEEKDAYS_EN[dt.weekday()]
        mo = _MONTHS_EN[dt.month - 1]
        return f"{wd}, {mo} {dt.day}, {dt.year}"
    wd = _WEEKDAYS_AR[dt.weekday()]
    mo = _MONTHS_AR[dt.month - 1]
    return f"{wd}، {dt.day} {mo} {dt.year}"


def _format_time_display(dt: Optional[datetime], time_format: str = "12h", lang: str = "ar") -> str:
    if dt is None:
        return "--:--"
    if time_format == "24h":
        return dt.strftime("%H:%M")
    return _format_time_12h(dt, lang=lang)


def _serialize_snapshot(
    snap: Optional[PrayerSnapshot],
    source_label: str,
    city_name: str,
    config: AppConfig,
    prayed_today: Optional[set[str]] = None,
) -> dict:
    now = snap.now if snap else datetime.now()
    tf = getattr(config, "time_format", "12h")
    lang = getattr(config, "ui_language", "ar")
    hijri_adj = int(getattr(config, "hijri_adjustment", 0))
    if snap is None:
        return {
            "ready": False,
            "city_name": city_name,
            "source_label": source_label,
            "hijri_date": format_hijri_date(now.date(), hijri_adj, lang=lang),
            "gregorian_date": _format_gregorian(now, lang=lang),
        }

    prayed_set = prayed_today or set()
    entries = []
    for entry in snap.today_entries:
        is_passed = now > entry.iqamah
        is_active = entry.key == snap.focus_prayer
        entries.append(
            {
                "key": entry.key,
                "name_ar": entry.name_ar,
                "adhan_24": entry.adhan.strftime("%H:%M"),
                "adhan_12": _format_time_display(entry.adhan, tf, lang=lang),
                "iqamah_24": entry.iqamah.strftime("%H:%M"),
                "iqamah_12": _format_time_display(entry.iqamah, tf, lang=lang),
                "adjustment": int(config.time_adjustments.get(entry.key, 0)),
                "iqamah_offset": int(config.iqamah_offsets.get(entry.key, 20)),
                "is_passed": is_passed,
                "is_active": is_active,
                "is_prayed": entry.key in prayed_set,
            }
        )

    return {
        "ready": True,
        "city_name": city_name,
        "source_label": source_label,
        "hijri_date": format_hijri_date(now.date(), hijri_adj, lang=lang),
        "gregorian_date": _format_gregorian(now, lang=lang),
        "phase": snap.phase,
        "urgency": snap.urgency,
        "focus_prayer": snap.focus_prayer,
        "focus_prayer_ar": snap.focus_prayer_ar,
        "seconds_remaining": snap.seconds_remaining,
        "countdown_text": format_countdown(snap.seconds_remaining),
        "target_label": snap.target_label,
        "badge_text": snap.badge_text,
        "message_text": snap.message_text,
        "progress_ratio": round(snap.progress_ratio, 4),
        "is_dismissed": snap.is_dismissed,
        "next_adhan_prayer": snap.next_adhan_prayer,
        "next_adhan_ar": snap.next_adhan_ar,
        "seconds_to_next_adhan": snap.seconds_to_next_adhan,
        "sunrise_12": _format_time_display(snap.sunrise, tf, lang=lang),
        "sunrise_24": snap.sunrise.strftime("%H:%M") if snap.sunrise else "--:--",
        "now_24": now.strftime("%H:%M"),
        "now_12": _format_time_display(now, tf, lang=lang),
        "entries": entries,
    }


class _LocationWorker(QObject):
    finished = Signal(dict)

    def run(self) -> None:
        self.finished.emit(detect_location_by_ip())


class _GlobalCitySearchWorker(QObject):
    finished = Signal(dict)

    def __init__(self, query: str) -> None:
        super().__init__()
        self._query = query

    def run(self) -> None:
        self.finished.emit(search_global_cities(self._query))


class _UpdateCheckWorker(QObject):
    finished = Signal(dict)

    def __init__(self, url: str) -> None:
        super().__init__()
        self._url = url

    def run(self) -> None:
        res = check_for_updates(self._url, current_version=APP_VERSION)
        self.finished.emit(res.to_dict())


class _UpdateDownloadWorker(QObject):
    progress = Signal(int)
    finished = Signal(bool, str, str)  # ok, package_path_or_empty, error_message

    def __init__(self, url: str, sha256: str) -> None:
        super().__init__()
        self._url = url
        self._sha256 = sha256

    def run(self) -> None:
        try:
            path = download_update_package(
                self._url,
                expected_sha256=self._sha256,
                progress_cb=lambda pct: self.progress.emit(pct),
            )
            self.finished.emit(True, str(path), "")
        except Exception as exc:
            self.finished.emit(False, "", str(exc))


class WebBridge(QObject):
    """Bridge exposed to JavaScript as `aqimBridge` via QWebChannel."""

    # Signals pushed to JS
    snapshotUpdated = Signal(str)
    configUpdated = Signal(str)
    locationDetected = Signal(str)
    globalCitiesFound = Signal(str)
    updateEvent = Signal(str)

    # Signals consumed by AqimController
    config_changed = Signal()
    test_preview_requested = Signal(str)
    dismiss_current_requested = Signal()
    refresh_times_requested = Signal()
    test_sound_requested = Signal(bool)
    test_discord_rpc_requested = Signal()
    quit_requested = Signal()

    def __init__(self, config: AppConfig, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._config = config
        self._last_snapshot_payload: Dict[str, Any] = {}
        self._active_workers: list[tuple[QThread, QObject]] = []

    def _start_worker(self, worker: QObject, on_done=None) -> QThread:
        thread = QThread(self)
        pair = (thread, worker)
        self._active_workers.append(pair)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        if on_done is not None:
            on_done(worker, thread)

        def _cleanup() -> None:
            if pair in self._active_workers:
                self._active_workers.remove(pair)
            worker.deleteLater()
            thread.deleteLater()

        thread.finished.connect(_cleanup)
        thread.start()
        return thread

    def push_snapshot(
        self,
        snap: PrayerSnapshot,
        source_label: str,
        city_name: str,
        prayed_today: Optional[set[str]] = None,
    ) -> None:
        payload = _serialize_snapshot(snap, source_label, city_name, self._config, prayed_today)
        self._last_snapshot_payload = payload
        self.snapshotUpdated.emit(json.dumps(payload, ensure_ascii=False))

    def push_config(self) -> None:
        self.configUpdated.emit(json.dumps(asdict(self._config), ensure_ascii=False))

    @Slot(result=str)
    def getInitialState(self) -> str:
        cities_list = [
            {
                "key": c.key,
                "name_ar": c.name_ar,
                "city_en": c.city_en,
                "country_ar": c.country_ar,
                "lat": c.lat,
                "lon": c.lon,
                "tz_offset": c.tz_offset,
                "tz_name": c.tz_name,
                "aliases": c.aliases,
            }
            for c in CITIES
        ]
        methods_list = [
            {"key": k, "name_ar": v["name_ar"], "name_en": v.get("name_en", v["name_ar"])}
            for k, v in CALC_METHODS.items()
        ]
        is_en = getattr(self._config, "ui_language", "ar") == "en"
        monitors_list = [
            {
                "index": idx,
                "label": (
                    f"Display {idx + 1} ({s.geometry().width()}×{s.geometry().height()})"
                    if is_en
                    else f"الشاشة {idx + 1} ({s.geometry().width()}×{s.geometry().height()})"
                ),
            }
            for idx, s in enumerate(QGuiApplication.screens())
        ]
        payload = {
            "app_version": APP_VERSION,
            "is_store_package": IS_STORE_PACKAGE,
            "store_url": MS_STORE_PROTOCOL_URL,
            "whats_new": {**WHATS_NEW_HIGHLIGHTS, "version": APP_VERSION},
            "should_show_whats_new": bool(
                self._config.onboarding_completed
                and (self._config.last_seen_version or "") != APP_VERSION
            ),
            "config": asdict(self._config),
            "cities": cities_list,
            "calc_methods": methods_list,
            "monitors": monitors_list,
            "prayer_keys": list(PRAYER_KEYS),
            "prayer_names_ar": PRAYER_NAMES_AR,
            "prayer_names_en": PRAYER_NAMES_EN,
            "snapshot": self._last_snapshot_payload,
        }
        return json.dumps(payload, ensure_ascii=False)

    @Slot(str, result=str)
    def saveConfig(self, config_json: str) -> str:
        try:
            incoming = json.loads(config_json)
        except json.JSONDecodeError:
            return json.dumps({"ok": False, "error": "Invalid JSON"}, ensure_ascii=False)

        if not isinstance(incoming, dict):
            return json.dumps({"ok": False, "error": "Invalid config object"}, ensure_ascii=False)

        defaults = asdict(AppConfig())
        for key, value in incoming.items():
            if key not in defaults:
                continue
            if key in ("time_adjustments", "iqamah_offsets") and isinstance(value, dict):
                target = getattr(self._config, key)
                for p_key in PRAYER_KEYS:
                    if p_key in value:
                        val = int(value[p_key])
                        if key == "time_adjustments":
                            val = max(-60, min(60, val))
                        else:
                            val = max(1, min(60, val))
                        target[p_key] = val
            elif key in ("pre_adhan_minutes", "pre_iqamah_minutes") and isinstance(value, list):
                cleaned = sorted({int(m) for m in value if int(m) > 0}, reverse=True)
                setattr(self._config, key, cleaned)
            elif key == "opacity":
                setattr(self._config, key, max(0.45, min(1.0, float(value))))
            elif key == "toast_duration_sec":
                setattr(self._config, key, max(4, min(60, int(value))))
            elif key == "sticky_last_minutes":
                setattr(self._config, key, max(0, min(20, int(value))))
            elif key in ("margin_x", "margin_y"):
                setattr(self._config, key, max(0, min(240, int(value))))
            elif key in ("custom_lat", "custom_lon", "custom_tz_offset"):
                setattr(self._config, key, float(value))
            else:
                setattr(self._config, key, value)

        self._config.save()
        self.config_changed.emit()
        self.push_config()
        return json.dumps({"ok": True, "config": asdict(self._config)}, ensure_ascii=False)

    @Slot(result=str)
    def resetConfig(self) -> str:
        fresh = AppConfig(onboarding_completed=True)
        for key, value in asdict(fresh).items():
            setattr(self._config, key, value)
        self._config.save()
        self.config_changed.emit()
        self.push_config()
        return json.dumps({"ok": True, "config": asdict(self._config)}, ensure_ascii=False)

    @Slot(str)
    def testPreview(self, kind: str) -> None:
        self.test_preview_requested.emit(kind)

    @Slot(bool)
    def testSound(self, urgent: bool) -> None:
        self.test_sound_requested.emit(bool(urgent))

    @Slot()
    def testDiscordRpc(self) -> None:
        self.test_discord_rpc_requested.emit()

    @Slot()
    def dismissCurrent(self) -> None:
        self.dismiss_current_requested.emit()

    @Slot()
    def refreshTimes(self) -> None:
        self.refresh_times_requested.emit()

    @Slot()
    def detectLocation(self) -> None:
        worker = _LocationWorker()

        def _wire(w: _LocationWorker, t: QThread) -> None:
            w.finished.connect(
                lambda data: self.locationDetected.emit(json.dumps(data, ensure_ascii=False))
            )
            w.finished.connect(t.quit)

        self._start_worker(worker, _wire)

    @Slot(str)
    def searchGlobalCities(self, query: str) -> None:
        worker = _GlobalCitySearchWorker(query)

        def _wire(w: _GlobalCitySearchWorker, t: QThread) -> None:
            w.finished.connect(
                lambda data: self.globalCitiesFound.emit(json.dumps(data, ensure_ascii=False))
            )
            w.finished.connect(t.quit)

        self._start_worker(worker, _wire)

    @Slot(str)
    def checkForUpdates(self, manifest_url: str) -> None:
        if IS_STORE_PACKAGE:
            self.updateEvent.emit(
                json.dumps(
                    {
                        "stage": "store_managed",
                        "message": "هذه النسخة الرسمية من Microsoft Store — تصلك جميع التحديثات تلقائياً عبر متجر مايكروسوفت.",
                    },
                    ensure_ascii=False,
                )
            )
            return
        url = (manifest_url or "").strip() or self._config.update_manifest_url
        self.updateEvent.emit(
            json.dumps({"stage": "checking", "message": "جاري التحقق من وجود تحديثات..."}, ensure_ascii=False)
        )
        worker = _UpdateCheckWorker(url)

        def _wire(w: _UpdateCheckWorker, t: QThread) -> None:
            w.finished.connect(
                lambda res: self.updateEvent.emit(
                    json.dumps({"stage": "result", **res}, ensure_ascii=False)
                )
            )
            w.finished.connect(t.quit)

        self._start_worker(worker, _wire)

    @Slot(str, str)
    def downloadAndInstallUpdate(self, download_url: str, sha256: str) -> None:
        if IS_STORE_PACKAGE:
            self.openStorePage()
            return
        self.updateEvent.emit(
            json.dumps(
                {"stage": "downloading", "progress": 0, "message": "جاري تنزيل التحديث..."},
                ensure_ascii=False,
            )
        )
        worker = _UpdateDownloadWorker(download_url, sha256)

        def _on_download_done(ok: bool, pkg_path: str, err: str) -> None:
            if not ok:
                self.updateEvent.emit(
                    json.dumps(
                        {"stage": "error", "message": f"فشل تنزيل التحديث: {err}"},
                        ensure_ascii=False,
                    )
                )
                return
            self.updateEvent.emit(
                json.dumps(
                    {
                        "stage": "installing",
                        "progress": 100,
                        "message": "تم التنزيل! جاري تطبيق التحديث وإعادة تشغيل التطبيق...",
                    },
                    ensure_ascii=False,
                )
            )
            try:
                from pathlib import Path

                launched = prepare_and_launch_updater(Path(pkg_path))
                if launched:
                    self.quit_requested.emit()
                else:
                    self.updateEvent.emit(
                        json.dumps(
                            {"stage": "error", "message": "تعذر تشغيل مثبّت التحديث."},
                            ensure_ascii=False,
                        )
                    )
            except Exception as exc:
                self.updateEvent.emit(
                    json.dumps(
                        {"stage": "error", "message": f"خطأ أثناء تثبيت التحديث: {exc}"},
                        ensure_ascii=False,
                    )
                )

        def _wire(w: _UpdateDownloadWorker, t: QThread) -> None:
            w.progress.connect(
                lambda pct: self.updateEvent.emit(
                    json.dumps(
                        {
                            "stage": "downloading",
                            "progress": pct,
                            "message": f"جاري تنزيل التحديث... {pct}%",
                        },
                        ensure_ascii=False,
                    )
                )
            )
            w.finished.connect(_on_download_done)
            w.finished.connect(t.quit)

        self._start_worker(worker, _wire)

    @Slot()
    def openStorePage(self) -> None:
        QDesktopServices.openUrl(QUrl(MS_STORE_PROTOCOL_URL))

    @Slot(str)
    def openExternalUrl(self, url: str) -> None:
        if url.startswith(("https://", "http://")):
            QDesktopServices.openUrl(QUrl(url))

    def _streamdeck_targets(self) -> list[tuple[str, Path]]:
        appdata = Path(os.environ.get("APPDATA") or Path.home())
        candidates = [
            ("Mirabox Stream Dock", appdata / "HotSpot" / "StreamDock" / "plugins"),
            ("Mirabox Stream Dock", appdata / "Mirabox" / "StreamDock" / "plugins"),
            ("VSDinside Stream Dock", appdata / "VSDinside" / "StreamDock" / "plugins"),
            ("Elgato Stream Deck", appdata / "Elgato" / "StreamDeck" / "Plugins"),
        ]
        found: list[tuple[str, Path]] = []
        for label, folder in candidates:
            if folder.exists():
                found.append((label, folder))
        return found

    @Slot(result=str)
    def getStreamDeckStatus(self) -> str:
        targets = self._streamdeck_targets()
        installed_on: list[str] = []
        detected_apps: list[str] = []
        for label, folder in targets:
            if label not in detected_apps:
                detected_apps.append(label)
            if (folder / "com.nawwaf.aqim.sdPlugin" / "manifest.json").exists():
                if label not in installed_on:
                    installed_on.append(label)
        return json.dumps(
            {
                "detected": detected_apps,
                "installed": installed_on,
                "is_installed": len(installed_on) > 0,
            },
            ensure_ascii=False,
        )

    @Slot(result=str)
    def installStreamDeckPlugin(self) -> str:
        src = ASSETS_DIR / "streamdock_plugin" / "com.nawwaf.aqim.sdPlugin"
        if not src.exists():
            return json.dumps(
                {"ok": False, "message": "لم يتم العثور على ملفات الإضافة داخل التطبيق."},
                ensure_ascii=False,
            )
        targets = self._streamdeck_targets()
        if not targets:
            return json.dumps(
                {
                    "ok": False,
                    "message": "لم يتم العثور على برنامج Mirabox Stream Dock أو Elgato Stream Deck مثبّتاً على جهازك.",
                },
                ensure_ascii=False,
            )
        installed_on: list[str] = []
        try:
            for label, folder in targets:
                dst = folder / "com.nawwaf.aqim.sdPlugin"
                if dst.exists():
                    shutil.rmtree(dst, ignore_errors=True)
                shutil.copytree(src, dst)
                if label not in installed_on:
                    installed_on.append(label)
            return json.dumps(
                {
                    "ok": True,
                    "installed": installed_on,
                    "message": f"تم تفعيل الإضافة بنجاح على: {' و '.join(installed_on)}! أغلق البرنامج وأعد تشغيله لتظهر لك.",
                },
                ensure_ascii=False,
            )
        except Exception as exc:
            return json.dumps(
                {"ok": False, "message": f"تعذر تثبيت الإضافة: {exc}"},
                ensure_ascii=False,
            )

    @Slot(result=str)
    def uninstallStreamDeckPlugin(self) -> str:
        removed = False
        for _, folder in self._streamdeck_targets():
            dst = folder / "com.nawwaf.aqim.sdPlugin"
            if dst.exists():
                shutil.rmtree(dst, ignore_errors=True)
                removed = True
        return json.dumps(
            {
                "ok": True,
                "removed": removed,
                "message": "تمت إزالة الإضافة بنجاح. أعد تشغيل برنامج Stream Dock لتطبيق التغيير."
                if removed
                else "الإضافة غير مثبّتة حالياً.",
            },
            ensure_ascii=False,
        )

    @Slot(result=str)
    def exportConfig(self) -> str:
        parent_widget = self.parent() if isinstance(self.parent(), QMainWindow) else None
        file_path, _ = QFileDialog.getSaveFileName(
            parent_widget,
            "تصدير نسخة احتياطية من إعدادات أَقِمْ",
            "aqim_settings_backup.json",
            "JSON Files (*.json)",
        )
        if not file_path:
            return json.dumps({"ok": False, "cancelled": True}, ensure_ascii=False)
        try:
            self._config.save(Path(file_path))
            return json.dumps(
                {"ok": True, "message": "تم تصدير النسخة الاحتياطية من إعداداتك بنجاح!"},
                ensure_ascii=False,
            )
        except Exception as exc:
            return json.dumps({"ok": False, "message": f"فشل التصدير: {exc}"}, ensure_ascii=False)

    @Slot(result=str)
    def importConfig(self) -> str:
        parent_widget = self.parent() if isinstance(self.parent(), QMainWindow) else None
        file_path, _ = QFileDialog.getOpenFileName(
            parent_widget,
            "استيراد إعدادات أَقِمْ",
            "",
            "JSON Files (*.json)",
        )
        if not file_path:
            return json.dumps({"ok": False, "cancelled": True}, ensure_ascii=False)
        try:
            raw = Path(file_path).read_text(encoding="utf-8")
            res = json.loads(self.saveConfig(raw))
            if res.get("ok"):
                return json.dumps(
                    {
                        "ok": True,
                        "config": res.get("config"),
                        "message": "تم استيراد إعداداتك وتطبيقها بنجاح!",
                    },
                    ensure_ascii=False,
                )
            return json.dumps({"ok": False, "message": "ملف الإعدادات غير صالح."}, ensure_ascii=False)
        except Exception as exc:
            return json.dumps({"ok": False, "message": f"فشل الاستيراد: {exc}"}, ensure_ascii=False)

    @Slot()
    def quitApp(self) -> None:
        self.quit_requested.emit()


class WebMainWindow(QMainWindow):
    """Main desktop window hosting the modern HTML/CSS/JS interface via QWebEngineView."""

    config_changed = Signal()
    test_preview_requested = Signal(str)
    dismiss_current_requested = Signal()
    refresh_times_requested = Signal()
    test_sound_requested = Signal(bool)
    test_discord_rpc_requested = Signal()
    quit_requested = Signal()

    def __init__(self, config: AppConfig) -> None:
        super().__init__()
        self._config = config
        self._apply_window_language()
        self.setMinimumSize(960, 660)
        self.resize(1240, 800)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.bridge = WebBridge(config, self)
        self.bridge.config_changed.connect(self._on_bridge_config_changed)
        self.bridge.test_preview_requested.connect(self.test_preview_requested.emit)
        self.bridge.dismiss_current_requested.connect(self.dismiss_current_requested.emit)
        self.bridge.refresh_times_requested.connect(self.refresh_times_requested.emit)
        self.bridge.test_sound_requested.connect(self.test_sound_requested.emit)
        self.bridge.test_discord_rpc_requested.connect(self.test_discord_rpc_requested.emit)
        self.bridge.quit_requested.connect(self.quit_requested.emit)

        self.web_view = QWebEngineView(self)
        self.web_view.page().setBackgroundColor(QColor("#0a1016"))
        settings = self.web_view.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.ScrollAnimatorEnabled, True)

        self._channel = QWebChannel(self.web_view.page())
        self._channel.registerObject("aqimBridge", self.bridge)
        self.web_view.page().setWebChannel(self._channel)

        index_path = WEB_DIR / "index.html"
        self.web_view.load(QUrl.fromLocalFile(str(index_path)))
        self.setCentralWidget(self.web_view)

    def _apply_window_language(self) -> None:
        is_en = getattr(self._config, "ui_language", "ar") == "en"
        self.setWindowTitle(
            "Aqim Overlay — Prayer Times for Gamers" if is_en else "أَقِمْ — تذكير الصلاة للاعبين"
        )
        self.setLayoutDirection(
            Qt.LayoutDirection.LeftToRight if is_en else Qt.LayoutDirection.RightToLeft
        )

    def _on_bridge_config_changed(self) -> None:
        self._apply_window_language()
        self.config_changed.emit()

    def load_from_config(self) -> None:
        self._apply_window_language()
        self.bridge.push_config()

    def update_snapshot(
        self,
        snap: PrayerSnapshot,
        source_label: str,
        city_name: str,
        prayed_today: Optional[set[str]] = None,
    ) -> None:
        self.bridge.push_snapshot(snap, source_label, city_name, prayed_today)

    def trigger_auto_update_check(self) -> None:
        if IS_STORE_PACKAGE:
            return
        if self._config.auto_check_updates and self._config.update_manifest_url.strip():
            self.bridge.checkForUpdates(self._config.update_manifest_url)

    def closeEvent(self, event) -> None:
        # Minimize to system tray so the gaming overlay keeps running quietly
        event.ignore()
        self.hide()
