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
  }
  .hud {
    width: 344px;
    border-radius: 14px;
    padding: 12px 14px;
    display: flex;
    gap: 10px;
    background: linear-gradient(135deg, rgba(15, 20, 28, 0.92), rgba(10, 14, 20, 0.95));
    border: 1px solid rgba(16, 185, 129, 0.45);
    transition: opacity 0.25s ease;
  }
  .hud.hidden { opacity: 0; pointer-events: none; }
  .hud[data-urgency="warning"] { border-color: rgba(245, 158, 11, 0.55); }
  .hud[data-urgency="urgent"] { border-color: rgba(239, 68, 68, 0.7); }
  .stripe { width: 4px; border-radius: 99px; background: #10b981; flex-shrink: 0; }
  .hud[data-urgency="warning"] .stripe { background: #f59e0b; }
  .hud[data-urgency="urgent"] .stripe { background: #ef4444; }
  .body { flex: 1; }
  .top { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
  .badge { font-weight: 700; font-size: 14px; color: #10b981; }
  .hud[data-urgency="warning"] .badge { color: #f59e0b; }
  .hud[data-urgency="urgent"] .badge { color: #ef4444; }
  .timer { font-weight: 800; font-size: 19px; direction: ltr; font-variant-numeric: tabular-nums; }
  .msg { font-size: 12.5px; color: #cbd5e1; margin: 5px 0 8px; }
  .bar { height: 4px; border-radius: 99px; background: rgba(255,255,255,0.14); overflow: hidden; margin-bottom: 6px; }
  .bar-fill { height: 100%; background: #10b981; width: 100%; transition: width 0.5s linear; }
  .hud[data-urgency="urgent"] .bar-fill { background: #ef4444; }
  .foot { display: flex; justify-content: space-between; font-size: 11px; color: #94a3b8; }
</style>
</head>
<body>
  <div id="hud" class="hud hidden" data-urgency="calm">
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
  <script>
    async function poll() {
      try {
        const res = await fetch('/state', { cache: 'no-store' });
        const s = await res.json();
        const hud = document.getElementById('hud');
        if (!s.visible) { hud.classList.add('hidden'); return; }
        hud.classList.remove('hidden');
        hud.setAttribute('data-urgency', s.urgency || 'calm');
        document.getElementById('badge').textContent = s.badge_text || ('🕌 ' + (s.prayer_ar || ''));
        document.getElementById('timer').textContent = s.countdown_text || '--:--';
        document.getElementById('msg').textContent = s.message_text || '';
        document.getElementById('sub').textContent = s.sub_label || '';
        document.getElementById('city').textContent = s.city_name || '';
        const bar = document.getElementById('bar');
        if (s.progress_ratio > 0) {
          bar.style.display = 'block';
          document.getElementById('bar-fill').style.width = Math.max(4, Math.round((1 - s.progress_ratio) * 100)) + '%';
        } else {
          bar.style.display = 'none';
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
