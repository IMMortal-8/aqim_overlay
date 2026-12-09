"""Lightweight localhost HTTP server exposing live prayer overlay state.

Used by:
- Xbox Game Bar Widget (works in Exclusive Fullscreen games like Overwatch 2 / Valorant)
- OBS / Streamlabs Browser Source (http://127.0.0.1:47821/overlay)
- Any external HUD or Overwolf companion app
"""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
from typing import Callable, Optional

LIVE_SERVER_HOST = "127.0.0.1"
LIVE_SERVER_PORT = 47821

_OVERLAY_HTML = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<title>Aqim Overlay HUD</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    background: transparent;
    font-family: "Segoe UI", Tahoma, sans-serif;
    color: #f8fafc;
    overflow: hidden;
    padding: 4px;
  }
  :root {
    --accent: #10b981;
    --accent-rgb: 16 185 129;
  }
  .hud[data-urgency="warning"] { --accent: #f59e0b; --accent-rgb: 245 158 11; }
  .hud[data-urgency="urgent"]  { --accent: #ef4444; --accent-rgb: 239 68 68; }

  /* Base Card (default & smart) */
  .hud {
    position: relative;
    overflow: hidden;
    border-radius: 16px;
    background: linear-gradient(135deg, rgba(12, 18, 26, 0.93), rgba(8, 12, 18, 0.96));
    border: 1px solid rgb(var(--accent-rgb) / 0.5);
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.08);
    transition: opacity 0.3s ease, border-color 0.3s ease, transform 0.3s ease;
  }
  .hud::before {
    content: "";
    position: absolute;
    inset: 0;
    pointer-events: none;
    background: var(--accent);
    opacity: 0.07;
    -webkit-mask-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='56' height='56' viewBox='0 0 56 56'><g fill='none' stroke='black' stroke-width='1.2'><rect x='12' y='12' width='32' height='32'/><rect x='12' y='12' width='32' height='32' transform='rotate(45 28 28)'/></g></svg>");
    -webkit-mask-size: 56px 56px;
    mask-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='56' height='56' viewBox='0 0 56 56'><g fill='none' stroke='black' stroke-width='1.2'><rect x='12' y='12' width='32' height='32'/><rect x='12' y='12' width='32' height='32' transform='rotate(45 28 28)'/></g></svg>");
    mask-size: 56px 56px;
  }
  .hud > * { position: relative; z-index: 1; }
  .hud.hidden { opacity: 0; pointer-events: none; transform: translateY(-4px); }

  /* Card style */
  .hud.style-card {
    width: 368px;
    padding: 13px 15px;
    display: flex;
    gap: 11px;
  }
  .stripe { width: 4px; border-radius: 99px; background: var(--accent); flex-shrink: 0; }
  .body { flex: 1; min-width: 0; }
  .top { display: flex; justify-content: space-between; align-items: center; gap: 10px; }
  .badge { font-weight: 700; font-size: 14.5px; color: var(--accent); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .timer { font-weight: 800; font-size: 21px; direction: ltr; font-variant-numeric: tabular-nums; letter-spacing: 0.5px; }
  .msg { font-size: 12.5px; color: #cbd5e1; margin: 5px 0 8px; line-height: 1.45; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .bar { height: 4px; border-radius: 99px; background: rgba(255,255,255,0.14); overflow: hidden; margin-bottom: 7px; }
  .bar-fill { height: 100%; background: var(--accent); width: 100%; transition: width 0.5s linear; }
  .foot { display: flex; justify-content: space-between; gap: 8px; font-size: 11.5px; color: #94a3b8; }

  /* Pill style (Always-Visible Compact Stream Pill) */
  .hud.style-pill {
    display: inline-flex;
    align-items: center;
    gap: 12px;
    padding: 10px 18px;
    border-radius: 999px;
    min-width: 240px;
  }
  .hud.style-pill .pill-dot {
    width: 9px; height: 9px; border-radius: 50%;
    background: var(--accent);
    box-shadow: 0 0 12px var(--accent);
    flex-shrink: 0;
  }
  .hud.style-pill .pill-label { font-size: 14.5px; font-weight: 700; color: #f1f5f9; }
  .hud.style-pill .pill-timer { font-size: 18px; font-weight: 800; color: var(--accent); direction: ltr; font-variant-numeric: tabular-nums; margin-inline-start: auto; }

  /* Bar style (Horizontal Stream Ticker Bar) */
  .hud.style-bar {
    width: 468px;
    height: 46px;
    padding: 0 16px;
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
  }
  .hud.style-bar .bar-left { display: flex; align-items: center; gap: 9px; min-width: 0; }
  .hud.style-bar .bar-title { font-weight: 700; font-size: 14px; color: var(--accent); white-space: nowrap; }
  .hud.style-bar .bar-sep { color: rgba(255,255,255,0.22); }
  .hud.style-bar .bar-city { font-size: 12.5px; color: #94a3b8; white-space: nowrap; }
  .hud.style-bar .bar-timer { font-weight: 800; font-size: 18px; color: #f8fafc; direction: ltr; font-variant-numeric: tabular-nums; }

  /* Smart connection confirmation toast */
  .smart-hello {
    width: 368px;
    padding: 12px 15px;
    border-radius: 14px;
    background: rgba(12, 18, 26, 0.92);
    border: 1px solid rgba(16, 185, 129, 0.55);
    color: #e2e8f0;
    font-size: 12.5px;
    line-height: 1.5;
    display: none;
  }
  .smart-hello strong { color: #10b981; display: block; margin-bottom: 2px; font-size: 13.5px; }
</style>
</head>
<body>
  <div id="hud-card" class="hud style-card hidden" data-urgency="calm" style="display:none">
    <div class="stripe"></div>
    <div class="body">
      <div class="top">
        <span id="badge" class="badge">🕌 أَقِمْ</span>
        <span id="timer" class="timer">--:--</span>
      </div>
      <div id="msg" class="msg"></div>
      <div id="bar" class="bar" style="display:none"><div id="bar-fill" class="bar-fill"></div></div>
      <div class="foot">
        <span id="sub"></span>
        <span id="city"></span>
      </div>
    </div>
  </div>

  <div id="hud-pill" class="hud style-pill hidden" data-urgency="calm" style="display:none">
    <span class="pill-dot"></span>
    <span id="pill-label" class="pill-label">🕌 أَقِمْ</span>
    <span id="pill-timer" class="pill-timer">--:--</span>
  </div>

  <div id="hud-bar" class="hud style-bar hidden" data-urgency="calm" style="display:none">
    <div class="bar-left">
      <span id="bar-title" class="bar-title">🕌 أَقِمْ</span>
      <span class="bar-sep">•</span>
      <span id="bar-city" class="bar-city"></span>
    </div>
    <span id="bar-timer" class="bar-timer">--:--</span>
  </div>

  <div id="smart-hello" class="smart-hello">
    <strong>✓ متصل بتطبيق أَقِمْ بنجاح</strong>
    الوضع الذكي مفعّل — سيظهر التنبيه هنا تلقائياً عند اقتراب الصلاة أو الأذان.
  </div>

  <script>
    const params = new URLSearchParams(window.location.search);
    const style = (params.get('style') || 'card').toLowerCase();
    const isSmartOnly = style === 'smart';
    const loadedAt = Date.now();

    const elCard = document.getElementById('hud-card');
    const elPill = document.getElementById('hud-pill');
    const elBar  = document.getElementById('hud-bar');
    const elHello = document.getElementById('smart-hello');

    if (style === 'pill') elPill.style.display = 'inline-flex';
    else if (style === 'bar') elBar.style.display = 'flex';
    else elCard.style.display = 'flex';

    async function poll() {
      try {
        const res = await fetch('/state', { cache: 'no-store' });
        const s = await res.json();
        const isEn = s.lang === 'en';
        document.documentElement.lang = isEn ? 'en' : 'ar';
        document.documentElement.dir = isEn ? 'ltr' : 'rtl';
        if (isEn) {
          elHello.innerHTML = '<strong>✓ Connected to Aqim Overlay</strong>Smart mode active — alerts will appear here automatically before prayer time.';
        }
        const prayer = s.prayer_ar || s.next_adhan_ar || (isEn ? 'Next Prayer' : 'الصلاة القادمة');
        const cd = s.countdown_text || s.next_adhan_countdown || '--:--';
        const badge = s.badge_text || ('🕌 ' + prayer);
        const urg = s.visible ? (s.urgency || 'calm') : 'calm';

        if (isSmartOnly) {
          if (!s.visible) {
            elCard.classList.add('hidden');
            // Show brief 6-second connection confirmation when first added in OBS
            elHello.style.display = (Date.now() - loadedAt < 6000) ? 'block' : 'none';
            return;
          }
          elHello.style.display = 'none';
        }

        if (style === 'pill') {
          elPill.classList.remove('hidden');
          elPill.setAttribute('data-urgency', urg);
          document.getElementById('pill-label').textContent = s.visible ? badge : ('🕌 ' + prayer);
          document.getElementById('pill-timer').textContent = cd;
        } else if (style === 'bar') {
          elBar.classList.remove('hidden');
          elBar.setAttribute('data-urgency', urg);
          document.getElementById('bar-title').textContent = s.visible ? badge : (isEn ? ('🕌 Next Prayer: ' + prayer) : ('🕌 الصلاة القادمة: ' + prayer));
          document.getElementById('bar-city').textContent = s.city_name || '';
          document.getElementById('bar-timer').textContent = cd;
        } else {
          elCard.classList.remove('hidden');
          elCard.setAttribute('data-urgency', urg);
          document.getElementById('badge').textContent = badge;
          document.getElementById('timer').textContent = cd;
          document.getElementById('msg').textContent = s.message_text || '';
          document.getElementById('sub').textContent = s.sub_label || (isEn ? ('Next Adhan: ' + prayer) : ('الأذان القادم: ' + prayer));
          document.getElementById('city').textContent = s.city_name || '';
          const bar = document.getElementById('bar');
          if (s.progress_ratio > 0) {
            bar.style.display = 'block';
            document.getElementById('bar-fill').style.width = Math.max(4, Math.round((1 - s.progress_ratio) * 100)) + '%';
          } else {
            bar.style.display = 'none';
          }
        }
      } catch (_) {}
    }
    poll();
    setInterval(poll, 1000);
  </script>
</body>
</html>
"""


class LiveStateServer:
    """Thread-safe localhost JSON + HTML HUD server for Game Bar & OBS."""

    def __init__(
        self,
        host: str = LIVE_SERVER_HOST,
        port: int = LIVE_SERVER_PORT,
        on_dismiss: Optional[Callable[[], None]] = None,
        on_toggle: Optional[Callable[[], None]] = None,
    ) -> None:
        self._host = host
        self._port = port
        self._on_dismiss = on_dismiss
        self._on_toggle = on_toggle
        self._lock = threading.Lock()
        self._state: dict = {
            "visible": False,
            "mode": "card",
            "urgency": "calm",
            "badge_text": "🕌 أَقِمْ",
            "message_text": "",
            "prayer_ar": "",
            "countdown_text": "--:--",
            "sub_label": "",
            "progress_ratio": 0.0,
            "city_name": "",
            "phase": "idle",
            "theme": "glass_dark",
            "opacity": 0.92,
        }
        self._httpd: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None

    @property
    def port(self) -> int:
        if self._httpd is not None:
            return int(self._httpd.server_address[1])
        return self._port

    def update_state(self, state: dict) -> None:
        with self._lock:
            self._state = dict(state)

    def get_state(self) -> dict:
        with self._lock:
            return dict(self._state)

    def start(self) -> bool:
        server_ref = self

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                return  # Silent background server

            def _send_cors(self) -> None:
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Cache-Control", "no-store")

            def do_OPTIONS(self) -> None:
                self.send_response(204)
                self._send_cors()
                self.end_headers()

            def _trigger_dismiss(self) -> None:
                if server_ref._on_dismiss is not None:
                    try:
                        server_ref._on_dismiss()
                    except Exception:
                        pass
                body = b'{"ok":true}'
                self.send_response(200)
                self._send_cors()
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _trigger_toggle(self) -> None:
                if server_ref._on_toggle is not None:
                    try:
                        server_ref._on_toggle()
                    except Exception:
                        pass
                body = b'{"ok":true}'
                self.send_response(200)
                self._send_cors()
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self) -> None:
                if self.path.startswith("/state"):
                    body = json.dumps(server_ref.get_state(), ensure_ascii=False).encode("utf-8")
                    self.send_response(200)
                    self._send_cors()
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                elif self.path.startswith("/deck/text"):
                    st = server_ref.get_state()
                    prayer = st.get("prayer_ar") or st.get("next_adhan_ar") or "أَقِمْ"
                    cd = st.get("countdown_text") or st.get("next_adhan_countdown") or "--:--"
                    phase = st.get("phase", "idle")
                    if phase in ("iqamah_window", "iqamah_urgent", "iqamah_now"):
                        label = f"إقامة {prayer}"
                    else:
                        label = prayer
                    body = f"{label}\n{cd}".encode("utf-8")
                    self.send_response(200)
                    self._send_cors()
                    self.send_header("Content-Type", "text/plain; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                elif self.path.startswith("/dismiss"):
                    self._trigger_dismiss()
                elif self.path.startswith("/toggle"):
                    self._trigger_toggle()
                elif self.path.startswith("/overlay"):
                    body = _OVERLAY_HTML.encode("utf-8")
                    self.send_response(200)
                    self._send_cors()
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                else:
                    self.send_response(404)
                    self.end_headers()

            def do_POST(self) -> None:
                if self.path.startswith("/dismiss"):
                    self._trigger_dismiss()
                elif self.path.startswith("/toggle"):
                    self._trigger_toggle()
                else:
                    self.send_response(404)
                    self.end_headers()

        try:
            self._httpd = ThreadingHTTPServer((self._host, self._port), _Handler)
            self._httpd.daemon_threads = True
            self._thread = threading.Thread(
                target=self._httpd.serve_forever,
                name="AqimLiveServer",
                daemon=True,
            )
            self._thread.start()
            return True
        except OSError:
            self._httpd = None
            return False

    def stop(self) -> None:
        if self._httpd is not None:
            try:
                self._httpd.shutdown()
                self._httpd.server_close()
            except Exception:
                pass
            self._httpd = None
            self._thread = None
