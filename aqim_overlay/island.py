"""Apple-style, spring-driven Dynamic Island engine & renderer for the Aqim overlay.

Motion is driven by real damped-spring physics (interruptible, velocity-preserving)
instead of fixed easing curves, which is what gives Apple's Dynamic Island its feel:

    hidden -> dot (pop) -> compact capsule -> expanded card -> compact capsule -> dot -> hidden
"""

from __future__ import annotations

import math
from typing import Optional

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QConicalGradient,
    QFont,
    QFontMetricsF,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)

# Logical (unscaled) geometry
PAD = 34.0                      # transparent margin around the island (shadow room)
DOT = (46.0, 46.0)
COMPACT = (216.0, 46.0)
EXPANDED = (456.0, 180.0)
WINDOW = (EXPANDED[0] + PAD * 2, EXPANDED[1] + PAD * 2 + 10.0)

# Subtle theme tints for the (near-)black island body: (top, bottom)
_BODY = {
    "glass_dark": (QColor(17, 18, 23, 255), QColor(2, 2, 4, 255)),
    "emerald_night": (QColor(8, 24, 20, 255), QColor(1, 6, 5, 255)),
    "royal_gold": (QColor(25, 19, 10, 255), QColor(5, 3, 1, 255)),
    "cyber_purple": (QColor(22, 13, 36, 255), QColor(4, 2, 9, 255)),
    "minimal": (QColor(20, 21, 25, 232), QColor(6, 7, 9, 236)),
}


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _ease_out(t: float) -> float:
    t = _clamp(t)
    return 1.0 - (1.0 - t) ** 3


def _rgba(c: QColor, a: float) -> QColor:
    return QColor(c.red(), c.green(), c.blue(), int(_clamp(a, 0, 255)))


def _font(size_pt: float, weight: QFont.Weight, family: str = "Segoe UI") -> QFont:
    f = QFont(family)
    f.setPointSizeF(max(5.0, size_pt))
    f.setWeight(weight)
    return f


def clean_title(text: str) -> str:
    """Strip leading emoji / pictographs so the title stays crisp and typographic."""
    out = []
    for ch in text or "":
        o = ord(ch)
        if o >= 0x1F000 or 0x2600 <= o <= 0x27BF or 0x2300 <= o <= 0x23FF or o in (0xFE0F, 0x200D):
            continue
        out.append(ch)
    return "".join(out).strip()


class Spring:
    """Critically-tunable damped spring (semi-implicit Euler with sub-stepping)."""

    __slots__ = ("x", "v", "target", "k", "c")

    def __init__(self, x: float, stiffness: float, damping_ratio: float) -> None:
        self.x = x
        self.v = 0.0
        self.target = x
        self.k = stiffness
        self.c = 2.0 * damping_ratio * math.sqrt(stiffness)

    def snap(self, value: float) -> None:
        self.x = self.target = value
        self.v = 0.0

    def step(self, dt: float) -> None:
        n = max(1, int(dt / 0.004) + 1)
        h = dt / n
        for _ in range(n):
            a = self.k * (self.target - self.x) - self.c * self.v
            self.v += a * h
            self.x += self.v * h


class IslandEngine:
    def __init__(self) -> None:
        self.phase = "hidden"  # hidden | opening | expanded | compact | closing
        self.w = Spring(DOT[0], 290.0, 0.70)
        self.h = Spring(DOT[1], 330.0, 0.76)
        self.ec = Spring(0.0, 210.0, 0.96)    # expanded-content progress
        self.ap = Spring(0.0, 360.0, 0.60)    # appearance (scale/opacity pop)
        self.clock = 0.0
        self.phase_t = 0.0
        self.aurora = 0.0
        self.hold_sec = 8.0
        self.compact_only = False  # persistent mini-pill: never expands
        self.key = ""
        self._qkey: Optional[tuple] = None
        self._qimg: Optional[QImage] = None

    # ---------- state machine ----------
    def open(self) -> None:
        if self.phase == "hidden" or self.ap.x < 0.02:
            self.w.snap(DOT[0])
            self.h.snap(DOT[1])
            self.ec.snap(0.0)
            self.ap.snap(0.0)
        self.phase = "opening"
        self.phase_t = 0.0
        self.aurora = 1.0
        self.ap.target = 1.0
        self.w.target, self.h.target = DOT
        self.ec.target = 0.0

    def expand(self) -> None:
        self.phase = "expanded"
        self.phase_t = 0.0
        self.aurora = 1.0
        self.w.target, self.h.target = EXPANDED
        self.ec.target = 1.0

    def compact(self) -> None:
        self.phase = "compact"
        self.phase_t = 0.0
        self.w.target, self.h.target = COMPACT
        self.ec.target = 0.0

    def close(self) -> None:
        if self.phase == "hidden":
            return
        self.phase = "closing"
        self.phase_t = 0.0
        self.ap.target = 0.0
        self.w.target, self.h.target = DOT
        self.ec.target = 0.0

    def reset(self) -> None:
        self.phase = "hidden"
        self.ap.snap(0.0)
        self.ec.snap(0.0)
        self.w.snap(DOT[0])
        self.h.snap(DOT[1])
        self.aurora = 0.0

    def jump(self, name: str) -> None:
        """Instantly place the island in a settled state (tests / previews)."""
        size = {"dot": DOT, "compact": COMPACT, "expanded": EXPANDED}[name]
        self.ap.snap(1.0)
        self.w.snap(size[0])
        self.h.snap(size[1])
        self.ec.snap(1.0 if name == "expanded" else 0.0)
        self.phase = "expanded" if name == "expanded" else "compact"
        self.phase_t = 0.0
        self.aurora = 0.0

    def notify(self, key: str) -> None:
        """A new alert milestone arrived: re-expand (or extend the hold) if it changed."""
        if key == self.key:
            return
        self.key = key
        if self.compact_only:
            return
        if self.phase == "compact":
            self.expand()
        elif self.phase == "expanded":
            self.phase_t = 0.0

    def tick(self, dt: float) -> bool:
        dt = min(max(dt, 0.0), 0.05)
        self.clock += dt
        self.phase_t += dt
        if self.phase == "opening":
            if self.phase_t >= 0.30:
                self.compact() if self.compact_only else self.expand()
            elif self.phase_t >= 0.12:
                self.w.target, self.h.target = COMPACT
        elif self.phase == "expanded" and self.phase_t >= self.hold_sec:
            self.compact()
        self.aurora = max(0.0, self.aurora - dt / 2.4)
        for sp in (self.w, self.h, self.ec, self.ap):
            sp.step(dt)
        if self.phase == "closing" and self.ap.x < 0.02:
            self.phase = "hidden"
            self.ap.snap(0.0)
        return self.phase != "hidden"

    # ---------- rendering ----------
    @staticmethod
    def _anchored(w: float, h: float, win_w: float, win_h: float, pad: float, pos: str) -> QRectF:
        if pos == "top_center":
            x = (win_w - w) / 2.0
        elif pos in ("top_left", "bottom_left"):
            x = pad
        else:
            x = win_w - pad - w
        y = win_h - pad - h if pos in ("bottom_left", "bottom_right") else pad
        return QRectF(x, y, w, h)

    @staticmethod
    def _crescent(p: QPainter, cx: float, cy: float, r: float, color: QColor) -> None:
        outer = QPainterPath()
        outer.addEllipse(QRectF(cx - r, cy - r, r * 2, r * 2))
        inner = QPainterPath()
        inner.addEllipse(QRectF(cx - r * 0.38, cy - r * 0.92, r * 1.72, r * 1.72))
        p.fillPath(outer.subtracted(inner), color)

    @staticmethod
    def _digits(p: QPainter, text: str, font: QFont, color: QColor, x: float, cy: float, align: str) -> float:
        """Draw tabular (fixed-cell) digits so the countdown never jitters."""
        fm = QFontMetricsF(font)
        dw = max(fm.horizontalAdvance(str(d)) for d in range(10))
        widths = []
        for ch in text:
            if ch.isdigit():
                widths.append(dw)
            elif ch == ":":
                widths.append(fm.horizontalAdvance(":") * 0.9)
            else:
                widths.append(fm.horizontalAdvance(ch))
        total = sum(widths)
        xx = x if align == "left" else x - total
        h = fm.height()
        p.setFont(font)
        p.setPen(color)
        for ch, wd in zip(text, widths):
            p.drawText(QRectF(xx, cy - h / 2.0, wd, h), Qt.AlignmentFlag.AlignCenter, ch)
            xx += wd
        return total

    def _quote_image(self, text: str, w: float, h: float, s: float, dpr: float) -> QImage:
        key = (text, round(w), round(h), round(s * 100), dpr)
        if key == self._qkey and self._qimg is not None:
            return self._qimg
        img = QImage(max(1, int(w * dpr)), max(1, int(h * dpr)), QImage.Format.Format_ARGB32_Premultiplied)
        img.setDevicePixelRatio(dpr)
        img.fill(0)
        ip = QPainter(img)
        ip.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        n = len(text)
        size = 11.4 if n <= 70 else (10.4 if n <= 110 else 9.5)
        ip.setFont(_font(size * s, QFont.Weight.DemiBold))
        ip.setPen(QColor(246, 248, 252))
        ip.drawText(
            QRectF(0, 0, w, h),
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignAbsolute | Qt.TextFlag.TextWordWrap,
            text,
        )
        ip.end()
        self._qkey, self._qimg = key, img
        return img

    def _conical(self, center: QPointF, accent: QColor, strength: float) -> QConicalGradient:
        cg = QConicalGradient(center, -(self.clock * 210.0) % 360.0)
        light = accent.lighter(155)
        cg.setColorAt(0.00, _rgba(light, 255 * strength))
        cg.setColorAt(0.16, _rgba(accent, 120 * strength))
        cg.setColorAt(0.38, _rgba(accent, 0))
        cg.setColorAt(0.62, _rgba(accent, 0))
        cg.setColorAt(0.80, _rgba(light, 210 * strength))
        cg.setColorAt(1.00, _rgba(light, 255 * strength))
        return cg

    def paint(
        self,
        p: QPainter,
        win_w: float,
        win_h: float,
        s: float,
        pos: str,
        accent: QColor,
        theme_key: str,
        state,
        is_en: bool,
        hotkey: str,
    ) -> None:
        ap = _clamp(self.ap.x, 0.0, 1.3)
        if self.phase == "hidden" or ap <= 0.004:
            return
        ec = _clamp(self.ec.x)
        pad = PAD * s
        cw = max(8.0 * s, self.w.x * s)
        ch = max(8.0 * s, self.h.x * s)
        card = self._anchored(cw, ch, win_w, win_h, pad, pos)
        full = self._anchored(EXPANDED[0] * s, EXPANDED[1] * s, win_w, win_h, pad, pos)
        radius = min(ch / 2.0, 38.0 * s)
        breath = 0.5 + 0.5 * math.sin(self.clock * 1.7)

        p.save()
        p.setOpacity(_clamp(ap * 1.7))
        c = card.center()
        sf = 0.60 + 0.40 * ap
        p.translate(c)
        p.scale(sf, sf)
        p.translate(-c.x(), -c.y())

        body = QPainterPath()
        body.addRoundedRect(card, radius, radius)

        # --- deep layered shadow ---
        for i in range(9):
            k = i / 8.0
            g = (1.5 + k * 20.0) * s
            a = 30.0 * (1.0 - k) ** 2 * (0.55 + 0.45 * ec)
            sp = QPainterPath()
            sp.addRoundedRect(card.adjusted(-g, -g + 10 * s, g, g + 10 * s), radius + g, radius + g)
            p.fillPath(sp, QColor(0, 0, 0, int(a)))

        # --- obsidian body ---
        top_c, bot_c = _BODY.get(theme_key, _BODY["glass_dark"])
        bg = QLinearGradient(card.topLeft(), card.bottomLeft())
        bg.setColorAt(0.0, top_c)
        bg.setColorAt(1.0, bot_c)
        p.fillPath(body, bg)

        p.save()
        p.setClipPath(body)
        # ambient accent wash (breathes)
        wash = _lerp(30.0, 62.0, ec) + 16.0 * breath
        rad = max(card.width(), 170.0 * s) * 0.85
        rg = QRadialGradient(card.right() - 26 * s, card.top() + 6 * s, rad)
        rg.setColorAt(0.0, _rgba(accent, wash))
        rg.setColorAt(0.55, _rgba(accent, wash * 0.22))
        rg.setColorAt(1.0, _rgba(accent, 0))
        p.fillRect(card, rg)
        # specular sheen along the top edge
        sh = QRectF(card.left() + radius * 0.7, card.top() + 0.8 * s, max(1.0, card.width() - radius * 1.4), 1.3 * s)
        sg = QLinearGradient(sh.topLeft(), sh.topRight())
        sg.setColorAt(0.0, QColor(255, 255, 255, 0))
        sg.setColorAt(0.5, QColor(255, 255, 255, 80))
        sg.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.fillRect(sh, sg)

        # --- emblem position (shared by compact & expanded) ---
        k = _ease_out(ec)
        emb_r = _lerp(15.0, 19.0, k) * s
        emb_cx = card.right() - _lerp(23.0, 38.0, k) * s
        emb_cy = card.top() + _lerp(23.0, 37.0, k) * s
        ratio = max(0.04, 1.0 - state.progress_ratio) if state.progress_ratio > 0 else 1.0

        # --- compact content ---
        comp_a = _clamp(1.0 - ec * 2.6) * _clamp((self.w.x - 90.0) / (COMPACT[0] - 90.0))
        if comp_a > 0.02:
            p.save()
            p.setOpacity(p.opacity() * comp_a)
            cmid = card.top() + 23.0 * s
            name_right = card.right() - 23.0 * s - 15.0 * s - 11.0 * s
            p.setFont(_font(10.6 * s, QFont.Weight.DemiBold))
            p.setPen(QColor(246, 248, 252))
            p.drawText(
                QRectF(card.left() + 88.0 * s, cmid - 12 * s, name_right - card.left() - 88.0 * s, 24 * s),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter,
                state.prayer_ar,
            )
            self._digits(p, state.countdown_text, _font(11.6 * s, QFont.Weight.DemiBold), accent.lighter(128), card.left() + 18.0 * s, cmid, "left")
            p.restore()

        # --- expanded content (laid out on the final frame -> no text reflow while morphing) ---
        ea = _clamp((ec - 0.18) / 0.82)
        if ea > 0.01:
            slide = (1.0 - _ease_out(ea)) * 8.0 * s
            p.save()
            p.setOpacity(p.opacity() * ea)
            fl, fr, ft = full.left(), full.right(), card.top() + slide
            hdr_cy = ft + 37.0 * s

            cnt_w = self._digits(p, state.countdown_text, _font(21.0 * s, QFont.Weight.DemiBold), QColor(250, 251, 254), fl + 26.0 * s, hdr_cy, "left")
            t_left = fl + 26.0 * s + cnt_w + 16.0 * s
            t_right = emb_cx - emb_r - 14.0 * s
            t_w = max(20.0, t_right - t_left)
            title_font = _font(13.6 * s, QFont.Weight.Bold)
            title = QFontMetricsF(title_font).elidedText(clean_title(state.badge_text), Qt.TextElideMode.ElideRight, t_w)
            p.setFont(title_font)
            p.setPen(QColor(252, 253, 255))
            p.drawText(
                QRectF(t_left, hdr_cy - 21 * s, t_w, 22 * s),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter,
                title,
            )
            if state.sub_label:
                p.setFont(_font(8.8 * s, QFont.Weight.Medium))
                p.setPen(_rgba(accent.lighter(130), 235))
                p.drawText(
                    QRectF(t_left, hdr_cy + 2 * s, t_w, 16 * s),
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter,
                    state.sub_label,
                )

            # hairline divider
            dy = ft + 70.0 * s
            dg = QLinearGradient(fl + 22 * s, dy, fr - 22 * s, dy)
            dg.setColorAt(0.0, QColor(255, 255, 255, 0))
            dg.setColorAt(0.5, QColor(255, 255, 255, 40))
            dg.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.fillRect(QRectF(fl + 22 * s, dy, fr - fl - 44 * s, 1.0 * s), dg)

            # Hadith / verse: soft right-to-left reveal
            quote = (state.hadith_text or state.message_text or "").strip()
            if quote:
                dpr = float(p.device().devicePixelRatioF())
                qw, qh = fr - fl - 56.0 * s, 56.0 * s
                img = self._quote_image(quote, qw, qh, s, dpr)
                rv = _ease_out(_clamp((ec - 0.34) / 0.60))
                qx, qy = fl + 28.0 * s, ft + 78.0 * s
                if rv >= 0.999:
                    p.drawImage(QPointF(qx, qy), img)
                else:
                    tmp = img.copy()
                    tmp.setDevicePixelRatio(dpr)
                    tp = QPainter(tmp)
                    tp.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
                    soft = 80.0 * s
                    e = qw - (qw + soft) * rv
                    lg = QLinearGradient(e, 0, e + soft, 0)
                    lg.setColorAt(0.0, QColor(0, 0, 0, 0))
                    lg.setColorAt(1.0, QColor(0, 0, 0, 255))
                    tp.fillRect(QRectF(0, 0, qw, qh), lg)
                    tp.end()
                    p.drawImage(QPointF(qx, qy), tmp)

            # source (centered) + dismiss hint
            src = (state.hadith_source or "").strip()
            line_y = ft + 138.0 * s
            if src:
                p.setFont(_font(8.6 * s, QFont.Weight.DemiBold))
                p.setPen(_rgba(accent.lighter(135), 225))
                p.drawText(QRectF(fl, line_y, fr - fl, 16 * s), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter, f"\u2726  {src}")
            p.setFont(_font(7.4 * s, QFont.Weight.Normal))
            p.setPen(QColor(255, 255, 255, 105))
            p.drawText(
                QRectF(fl + 24 * s, line_y, 130 * s, 16 * s),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter,
                f"{hotkey} to dismiss" if is_en else f"{hotkey} \u0644\u0644\u0625\u062e\u0641\u0627\u0621",
            )

            # slim progress
            if state.progress_ratio > 0:
                by, bh = ft + 163.0 * s, 3.4 * s
                bx, bw = fl + 26.0 * s, fr - fl - 52.0 * s
                tr = QPainterPath()
                tr.addRoundedRect(QRectF(bx, by, bw, bh), bh / 2, bh / 2)
                p.fillPath(tr, QColor(255, 255, 255, 22))
                fw = bw * ratio
                fp = QPainterPath()
                fp.addRoundedRect(QRectF(bx + bw - fw, by, fw, bh), bh / 2, bh / 2)
                fg = QLinearGradient(bx + bw, by, bx + bw - fw, by)
                fg.setColorAt(0.0, accent.lighter(140))
                fg.setColorAt(1.0, accent)
                p.fillPath(fp, fg)
            p.restore()
        p.restore()  # end body clip

        # --- emblem with live progress ring ---
        pw = max(1.7, emb_r * 0.12)
        ring = QRectF(emb_cx - emb_r + pw / 2, emb_cy - emb_r + pw / 2, emb_r * 2 - pw, emb_r * 2 - pw)
        glow = QRadialGradient(emb_cx, emb_cy, emb_r * 1.9)
        glow.setColorAt(0.0, _rgba(accent, 70 + 30 * breath))
        glow.setColorAt(1.0, _rgba(accent, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(glow))
        p.drawEllipse(QRectF(emb_cx - emb_r * 1.9, emb_cy - emb_r * 1.9, emb_r * 3.8, emb_r * 3.8))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 34), pw))
        p.drawEllipse(ring)
        rp = QPen(accent.lighter(135), pw)
        rp.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(rp)
        p.drawArc(ring, 90 * 16, -int(round(360 * 16 * ratio)))
        self._crescent(p, emb_cx, emb_cy, emb_r * 0.46, accent.lighter(120))

        # --- borders ---
        hb = QLinearGradient(card.topLeft(), card.bottomLeft())
        hb.setColorAt(0.0, QColor(255, 255, 255, 78))
        hb.setColorAt(0.45, QColor(255, 255, 255, 24))
        hb.setColorAt(1.0, QColor(255, 255, 255, 12))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QBrush(hb), 1.0 * s))
        p.drawPath(body)
        if self.aurora > 0.01:
            a = _ease_out(self.aurora)
            p.setPen(QPen(QBrush(self._conical(card.center(), accent, a * 0.28)), 8.0 * s))
            p.drawPath(body)
            p.setPen(QPen(QBrush(self._conical(card.center(), accent, a)), 2.1 * s))
            p.drawPath(body)
        p.restore()
