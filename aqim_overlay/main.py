"""Main entrypoint and tray/timer coordinator for Aqim Overlay."""

from __future__ import annotations

import os
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, Optional

# Support running directly via `python main.py` from inside aqim_overlay/
_PACKAGE_PARENT = str(Path(__file__).resolve().parent.parent)
if _PACKAGE_PARENT not in sys.path:
    sys.path.insert(0, _PACKAGE_PARENT)

from PySide6.QtCore import QObject, QRectF, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QAction, QColor, QFont, QIcon, QPainter, QPainterPath, QPixmap
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from aqim_overlay.config import (
    ASSETS_DIR,
    IS_FROZEN,
    AppConfig,
    format_alert_message,
    pick_hadith_with_source,
)
from aqim_overlay.discord_rpc import DiscordRpcClient, build_discord_activity
from aqim_overlay.live_server import LiveStateServer
from aqim_overlay.overlay_widget import OverlayRenderState, OverlayWidget, format_countdown
from aqim_overlay.prayer_times import (
    AlertTracker,
    PrayerSnapshot,
    evaluate_prayer_state,
    get_day_prayer_times,
)
from aqim_overlay.sound import ensure_chimes, play_chime
from aqim_overlay.web_window import WebMainWindow
from aqim_overlay.win32_overlay import NativeHotkeyFilter, is_exclusive_fullscreen, set_windows_startup

_SINGLE_INSTANCE_KEY = "AqimPrayerOverlaySingleInstance"


def create_tray_icon() -> QIcon:
    """Draw a crisp emerald crescent tray icon programmatically."""
    pm = QPixmap(64, 64)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    bg = QPainterPath()
    bg.addRoundedRect(QRectF(4, 4, 56, 56), 16, 16)
    p.fillPath(bg, QColor(12, 24, 22))

    outer = QPainterPath()
    outer.addEllipse(QRectF(15, 14, 34, 34))
    inner = QPainterPath()
    inner.addEllipse(QRectF(23, 12, 30, 30))
    crescent = outer.subtracted(inner)
    p.fillPath(crescent, QColor(16, 185, 129))

    p.end()
    return QIcon(pm)


class TimesFetchWorker(QObject):
    finished = Signal(object, object, str, str)  # today_times, tomorrow_times, source, date_iso

    def __init__(self, target_date: date, config: AppConfig) -> None:
        super().__init__()
        self._date = target_date
        self._config = config

    def run(self) -> None:
        today_t, src = get_day_prayer_times(self._date, self._config, allow_network=True)
        tomorrow_t, _ = get_day_prayer_times(
            self._date + timedelta(days=1), self._config, allow_network=True
        )
        self.finished.emit(today_t, tomorrow_t, src, self._date.isoformat())


class AqimController(QObject):
    """Coordinates prayer schedule evaluation, overlay state, hotkeys, and tray."""

    def __init__(self, app: QApplication) -> None:
        super().__init__()
        self.app = app
        self.config = AppConfig.load()
        self.tracker = AlertTracker()

        self._loaded_date: Optional[date] = None
        self._today_times: Dict[str, datetime] = {}
        self._tomorrow_times: Dict[str, datetime] = {}
        self._source_label: str = "حساب فلكي محلي"
        self._last_snapshot: Optional[PrayerSnapshot] = None

        self._toast_until: Optional[datetime] = None
        self._preview_state: Optional[OverlayRenderState] = None
        self._preview_until: Optional[datetime] = None
        self._discord_test_until: Optional[datetime] = None
        self._fetch_thread: Optional[QThread] = None
        self._fetch_worker: Optional[TimesFetchWorker] = None

        ensure_chimes()

        self.overlay = OverlayWidget(self.config)
        self.settings = WebMainWindow(self.config)
        self.live_server = LiveStateServer(
            on_dismiss=lambda: QTimer.singleShot(0, self._dismiss_current),
            on_toggle=lambda: QTimer.singleShot(0, self._toggle_overlay),
        )
        self.live_server.start()

        self.discord_rpc = DiscordRpcClient()
        self.discord_rpc.start()

        # Wire settings signals
        self.settings.config_changed.connect(self._on_config_changed)
        self.settings.test_preview_requested.connect(self._on_test_preview)
        self.settings.dismiss_current_requested.connect(self._dismiss_current)
        self.settings.refresh_times_requested.connect(self._refresh_times_async)
        self.settings.test_sound_requested.connect(
            lambda urgent: play_chime(
                urgent=urgent,
                volume=self.config.sound_volume,
                profile=self.config.sound_profile,
            )
        )
        self.settings.test_discord_rpc_requested.connect(self._on_test_discord_rpc)
        self.settings.quit_requested.connect(self._quit_app)

        # Global hotkeys
        self.hotkey_filter = NativeHotkeyFilter()
        self.hotkey_filter.emitter.toggle_requested.connect(self._toggle_overlay)
        self.hotkey_filter.emitter.dismiss_requested.connect(self._dismiss_current)
        self.app.installNativeEventFilter(self.hotkey_filter)
        self.hotkey_filter.register_all(self.config.hotkey_toggle, self.config.hotkey_dismiss)

        # Tray icon
        self.tray = QSystemTrayIcon(create_tray_icon(), self)
        self.tray.setToolTip("أَقِمْ — تذكير الصلاة للاعبين")
        self.tray.activated.connect(self._on_tray_activated)
        self._build_tray_menu()
        self.tray.show()

        # Load offline times synchronously first for instant startup, then refresh online
        self._load_offline_times(date.today())
        self._refresh_times_async()

        self._tick_timer = QTimer(self)
        self._tick_timer.setInterval(1000)
        self._tick_timer.timeout.connect(self._tick)
        self._tick_timer.start()
        self._tick()

        if not self.config.start_minimized or not self.config.onboarding_completed:
            self.settings.show()

        # Check for remote updates quietly after startup
        QTimer.singleShot(4500, self.settings.trigger_auto_update_check)

    def _build_tray_menu(self) -> None:
        menu = QMenu()
        menu.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        act_open = QAction("فتح الإعدادات والمواقيت", menu)
        act_open.triggered.connect(self._show_settings)
        menu.addAction(act_open)

        self.act_toggle = QAction(f"إخفاء / إظهار الأوفرلاي ({self.config.hotkey_toggle})", menu)
        self.act_toggle.triggered.connect(self._toggle_overlay)
        menu.addAction(self.act_toggle)

        self.act_dismiss = QAction(f"صليت / إخفاء التنبيه الحالي ({self.config.hotkey_dismiss})", menu)
        self.act_dismiss.triggered.connect(self._dismiss_current)
        menu.addAction(self.act_dismiss)

        menu.addSeparator()

        act_test = QAction("تجربة تنبيه (الحق! 5 دقائق)", menu)
        act_test.triggered.connect(lambda: self._on_test_preview("iqamah_urgent"))
        menu.addAction(act_test)

        menu.addSeparator()

        act_quit = QAction("خروج", menu)
        act_quit.triggered.connect(self._quit_app)
        menu.addAction(act_quit)

        self.tray.setContextMenu(menu)

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self._show_settings()

    def _show_settings(self) -> None:
        self.settings.show()
        self.settings.raise_()
        self.settings.activateWindow()

    def _load_offline_times(self, target_date: date) -> None:
        self._loaded_date = target_date
        self._today_times, self._source_label = get_day_prayer_times(
            target_date, self.config, allow_network=False
        )
        self._tomorrow_times, _ = get_day_prayer_times(
            target_date + timedelta(days=1), self.config, allow_network=False
        )

    def _refresh_times_async(self) -> None:
        if self._fetch_thread is not None and self._fetch_thread.isRunning():
            return
        today = date.today()
        self._fetch_thread = QThread(self)
        self._fetch_worker = TimesFetchWorker(today, self.config)
        self._fetch_worker.moveToThread(self._fetch_thread)
        self._fetch_thread.started.connect(self._fetch_worker.run)
        self._fetch_worker.finished.connect(self._on_times_fetched)
        self._fetch_worker.finished.connect(self._fetch_thread.quit)
        self._fetch_worker.finished.connect(self._fetch_worker.deleteLater)
        self._fetch_thread.finished.connect(self._cleanup_fetch_thread)
        self._fetch_thread.start()

    def _cleanup_fetch_thread(self) -> None:
        if self._fetch_thread is not None:
            self._fetch_thread.deleteLater()
            self._fetch_thread = None
            self._fetch_worker = None

    def _on_times_fetched(
        self, today_t: dict, tomorrow_t: dict, source: str, date_iso: str
    ) -> None:
        self._loaded_date = date.fromisoformat(date_iso)
        self._today_times = today_t
        self._tomorrow_times = tomorrow_t
        self._source_label = source
        self._tick()

    def _on_config_changed(self) -> None:
        self.overlay.update_config(self.config)
        # Re-register custom global hotkeys immediately & refresh tray labels
        self.hotkey_filter.register_all(self.config.hotkey_toggle, self.config.hotkey_dismiss)
        if not self.config.discord_rpc_enabled:
            self._discord_test_until = None
            self.discord_rpc.clear()
        is_en = getattr(self.config, "ui_language", "ar") == "en"
        self.act_toggle.setText(
            f"Toggle Overlay ({self.config.hotkey_toggle})"
            if is_en
            else f"إخفاء / إظهار الأوفرلاي ({self.config.hotkey_toggle})"
        )
        self.act_dismiss.setText(
            f"Prayed / Dismiss Alert ({self.config.hotkey_dismiss})"
            if is_en
            else f"صليت / إخفاء التنبيه الحالي ({self.config.hotkey_dismiss})"
        )
        # Recompute offline immediately & refresh online if enabled
        self._load_offline_times(date.today())
        self._refresh_times_async()

        # Apply Windows startup setting
        if IS_FROZEN:
            startup_cmd = f'"{Path(sys.executable).resolve()}"'
        else:
            pythonw = Path(sys.executable).with_name("pythonw.exe")
            exe = str(pythonw if pythonw.exists() else Path(sys.executable))
            script = str(Path(__file__).resolve())
            startup_cmd = f'"{exe}" "{script}"'
        set_windows_startup(self.config.startup_with_windows, startup_cmd)

        self._tick()

    def _toggle_overlay(self) -> None:
        self.config.overlay_enabled = not self.config.overlay_enabled
        self.config.save()
        self.settings.load_from_config()
        self._tick()

    def _dismiss_current(self) -> None:
        if self._preview_state is not None:
            self._preview_state = None
            self._preview_until = None
        if self._last_snapshot is not None:
            self.tracker.dismiss_prayer(
                self._last_snapshot.cycle_date, self._last_snapshot.focus_prayer
            )
            self._toast_until = None
        self._tick()

    def _on_test_discord_rpc(self) -> None:
        self._discord_test_until = datetime.now() + timedelta(seconds=15)
        self.discord_rpc.set_activity(
            build_discord_activity(self._last_snapshot, self.config, force_test=True)
        )

    def _on_test_preview(self, kind: str) -> None:
        if kind == "clear":
            self._preview_state = None
            self._preview_until = None
            self._tick()
            return

        lang = getattr(self.config, "ui_language", "ar")
        is_en = lang == "en"
        prayer_ar = "Asr" if is_en else "العصر"
        if kind == "pre_adhan":
            badge, msg = format_alert_message("pre_adhan", prayer_ar, 5, self.config.message_tone, lang=lang)
            hadith_txt, hadith_src = pick_hadith_with_source("pre_adhan", prayer_ar, lang=lang)
            self._preview_state = OverlayRenderState(
                mode="card",
                urgency="warning",
                badge_text=badge,
                message_text=msg,
                prayer_ar=prayer_ar,
                countdown_text="05:00",
                sub_label="Preview • Until Adhan" if is_en else "معاينة • متبقي على الأذان",
                progress_ratio=0.0,
                hadith_text=hadith_txt,
                hadith_source=hadith_src,
            )
            urgent_sound = False
        elif kind == "adhan":
            badge, msg = format_alert_message("adhan", prayer_ar, 0, self.config.message_tone, lang=lang)
            hadith_txt, hadith_src = pick_hadith_with_source("adhan", prayer_ar, lang=lang)
            self._preview_state = OverlayRenderState(
                mode="card",
                urgency="warning",
                badge_text=badge,
                message_text=msg,
                prayer_ar=prayer_ar,
                countdown_text="19:45",
                sub_label="Preview • Until Iqamah" if is_en else "معاينة • متبقي على الإقامة",
                progress_ratio=0.05,
                hadith_text=hadith_txt,
                hadith_source=hadith_src,
            )
            urgent_sound = False
        elif kind == "pill":
            self._preview_state = OverlayRenderState(
                mode="pill",
                urgency="calm",
                badge_text="",
                message_text="",
                prayer_ar=prayer_ar,
                countdown_text="18:25",
                sub_label="Mini Pill Preview" if is_en else "معاينة الشريط المصغّر",
                progress_ratio=0.35,
            )
            urgent_sound = False
        else:  # "iqamah_urgent"
            badge, msg = format_alert_message("iqamah_urgent", prayer_ar, 5, self.config.message_tone, lang=lang)
            hadith_txt, hadith_src = pick_hadith_with_source("iqamah_urgent", prayer_ar, lang=lang)
            self._preview_state = OverlayRenderState(
                mode="card",
                urgency="urgent",
                badge_text=badge,
                message_text=msg,
                prayer_ar=prayer_ar,
                countdown_text="04:58",
                sub_label="Preview • Last 5 minutes" if is_en else "معاينة • آخر 5 دقائق",
                progress_ratio=0.75,
                hadith_text=hadith_txt,
                hadith_source=hadith_src,
            )
            urgent_sound = True

        self._preview_until = datetime.now() + timedelta(seconds=10)
        if self.config.sound_enabled:
            play_chime(
                urgent=urgent_sound,
                volume=self.config.sound_volume,
                profile=self.config.sound_profile,
            )
        self._tick()
        if self.config.overlay_enabled and kind != "pill":
            self.overlay.replay_island_animation()

    def _tick(self) -> None:
        now = datetime.now()
        today = now.date()
        if self._loaded_date != today:
            self.tracker.prune_old(today)
            self._load_offline_times(today)
            self._refresh_times_async()

        snapshot, triggered = evaluate_prayer_state(
            now=now,
            today_times=self._today_times,
            tomorrow_times=self._tomorrow_times,
            config=self.config,
            tracker=self.tracker,
        )
        self._last_snapshot = snapshot

        _, _, _, city_name = self.config.active_location()
        today_iso = today.isoformat()
        prayed_today = {
            pkey for (d_iso, pkey) in self.tracker._dismissed_cycles if d_iso == today_iso
        }
        self.settings.update_snapshot(snapshot, self._source_label, city_name, prayed_today)

        if triggered is not None:
            self._toast_until = now + timedelta(seconds=self.config.toast_duration_sec)
            if self.config.sound_enabled and self.config.overlay_enabled:
                is_urgent = triggered in ("iqamah_now", "pre_iqamah:5", "pre_iqamah:2")
                play_chime(
                    urgent=is_urgent,
                    volume=self.config.sound_volume,
                    profile=self.config.sound_profile,
                )
            if (
                self.config.overlay_enabled
                and self.config.windows_notification_on_fullscreen
                and is_exclusive_fullscreen()
            ):
                self.tray.showMessage(
                    snapshot.badge_text,
                    snapshot.message_text,
                    QSystemTrayIcon.MessageIcon.Information,
                    8000,
                )

        # Update Discord Rich Presence (auto-active around prayer time, auto-clears after)
        if self._discord_test_until is not None and now < self._discord_test_until:
            self.discord_rpc.set_activity(
                build_discord_activity(snapshot, self.config, force_test=True)
            )
        else:
            self._discord_test_until = None
            self.discord_rpc.set_activity(build_discord_activity(snapshot, self.config))

        # Preview override takes precedence for testing
        if self._preview_state is not None:
            if self._preview_until and now < self._preview_until:
                if self.config.overlay_enabled:
                    self.overlay.set_render_state(self._preview_state)
                    self._push_live_server_state(snapshot, self._preview_state, city_name)
                    return
            else:
                self._preview_state = None
                self._preview_until = None

        if not self.config.overlay_enabled:
            self.overlay.set_render_state(None)
            self._push_live_server_state(snapshot, None, city_name)
            return

        render_state = self._resolve_overlay_state(now, snapshot)
        self.overlay.set_render_state(render_state)
        self._push_live_server_state(snapshot, render_state, city_name)

    def _push_live_server_state(
        self,
        snap: PrayerSnapshot,
        render_state: Optional[OverlayRenderState],
        city_name: str,
    ) -> None:
        if render_state is not None:
            self.live_server.update_state(
                {
                    "visible": True,
                    "overlay_enabled": self.config.overlay_enabled,
                    "is_dismissed": snap.is_dismissed,
                    "mode": render_state.mode,
                    "urgency": render_state.urgency,
                    "badge_text": render_state.badge_text or f"🕌 {render_state.prayer_ar}",
                    "message_text": render_state.message_text,
                    "prayer_ar": render_state.prayer_ar,
                    "countdown_text": render_state.countdown_text,
                    "sub_label": render_state.sub_label or snap.target_label,
                    "progress_ratio": render_state.progress_ratio,
                    "next_adhan_ar": snap.next_adhan_ar,
                    "next_adhan_countdown": format_countdown(snap.seconds_to_next_adhan),
                    "city_name": city_name,
                    "phase": snap.phase,
                    "theme": self.config.theme,
                    "opacity": self.config.opacity,
                    "lang": getattr(self.config, "ui_language", "ar"),
                }
            )
        else:
            self.live_server.update_state(
                {
                    "visible": False,
                    "overlay_enabled": self.config.overlay_enabled,
                    "is_dismissed": snap.is_dismissed,
                    "mode": "pill",
                    "urgency": snap.urgency,
                    "badge_text": snap.badge_text,
                    "message_text": snap.message_text,
                    "prayer_ar": snap.focus_prayer_ar,
                    "countdown_text": format_countdown(snap.seconds_remaining),
                    "sub_label": snap.target_label,
                    "progress_ratio": snap.progress_ratio,
                    "next_adhan_ar": snap.next_adhan_ar,
                    "next_adhan_countdown": format_countdown(snap.seconds_to_next_adhan),
                    "city_name": city_name,
                    "phase": snap.phase,
                    "theme": self.config.theme,
                    "opacity": self.config.opacity,
                    "lang": getattr(self.config, "ui_language", "ar"),
                }
            )

    def _resolve_overlay_state(
        self, now: datetime, snap: PrayerSnapshot
    ) -> Optional[OverlayRenderState]:
        mode = self.config.display_mode
        toast_active = self._toast_until is not None and now < self._toast_until

        if snap.is_dismissed:
            if mode == "always_pill":
                return OverlayRenderState(
                    mode="pill",
                    urgency="calm",
                    badge_text="",
                    message_text="",
                    prayer_ar=snap.next_adhan_ar,
                    countdown_text=format_countdown(snap.seconds_to_next_adhan),
                    sub_label="",
                    progress_ratio=0.0,
                )
            return None

        in_sticky_iqamah = (
            snap.phase in ("iqamah_urgent", "iqamah_now")
            and self.config.sticky_last_minutes > 0
            and snap.seconds_remaining <= self.config.sticky_last_minutes * 60
        )

        show_card = False
        if mode == "toast_only":
            show_card = toast_active
        elif mode == "smart":
            show_card = toast_active or in_sticky_iqamah or snap.phase == "adhan"
        elif mode == "always_pill":
            show_card = toast_active or in_sticky_iqamah or snap.phase == "adhan"

        if show_card:
            lang = getattr(self.config, "ui_language", "ar")
            hadith_txt, hadith_src = pick_hadith_with_source(snap.phase, snap.focus_prayer_ar, lang=lang)
            return OverlayRenderState(
                mode="card",
                urgency=snap.urgency,
                badge_text=snap.badge_text,
                message_text=snap.message_text,
                prayer_ar=snap.focus_prayer_ar,
                countdown_text=format_countdown(snap.seconds_remaining),
                sub_label=snap.target_label,
                progress_ratio=snap.progress_ratio,
                hadith_text=hadith_txt,
                hadith_source=hadith_src,
            )

        if mode == "always_pill":
            return OverlayRenderState(
                mode="pill",
                urgency=snap.urgency if snap.phase != "idle" else "calm",
                badge_text="",
                message_text="",
                prayer_ar=snap.focus_prayer_ar,
                countdown_text=format_countdown(snap.seconds_remaining),
                sub_label="",
                progress_ratio=0.0,
            )

        return None

    def _quit_app(self) -> None:
        self._tick_timer.stop()
        self.hotkey_filter.unregister_all()
        if self._fetch_thread is not None and self._fetch_thread.isRunning():
            self._fetch_thread.quit()
            self._fetch_thread.wait(6000)
        self.live_server.stop()
        self.discord_rpc.clear()
        self.discord_rpc.stop()
        self.tray.hide()
        self.overlay.close()
        self.app.quit()


def _acquire_single_instance() -> Optional[QLocalServer]:
    probe = QLocalSocket()
    probe.connectToServer(_SINGLE_INSTANCE_KEY)
    if probe.waitForConnected(250):
        probe.write(b"SHOW")
        probe.waitForBytesWritten(250)
        probe.disconnectFromServer()
        return None

    QLocalServer.removeServer(_SINGLE_INSTANCE_KEY)
    server = QLocalServer()
    server.listen(_SINGLE_INSTANCE_KEY)
    return server


def main() -> int:
    os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")
    app = QApplication(sys.argv)
    app.setApplicationName("AqimOverlay")
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    app.setFont(QFont("Segoe UI", 10))
    app.setQuitOnLastWindowClosed(False)
    ico_path = ASSETS_DIR / "aqim.ico"
    if ico_path.exists():
        app.setWindowIcon(QIcon(str(ico_path)))

    server = _acquire_single_instance()
    if server is None:
        return 0

    controller = AqimController(app)

    def _on_new_instance_connection() -> None:
        sock = server.nextPendingConnection()
        if sock is not None:
            sock.waitForReadyRead(200)
            sock.close()
            controller._show_settings()

    server.newConnection.connect(_on_new_instance_connection)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
