"""Frameless, click-through, non-activating gaming HUD overlay widget."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QFont,
    QGuiApplication,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
)
from PySide6.QtWidgets import QWidget

from aqim_overlay.config import AppConfig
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

        # Responsive topmost refresh while visible (helps stay above FSO / borderless games)
        self._topmost_timer = QTimer(self)
        self._topmost_timer.setInterval(500)
        self._topmost_timer.timeout.connect(self._refresh_topmost)

        self.setWindowOpacity(0.0)
        self._update_geometry_from_config()

    def update_config(self, config: AppConfig) -> None:
        self._config = config
        self._update_geometry_from_config()
        if self._target_visible:
            self.setWindowOpacity(self._config.opacity)
        self.update()

    def set_render_state(self, state: Optional[OverlayRenderState]) -> None:
        if state is None:
            self.hide_smooth()
            return
        mode_changed = self._state is None or self._state.mode != state.mode
        self._state = state
        if mode_changed:
            self._update_geometry_from_config()
        self.show_smooth()
        self.update()

    def show_smooth(self) -> None:
        if not self._target_visible:
            self._target_visible = True
            self._update_geometry_from_config()
            if not self.isVisible():
                self.setWindowOpacity(0.0)
                self.show()
                apply_click_through_no_activate(int(self.winId()))
            self._fade_anim.stop()
            self._fade_anim.setStartValue(self.windowOpacity())
            self._fade_anim.setEndValue(self._config.opacity)
            self._fade_anim.start()
            if not self._topmost_timer.isActive():
                self._topmost_timer.start()

    def hide_smooth(self) -> None:
        if self._target_visible or self.isVisible():
            self._target_visible = False
            self._topmost_timer.stop()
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
            w = int(round(220 * s))
            h = int(round(44 * s))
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

        rect = QRectF(1.5, 1.5, self.width() - 3.0, self.height() - 3.0)
        radius = (self.height() / 2.0) if self._state.mode == "pill" else (14.0 * s)

        # Card background gradient
        grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
        grad.setColorAt(0.0, theme["bg_top"])
        grad.setColorAt(1.0, theme["bg_bottom"])

        bg_path = QPainterPath()
        bg_path.addRoundedRect(rect, radius, radius)
        painter.fillPath(bg_path, grad)

        # Subtle colored border glow on urgent/warning states
        border_color = QColor(theme["border"])
        if self._state.urgency == "urgent":
            border_color = QColor(accent.red(), accent.green(), accent.blue(), 145)
        elif self._state.urgency == "warning":
            border_color = QColor(accent.red(), accent.green(), accent.blue(), 95)

        painter.setPen(QPen(border_color, 1.25))
        painter.drawPath(bg_path)

        if self._state.mode == "pill":
            self._paint_pill(painter, rect, theme, accent, s)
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
        painter.drawText(
            foot_rect,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            "Ctrl+Alt+S للإخفاء",
        )
