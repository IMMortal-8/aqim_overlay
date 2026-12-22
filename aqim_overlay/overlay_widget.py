"""Frameless, click-through, non-activating gaming HUD overlay widget."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Optional

from PySide6.QtCore import QElapsedTimer, QEasingCurve, QPropertyAnimation, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QFont,
    QGuiApplication,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import QWidget

from aqim_overlay.config import AppConfig
from aqim_overlay.island import PAD as ISLAND_PAD, WINDOW as ISLAND_WINDOW, IslandEngine
from aqim_overlay.win32_overlay import (
    apply_click_through_no_activate,
    is_exclusive_fullscreen,
    keep_topmost_no_activate,
)


@dataclass
class OverlayRenderState:
    mode: str  # "pill" | "card"
    urgency: str  # "calm" | "warning" | "urgent"
    badge_text: str
    message_text: str
    prayer_ar: str
    countdown_text: str
    sub_label: str
    progress_ratio: float  # 0.0 .. 1.0
    hadith_text: str = ""
    hadith_source: str = ""


def _clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def _ease_out_cubic(x: float) -> float:
    x = _clamp(x)
    return 1.0 - (1.0 - x) ** 3


def _ease_out_back(x: float, overshoot: float = 1.25) -> float:
    x = _clamp(x)
    c1 = overshoot
    c3 = c1 + 1.0
    return 1.0 + c3 * ((x - 1.0) ** 3) + c1 * ((x - 1.0) ** 2)


_SCALE_FACTORS = {
    "small": 0.86,
    "medium": 1.0,
    "large": 1.18,
}

_THEMES = {
    "glass_dark": {
        "bg_top": QColor(15, 20, 28, 228),
        "bg_bottom": QColor(10, 14, 20, 236),
        "border": QColor(255, 255, 255, 34),
        "text_primary": QColor(244, 247, 250),
        "text_secondary": QColor(176, 189, 204),
        "text_muted": QColor(122, 136, 152),
        "track_bg": QColor(255, 255, 255, 24),
    },
    "emerald_night": {
        "bg_top": QColor(10, 28, 24, 232),
        "bg_bottom": QColor(7, 19, 17, 240),
        "border": QColor(52, 211, 153, 55),
        "text_primary": QColor(240, 253, 248),
        "text_secondary": QColor(167, 218, 200),
        "text_muted": QColor(110, 168, 148),
        "track_bg": QColor(255, 255, 255, 24),
    },
    "minimal": {
        "bg_top": QColor(18, 20, 24, 175),
        "bg_bottom": QColor(14, 16, 20, 185),
        "border": QColor(255, 255, 255, 22),
        "text_primary": QColor(248, 250, 252),
        "text_secondary": QColor(195, 203, 214),
        "text_muted": QColor(135, 145, 158),
        "track_bg": QColor(255, 255, 255, 20),
    },
    "royal_gold": {
        "bg_top": QColor(26, 22, 14, 236),
        "bg_bottom": QColor(16, 13, 8, 242),
        "border": QColor(217, 176, 86, 75),
        "text_primary": QColor(254, 249, 235),
        "text_secondary": QColor(225, 205, 160),
        "text_muted": QColor(168, 148, 108),
        "track_bg": QColor(255, 240, 200, 24),
    },
    "cyber_purple": {
        "bg_top": QColor(22, 14, 38, 232),
        "bg_bottom": QColor(13, 9, 26, 240),
        "border": QColor(168, 85, 247, 72),
        "text_primary": QColor(248, 244, 255),
        "text_secondary": QColor(206, 186, 238),
        "text_muted": QColor(146, 124, 186),
        "track_bg": QColor(220, 190, 255, 24),
    },
}

_ACCENTS = {
    "calm": QColor(16, 185, 129),      # Emerald
    "warning": QColor(245, 158, 11),   # Amber / Gold
    "urgent": QColor(239, 68, 68),     # Coral Red
}


def format_countdown(seconds: int) -> str:
    seconds = max(0, int(seconds))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h > 0:
        return f"{h:d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


class OverlayWidget(QWidget):
    """Lightweight click-through HUD overlay rendered smoothly with QPainter."""

    def __init__(self, config: AppConfig) -> None:
        super().__init__(None)
        self._config = config
        self._state: Optional[OverlayRenderState] = None
        self._target_visible = False

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self._fade_anim = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade_anim.setDuration(240)
        self._fade_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._fade_anim.finished.connect(self._on_fade_finished)

        # Apple-style spring-driven Dynamic Island
        self._island = IslandEngine()
        self._island_clock = QElapsedTimer()
        self._island_timer = QTimer(self)
        self._island_timer.setInterval(16)
        self._island_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._island_timer.timeout.connect(self._on_island_tick)

        # Responsive topmost refresh while visible (helps stay above FSO / borderless games)
        self._topmost_timer = QTimer(self)
        self._topmost_timer.setInterval(500)
        self._topmost_timer.timeout.connect(self._refresh_topmost)

        self.setWindowOpacity(0.0)
        self._update_geometry_from_config()

    def _is_dynamic_island_active(self) -> bool:
        return (
            self._state is not None
            and (
                (self._state.mode == "card" and getattr(self._config, "card_style", "classic") == "dynamic_island")
                or (self._state.mode == "pill" and getattr(self._config, "pill_style", "capsule") == "dynamic_island")
            )
        )

    def _on_island_tick(self) -> None:
        dt = self._island_clock.restart() / 1000.0
        alive = self._island.tick(dt)
        if not alive and not self._target_visible:
            self._island_timer.stop()
            self.hide()
            return
        if self.isVisible():
            self.update()

    def _start_island(self) -> None:
        self._fade_anim.stop()
        self.setWindowOpacity(self._config.opacity)
        self._island.compact_only = bool(self._state is not None and self._state.mode == "pill")
        self._island.open()
        if self._state is not None:
            self._island.key = self._island_key(self._state)
        self._island_clock.start()
        if not self._island_timer.isActive():
            self._island_timer.start()

    @staticmethod
    def _island_key(state: "OverlayRenderState") -> str:
        return f"{state.urgency}|{state.hadith_text}|{state.prayer_ar}"

    def replay_island_animation(self) -> None:
        """Replay the full dot -> capsule -> expanded animation."""
        if not self._is_dynamic_island_active():
            return
        self._target_visible = True
        self._update_geometry_from_config()
        if not self.isVisible():
            self.show()
            apply_click_through_no_activate(int(self.winId()))
        self._island.reset()
        self._start_island()
        if not self._topmost_timer.isActive():
            self._topmost_timer.start()

    def update_config(self, config: AppConfig) -> None:
        prev_style = getattr(self._config, "card_style", "classic")
        self._config = config
        self._update_geometry_from_config()
        if self._target_visible:
            self.setWindowOpacity(self._config.opacity)
            if self._is_dynamic_island_active() and prev_style != "dynamic_island":
                self._start_island()
            elif not self._is_dynamic_island_active():
                self._island_timer.stop()
                self._island.reset()
        self.update()

    def set_render_state(self, state: Optional[OverlayRenderState]) -> None:
        if state is None:
            self.hide_smooth()
            return
        was_island = self._is_dynamic_island_active()
        mode_changed = self._state is None or self._state.mode != state.mode
        self._state = state
        is_island = self._is_dynamic_island_active()
        if mode_changed:
            self._update_geometry_from_config()
        if is_island and not was_island and self._target_visible:
            self._start_island()
        elif not is_island and was_island:
            self._island_timer.stop()
            self._island.reset()
        elif is_island and self._target_visible:
            if mode_changed:
                self._island.compact_only = state.mode == "pill"
                (self._island.compact if state.mode == "pill" else self._island.expand)()
            self._island.notify(self._island_key(state))
        self.show_smooth()
        self.update()

    def show_smooth(self) -> None:
        if self._target_visible:
            return
        self._target_visible = True
        self._update_geometry_from_config()
        if not self.isVisible():
            self.setWindowOpacity(0.0)
            self.show()
            apply_click_through_no_activate(int(self.winId()))
        if self._is_dynamic_island_active():
            self._start_island()
        else:
            self._fade_anim.stop()
            self._fade_anim.setStartValue(self.windowOpacity())
            self._fade_anim.setEndValue(self._config.opacity)
            self._fade_anim.start()
        if not self._topmost_timer.isActive():
            self._topmost_timer.start()

    def hide_smooth(self) -> None:
        if not (self._target_visible or self.isVisible()):
            return
        self._target_visible = False
        self._topmost_timer.stop()
        if self._is_dynamic_island_active() and self.isVisible():
            self._island.close()
            if not self._island_timer.isActive():
                self._island_clock.start()
                self._island_timer.start()
            return
        self._island_timer.stop()
        self._fade_anim.stop()
        self._fade_anim.setStartValue(self.windowOpacity())
        self._fade_anim.setEndValue(0.0)
        self._fade_anim.start()

    def _on_fade_finished(self) -> None:
        if not self._target_visible and self.windowOpacity() <= 0.01:
            self.hide()

    def _refresh_topmost(self) -> None:
        if self.isVisible() and self._target_visible:
            keep_topmost_no_activate(int(self.winId()))

    def showEvent(self, event) -> None:
        super().showEvent(event)
        apply_click_through_no_activate(int(self.winId()))

    def _scale(self) -> float:
        return _SCALE_FACTORS.get(self._config.scale, 1.0)

    def _select_target_screen(self):
        screens = QGuiApplication.screens()
        if not screens:
            return QGuiApplication.primaryScreen()
        idx = int(getattr(self._config, "monitor_index", -1))
        if 0 <= idx < len(screens):
            return screens[idx]
        # Auto mode: if primary screen is in exclusive fullscreen and a 2nd monitor exists,
        # automatically place the overlay on the secondary monitor so it remains visible!
        if (
            getattr(self._config, "fallback_to_secondary_monitor", True)
            and len(screens) > 1
            and is_exclusive_fullscreen()
        ):
            primary = QGuiApplication.primaryScreen()
            for scr in screens:
                if scr != primary:
                    return scr
        return QGuiApplication.primaryScreen()

    def _update_geometry_from_config(self) -> None:
        s = self._scale()
        mode = self._state.mode if self._state else "pill"
        if mode == "pill":
            p_style = getattr(self._config, "pill_style", "capsule")
            if p_style == "dynamic_island":
                w = int(round(ISLAND_WINDOW[0] * s))
                h = int(round(ISLAND_WINDOW[1] * s))
            elif p_style == "compact_orb":
                w = int(round(98 * s))
                h = int(round(98 * s))
            elif p_style == "hud_bar":
                w = int(round(234 * s))
                h = int(round(42 * s))
            elif p_style == "floating_text":
                w = int(round(210 * s))
                h = int(round(38 * s))
            else:
                w = int(round(220 * s))
                h = int(round(44 * s))
        else:
            c_style = getattr(self._config, "card_style", "classic")
            if c_style == "dynamic_island":
                w = int(round(ISLAND_WINDOW[0] * s))
                h = int(round(ISLAND_WINDOW[1] * s))
            elif c_style == "banner_slim":
                w = int(round(430 * s))
                h = int(round(88 * s))
            elif c_style == "ring_badge":
                w = int(round(384 * s))
                h = int(round(126 * s))
            elif c_style == "cyber_hud":
                w = int(round(384 * s))
                h = int(round(134 * s))
            else:
                w = int(round(376 * s))
                h = int(round(134 * s))

        self.setFixedSize(w, h)

        screen = self._select_target_screen()
        if screen is None:
            return
        # Use full screen geometry so overlay sits cleanly in borderless games too
        geo = screen.geometry()
        mx = int(self._config.margin_x)
        my = int(self._config.margin_y)
        # Compensate for the 16*s transparent glow/overshoot padding on Dynamic Island
        if self._is_dynamic_island_active():
            pad_comp = int(round(ISLAND_PAD * s))
            mx -= pad_comp
            my -= pad_comp
        pos = self._config.position

        if pos == "top_left":
            x = geo.left() + mx
            y = geo.top() + my
        elif pos == "bottom_right":
            x = geo.right() - w - mx + 1
            y = geo.bottom() - h - my + 1
        elif pos == "bottom_left":
            x = geo.left() + mx
            y = geo.bottom() - h - my + 1
        elif pos == "top_center":
            x = geo.left() + (geo.width() - w) // 2
            y = geo.top() + my
        else:  # "top_right"
            x = geo.right() - w - mx + 1
            y = geo.top() + my

        self.move(x, y)

    def paintEvent(self, event) -> None:
        if self._state is None:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        theme = _THEMES.get(self._config.theme, _THEMES["glass_dark"])
        accent = _ACCENTS.get(self._state.urgency, _ACCENTS["calm"])
        s = self._scale()

        if self._is_dynamic_island_active():
            self._island.paint(
                painter,
                self.width(),
                self.height(),
                s,
                self._config.position,
                accent,
                self._config.theme,
                self._state,
                getattr(self._config, "ui_language", "ar") == "en",
                getattr(self._config, "hotkey_dismiss", "Ctrl+Alt+S") or "Ctrl+Alt+S",
            )
            return

        rect = QRectF(1.5, 1.5, self.width() - 3.0, self.height() - 3.0)
        c_style = getattr(self._config, "card_style", "classic")
        p_style = getattr(self._config, "pill_style", "capsule")

        if self._state.mode == "pill":
            if p_style == "compact_orb":
                radius = self.height() / 2.0
            elif p_style == "hud_bar":
                radius = 5.0 * s
            elif p_style == "floating_text":
                radius = 12.0 * s
            else:
                radius = self.height() / 2.0
        else:
            if c_style == "cyber_hud":
                radius = 5.0 * s
            elif c_style == "banner_slim":
                radius = self.height() / 2.0
            elif c_style == "ring_badge":
                radius = 22.0 * s
            else:
                radius = 14.0 * s

        # Card background gradient (floating_text uses ultra-minimal translucent shadow)
        grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
        if self._state.mode == "pill" and p_style == "floating_text":
            grad.setColorAt(0.0, QColor(8, 12, 18, 130))
            grad.setColorAt(1.0, QColor(8, 12, 18, 130))
        else:
            grad.setColorAt(0.0, theme["bg_top"])
            grad.setColorAt(1.0, theme["bg_bottom"])

        bg_path = QPainterPath()
        bg_path.addRoundedRect(rect, radius, radius)
        painter.fillPath(bg_path, grad)

        # Subtle colored border glow on urgent/warning states
        border_color = QColor(theme["border"])
        if self._state.urgency == "urgent":
            border_color = QColor(accent.red(), accent.green(), accent.blue(), 160)
        elif self._state.urgency == "warning":
            border_color = QColor(accent.red(), accent.green(), accent.blue(), 110)

        if not (self._state.mode == "pill" and p_style == "floating_text"):
            painter.setPen(QPen(border_color, 1.35))
            painter.drawPath(bg_path)

        if self._state.mode == "pill":
            if p_style == "compact_orb":
                self._paint_pill_orb(painter, rect, theme, accent, s)
            elif p_style == "hud_bar":
                self._paint_pill_hud(painter, rect, theme, accent, s)
            elif p_style == "floating_text":
                self._paint_pill_floating(painter, rect, theme, accent, s)
            else:
                self._paint_pill(painter, rect, theme, accent, s)
        else:
            if c_style == "ring_badge":
                self._paint_card_ring(painter, rect, theme, accent, s)
            elif c_style == "cyber_hud":
                self._paint_card_cyber(painter, rect, theme, accent, s)
            elif c_style == "banner_slim":
                self._paint_card_banner(painter, rect, theme, accent, s)
            else:
                self._paint_card(painter, rect, theme, accent, s)

    def _draw_crescent_dot(self, painter: QPainter, cx: float, cy: float, r: float, color: QColor) -> None:
        outer = QPainterPath()
        outer.addEllipse(QRectF(cx - r, cy - r, r * 2, r * 2))
        inner = QPainterPath()
        inner.addEllipse(QRectF(cx - r * 0.42, cy - r * 0.95, r * 1.75, r * 1.75))
        crescent = outer.subtracted(inner)
        painter.fillPath(crescent, color)

    def _paint_pill(
        self,
        painter: QPainter,
        rect: QRectF,
        theme: dict,
        accent: QColor,
        s: float,
    ) -> None:
        # Crescent icon on the right (RTL start)
        icon_x = rect.right() - 20.0 * s
        icon_y = rect.center().y()
        self._draw_crescent_dot(painter, icon_x, icon_y, 7.5 * s, accent)

        # Prayer name in middle-right
        name_font = QFont("Segoe UI", int(round(10.5 * s)), QFont.Weight.DemiBold)
        painter.setFont(name_font)
        painter.setPen(theme["text_primary"])
        name_rect = QRectF(rect.left() + 92 * s, rect.top(), rect.width() - 126 * s, rect.height())
        painter.drawText(
            name_rect,
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
            self._state.prayer_ar,
        )

        # Countdown pill on the left
        timer_font = QFont("Segoe UI", int(round(11 * s)), QFont.Weight.Bold)
        painter.setFont(timer_font)
        painter.setPen(accent)
        timer_rect = QRectF(rect.left() + 14 * s, rect.top(), 78 * s, rect.height())
        painter.drawText(
            timer_rect,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            self._state.countdown_text,
        )

    def _paint_card(
        self,
        painter: QPainter,
        rect: QRectF,
        theme: dict,
        accent: QColor,
        s: float,
    ) -> None:
        # Accent stripe on right edge (RTL visual anchor)
        stripe_w = 4.0 * s
        stripe_rect = QRectF(
            rect.right() - stripe_w - 6.0 * s,
            rect.top() + 14.0 * s,
            stripe_w,
            rect.height() - 28.0 * s,
        )
        stripe_path = QPainterPath()
        stripe_path.addRoundedRect(stripe_rect, stripe_w / 2.0, stripe_w / 2.0)
        painter.fillPath(stripe_path, accent)

        content_right = stripe_rect.left() - 10.0 * s
        content_left = rect.left() + 14.0 * s

        # Top row: Badge title (right) + Large Countdown (left)
        badge_font = QFont("Segoe UI", int(round(11 * s)), QFont.Weight.Bold)
        painter.setFont(badge_font)
        painter.setPen(accent)
        badge_rect = QRectF(content_left + 84 * s, rect.top() + 11 * s, content_right - content_left - 84 * s, 24 * s)
        painter.drawText(
            badge_rect,
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
            self._state.badge_text,
        )

        timer_font = QFont("Segoe UI", int(round(15 * s)), QFont.Weight.Bold)
        painter.setFont(timer_font)
        painter.setPen(theme["text_primary"])
        timer_rect = QRectF(content_left, rect.top() + 9 * s, 82 * s, 28 * s)
        painter.drawText(
            timer_rect,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            self._state.countdown_text,
        )

        # Middle row: Friendly body message / Quranic verse / Hadith
        msg_font = QFont("Segoe UI", int(round(9.3 * s)), QFont.Weight.Normal)
        painter.setFont(msg_font)
        painter.setPen(theme["text_secondary"])
        msg_rect = QRectF(content_left, rect.top() + 40 * s, content_right - content_left, 48 * s)
        painter.drawText(
            msg_rect,
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap,
            self._state.message_text,
        )

        # Progress bar (shown when progress_ratio > 0, i.e., between Adhan & Iqamah)
        bar_y = rect.bottom() - 27 * s
        bar_w = content_right - content_left
        bar_h = 4.0 * s
        if self._state.progress_ratio > 0.0:
            track_rect = QRectF(content_left, bar_y, bar_w, bar_h)
            track_path = QPainterPath()
            track_path.addRoundedRect(track_rect, bar_h / 2.0, bar_h / 2.0)
            painter.fillPath(track_path, theme["track_bg"])

            remaining_ratio = max(0.04, 1.0 - self._state.progress_ratio)
            fill_w = bar_w * remaining_ratio
            fill_rect = QRectF(content_right - fill_w, bar_y, fill_w, bar_h)
            fill_path = QPainterPath()
            fill_path.addRoundedRect(fill_rect, bar_h / 2.0, bar_h / 2.0)
            painter.fillPath(fill_path, accent)

        # Footer row: Sub-label (right) + Hotkey hint (left)
        foot_font = QFont("Segoe UI", int(round(8 * s)), QFont.Weight.Normal)
        painter.setFont(foot_font)
        painter.setPen(theme["text_muted"])
        foot_rect = QRectF(content_left, rect.bottom() - 21 * s, content_right - content_left, 16 * s)
        painter.drawText(
            foot_rect,
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
            self._state.sub_label,
        )
        dismiss_hk = getattr(self._config, "hotkey_dismiss", "Ctrl+Alt+S") or "Ctrl+Alt+S"
        is_en = getattr(self._config, "ui_language", "ar") == "en"
        painter.drawText(
            foot_rect,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            f"{dismiss_hk} to dismiss" if is_en else f"{dismiss_hk} للإخفاء",
        )

    # ---------- Additional Pill Styles ----------
    def _paint_pill_orb(
        self, painter: QPainter, rect: QRectF, theme: dict, accent: QColor, s: float
    ) -> None:
        ring_rect = rect.adjusted(6.5 * s, 6.5 * s, -6.5 * s, -6.5 * s)
        painter.setPen(QPen(theme["track_bg"], 4.0 * s))
        painter.drawEllipse(ring_rect)

        pen = QPen(accent, 4.0 * s)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        span_deg = int(round(360 * max(0.22, 1.0 - self._state.progress_ratio)))
        painter.drawArc(ring_rect, 90 * 16, -span_deg * 16)

        painter.setFont(QFont("Segoe UI", int(round(9.5 * s)), QFont.Weight.DemiBold))
        painter.setPen(accent)
        painter.drawText(
            QRectF(rect.left(), rect.top() + 20 * s, rect.width(), 22 * s),
            Qt.AlignmentFlag.AlignCenter,
            self._state.prayer_ar,
        )
        painter.setFont(QFont("Consolas", int(round(12 * s)), QFont.Weight.Bold))
        painter.setPen(theme["text_primary"])
        painter.drawText(
            QRectF(rect.left(), rect.top() + 44 * s, rect.width(), 26 * s),
            Qt.AlignmentFlag.AlignCenter,
            self._state.countdown_text,
        )

    def _paint_pill_hud(
        self, painter: QPainter, rect: QRectF, theme: dict, accent: QColor, s: float
    ) -> None:
        # Sharp right accent block
        bar = QRectF(rect.right() - 5.0 * s, rect.top() + 5.0 * s, 3.5 * s, rect.height() - 10.0 * s)
        painter.fillRect(bar, accent)

        # Glowing status dot
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(accent)
        painter.drawEllipse(QRectF(rect.right() - 22 * s, rect.center().y() - 3.5 * s, 7 * s, 7 * s))

        # Prayer name
        painter.setFont(QFont("Segoe UI", int(round(10 * s)), QFont.Weight.Bold))
        painter.setPen(theme["text_primary"])
        painter.drawText(
            QRectF(rect.left() + 104 * s, rect.top(), rect.width() - 132 * s, rect.height()),
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
            self._state.prayer_ar,
        )

        # Vertical divider
        painter.setPen(QPen(theme["border"], 1.0))
        div_x = rect.left() + 98 * s
        painter.drawLine(int(div_x), int(rect.top() + 9 * s), int(div_x), int(rect.bottom() - 9 * s))

        # Monospace timer
        painter.setFont(QFont("Consolas", int(round(11.5 * s)), QFont.Weight.Bold))
        painter.setPen(accent)
        painter.drawText(
            QRectF(rect.left() + 10 * s, rect.top(), 84 * s, rect.height()),
            Qt.AlignmentFlag.AlignCenter,
            self._state.countdown_text,
        )

    def _paint_pill_floating(
        self, painter: QPainter, rect: QRectF, theme: dict, accent: QColor, s: float
    ) -> None:
        self._draw_crescent_dot(painter, rect.right() - 18 * s, rect.center().y(), 6.5 * s, accent)
        painter.setFont(QFont("Segoe UI", int(round(10.5 * s)), QFont.Weight.Bold))
        painter.setPen(QColor(255, 255, 255, 240))
        painter.drawText(
            QRectF(rect.left() + 90 * s, rect.top(), rect.width() - 120 * s, rect.height()),
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
            self._state.prayer_ar,
        )
        painter.setFont(QFont("Consolas", int(round(11.5 * s)), QFont.Weight.Bold))
        painter.setPen(accent)
        painter.drawText(
            QRectF(rect.left() + 12 * s, rect.top(), 76 * s, rect.height()),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            self._state.countdown_text,
        )

    # ---------- Additional Card Styles ----------
    def _paint_card_ring(
        self, painter: QPainter, rect: QRectF, theme: dict, accent: QColor, s: float
    ) -> None:
        # Circular progress ring on the left
        dial_size = 86.0 * s
        dial_rect = QRectF(
            rect.left() + 14.0 * s,
            rect.center().y() - dial_size / 2.0,
            dial_size,
            dial_size,
        )
        painter.setPen(QPen(theme["track_bg"], 5.5 * s))
        painter.drawEllipse(dial_rect)

        ring_pen = QPen(accent, 5.5 * s)
        ring_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(ring_pen)
        rem_ratio = max(0.08, 1.0 - self._state.progress_ratio) if self._state.progress_ratio > 0 else 0.72
        painter.drawArc(dial_rect, 90 * 16, -int(round(360 * rem_ratio)) * 16)

        painter.setFont(QFont("Consolas", int(round(13.5 * s)), QFont.Weight.Bold))
        painter.setPen(theme["text_primary"])
        painter.drawText(dial_rect, Qt.AlignmentFlag.AlignCenter, self._state.countdown_text)

        # Right content column
        content_left = dial_rect.right() + 14.0 * s
        content_right = rect.right() - 16.0 * s
        content_w = content_right - content_left

        painter.setFont(QFont("Segoe UI", int(round(11.5 * s)), QFont.Weight.Bold))
        painter.setPen(accent)
        painter.drawText(
            QRectF(content_left, rect.top() + 14 * s, content_w, 24 * s),
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
            self._state.badge_text,
        )

        painter.setFont(QFont("Segoe UI", int(round(9.3 * s)), QFont.Weight.Normal))
        painter.setPen(theme["text_secondary"])
        painter.drawText(
            QRectF(content_left, rect.top() + 42 * s, content_w, 48 * s),
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap,
            self._state.message_text,
        )

        dismiss_hk = getattr(self._config, "hotkey_dismiss", "Ctrl+Alt+S") or "Ctrl+Alt+S"
        painter.setFont(QFont("Segoe UI", int(round(8 * s)), QFont.Weight.Normal))
        painter.setPen(theme["text_muted"])
        painter.drawText(
            QRectF(content_left, rect.bottom() - 22 * s, content_w, 16 * s),
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
            f"{self._state.sub_label}  •  {dismiss_hk}",
        )

    def _paint_card_cyber(
        self, painter: QPainter, rect: QRectF, theme: dict, accent: QColor, s: float
    ) -> None:
        # Top glowing HUD bar
        painter.fillRect(QRectF(rect.left() + 2 * s, rect.top() + 2 * s, rect.width() - 4 * s, 3.0 * s), accent)

        # Corner HUD brackets
        b_len = 14.0 * s
        painter.setPen(QPen(accent, 2.2 * s))
        # Top-right & bottom-left brackets
        painter.drawLine(int(rect.right() - b_len), int(rect.top() + 2 * s), int(rect.right() - 2 * s), int(rect.top() + 2 * s))
        painter.drawLine(int(rect.right() - 2 * s), int(rect.top() + 2 * s), int(rect.right() - 2 * s), int(rect.top() + b_len))
        painter.drawLine(int(rect.left() + 2 * s), int(rect.bottom() - b_len), int(rect.left() + 2 * s), int(rect.bottom() - 2 * s))
        painter.drawLine(int(rect.left() + 2 * s), int(rect.bottom() - 2 * s), int(rect.left() + b_len), int(rect.bottom() - 2 * s))

        content_left = rect.left() + 14.0 * s
        content_right = rect.right() - 14.0 * s

        # Inset dark timer box on the left
        tbox = QRectF(content_left, rect.top() + 14 * s, 94 * s, 32 * s)
        painter.fillRect(tbox, QColor(0, 0, 0, 110))
        painter.setPen(QPen(QColor(accent.red(), accent.green(), accent.blue(), 120), 1.0))
        painter.drawRect(tbox)
        painter.setFont(QFont("Consolas", int(round(14.5 * s)), QFont.Weight.Bold))
        painter.setPen(accent)
        painter.drawText(tbox, Qt.AlignmentFlag.AlignCenter, self._state.countdown_text)

        # Badge title
        painter.setFont(QFont("Segoe UI", int(round(11 * s)), QFont.Weight.Bold))
        painter.setPen(theme["text_primary"])
        painter.drawText(
            QRectF(tbox.right() + 10 * s, rect.top() + 16 * s, content_right - tbox.right() - 10 * s, 28 * s),
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
            self._state.badge_text,
        )

        # Message
        painter.setFont(QFont("Segoe UI", int(round(9.3 * s)), QFont.Weight.Normal))
        painter.setPen(theme["text_secondary"])
        painter.drawText(
            QRectF(content_left, rect.top() + 52 * s, content_right - content_left, 42 * s),
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap,
            self._state.message_text,
        )

        # Segmented tactical progress blocks
        if self._state.progress_ratio > 0.0:
            segs = 14
            gap = 3.0 * s
            total_w = content_right - content_left
            seg_w = (total_w - gap * (segs - 1)) / segs
            filled = max(1, int(round(segs * (1.0 - self._state.progress_ratio))))
            bar_y = rect.bottom() - 28 * s
            for i in range(segs):
                x = content_right - (i + 1) * seg_w - i * gap
                color = accent if i < filled else theme["track_bg"]
                painter.fillRect(QRectF(x, bar_y, seg_w, 5.0 * s), color)

        # Footer
        painter.setFont(QFont("Consolas", int(round(8 * s)), QFont.Weight.Normal))
        painter.setPen(theme["text_muted"])
        foot = QRectF(content_left, rect.bottom() - 20 * s, content_right - content_left, 15 * s)
        dismiss_hk = getattr(self._config, "hotkey_dismiss", "Ctrl+Alt+S") or "Ctrl+Alt+S"
        painter.drawText(foot, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, self._state.sub_label)
        painter.drawText(foot, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"[{dismiss_hk}]")

    def _paint_card_banner(
        self, painter: QPainter, rect: QRectF, theme: dict, accent: QColor, s: float
    ) -> None:
        # Dynamic Island / Slim Banner: sleek pill timer on left, crescent + title + 1-line msg on right
        self._draw_crescent_dot(painter, rect.right() - 24 * s, rect.center().y(), 9.5 * s, accent)

        pill_w = 88.0 * s
        pill_h = 38.0 * s
        pill_rect = QRectF(rect.left() + 14.0 * s, rect.center().y() - pill_h / 2.0, pill_w, pill_h)
        pill_path = QPainterPath()
        pill_path.addRoundedRect(pill_rect, pill_h / 2.0, pill_h / 2.0)
        painter.fillPath(pill_path, QColor(accent.red(), accent.green(), accent.blue(), 42))
        painter.setPen(QPen(accent, 1.2))
        painter.drawPath(pill_path)

        painter.setFont(QFont("Consolas", int(round(13.5 * s)), QFont.Weight.Bold))
        painter.setPen(theme["text_primary"])
        painter.drawText(pill_rect, Qt.AlignmentFlag.AlignCenter, self._state.countdown_text)

        text_left = pill_rect.right() + 12.0 * s
        text_right = rect.right() - 42.0 * s
        text_w = text_right - text_left

        painter.setFont(QFont("Segoe UI", int(round(10.8 * s)), QFont.Weight.Bold))
        painter.setPen(accent)
        painter.drawText(
            QRectF(text_left, rect.top() + 12 * s, text_w, 24 * s),
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
            self._state.badge_text,
        )

        painter.setFont(QFont("Segoe UI", int(round(8.6 * s)), QFont.Weight.Normal))
        painter.setPen(theme["text_secondary"])
        painter.drawText(
            QRectF(text_left, rect.top() + 36 * s, text_w, 42 * s),
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap,
            self._state.message_text,
        )
