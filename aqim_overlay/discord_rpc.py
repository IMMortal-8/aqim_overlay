"""Lightweight pure-Python Discord Rich Presence (IPC) client for Aqim Overlay.

Communicates with the local Discord desktop client via Windows named pipes
(\\\\.\\pipe\\discord-ipc-0..9) with zero external dependencies and no blocking
of the Qt UI thread.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import json
import os
import struct
import sys
import threading
import time
from typing import Optional
import uuid

from aqim_overlay.config import AppConfig
from aqim_overlay.prayer_times import PrayerEntry, PrayerSnapshot
from aqim_overlay.version import MS_STORE_URL

DISCORD_CLIENT_ID = "1581812394852753523"
GITHUB_REPO_URL = "https://github.com/IMMortal-8/aqim_overlay"

# Authentic Hadiths from Sahih al-Bukhari & Sahih Muslim mapped by prayer
_HADITH_BY_PRAYER_AR = {
    "Fajr": "قال ﷺ: «رَكْعَتَا الفَجْرِ خَيْرٌ مِنَ الدُّنْيَا وَمَا فِيهَا» (رواه مسلم)",
    "Dhuhr": "قال ﷺ: «أَحَبُّ الأَعْمَالِ إِلَى اللَّهِ الصَّلَاةُ عَلَى وَقْتِهَا» (متفق عليه)",
    "Asr": "قال ﷺ: «مَنْ صَلَّى البَرْدَيْنِ دَخَلَ الجَنَّةَ» (متفق عليه)",
    "Maghrib": "قال ﷺ: «أَقْرَبُ مَا يَكُونُ العَبْدُ مِنْ رَبِّهِ وَهُوَ سَاجِدٌ» (رواه مسلم)",
    "Isha": "قال ﷺ: «مَنْ صَلَّى العِشَاءَ فِي جَمَاعَةٍ فَكَأَنَّمَا قَامَ نِصْفَ اللَّيْلِ» (رواه مسلم)",
    "Jumu'ah": "قال ﷺ: «خَيْرُ يَوْمٍ طَلَعَتْ عَلَيْهِ الشَّمْسُ يَوْمُ الجُمُعَةِ» (رواه مسلم)",
}

_HADITH_BY_PRAYER_EN = {
    "Fajr": 'Prophet ﷺ: "The two Sunnah rak\'ahs of Fajr are better than the world and all it contains." (Muslim)',
    "Dhuhr": 'Prophet ﷺ: "The most beloved deed to Allah is prayer performed on time." (Bukhari & Muslim)',
    "Asr": 'Prophet ﷺ: "Whoever prays the two cool prayers (Fajr & Asr) will enter Paradise." (Bukhari & Muslim)',
    "Maghrib": 'Prophet ﷺ: "The closest a servant comes to his Lord is while prostrating." (Muslim)',
    "Isha": 'Prophet ﷺ: "Whoever prays Isha in congregation, it is as if he prayed half the night." (Muslim)',
    "Jumu'ah": 'Prophet ﷺ: "The best day on which the sun has risen is Friday." (Muslim)',
}


def pick_authentic_hadith(prayer_key: str, prayer_label: str, lang: str = "ar") -> str:
    """Return a short authentic Hadith from Sahih Bukhari / Muslim for the prayer."""
    is_jumuah = prayer_label in ("الجمعة", "Jumu'ah")
    lookup = "Jumu'ah" if is_jumuah else prayer_key
    if lang == "en":
        return _HADITH_BY_PRAYER_EN.get(lookup, _HADITH_BY_PRAYER_EN["Dhuhr"])
    return _HADITH_BY_PRAYER_AR.get(lookup, _HADITH_BY_PRAYER_AR["Dhuhr"])


def build_discord_activity(
    snap: Optional[PrayerSnapshot],
    config: AppConfig,
    force_test: bool = False,
) -> Optional[dict]:
    """Build Discord Rich Presence activity dict, or None when it should be cleared."""
    if not getattr(config, "discord_rpc_enabled", True) and not force_test:
        return None

    lang = getattr(config, "ui_language", "ar")
    is_en = lang == "en"
    buttons = [
        {
            "label": "Get Aqim (Microsoft Store)" if is_en else "تحميل أَقِمْ (Microsoft Store)",
            "url": MS_STORE_URL,
        },
        {
            "label": "Open Source (GitHub)" if is_en else "المشروع على GitHub",
            "url": GITHUB_REPO_URL,
        },
    ]

    if force_test:
        p_key = snap.focus_prayer if snap else "Asr"
        p_label = snap.focus_prayer_ar if snap else ("Asr" if is_en else "العصر")
        end_ts = int((datetime.now() + timedelta(minutes=15)).timestamp())
        return {
            "details": (
                f"Heading to pray {p_label} — Time for Salah 🕌"
                if is_en
                else f"رايح أصلي {p_label} — قوموا للصلاة 🕌"
            ),
            "state": pick_authentic_hadith(p_key, p_label, lang=lang)[:128],
            "timestamps": {"end": end_ts},
            "assets": {
                "large_image": "aqim_logo",
                "large_text": "Aqim Overlay — Prayer Times" if is_en else "أَقِمْ — تذكير الصلاة",
            },
            "buttons": buttons,
        }

    if snap is None or snap.is_dismissed:
        return None

    now = snap.now
    active_entry: Optional[PrayerEntry] = None
    for entry in snap.today_entries:
        # Active from 5 minutes before Adhan until 22 minutes after Iqamah
        if entry.adhan - timedelta(minutes=5) <= now <= entry.iqamah + timedelta(minutes=22):
            active_entry = entry
            break

    if active_entry is None:
        return None

    p_label = active_entry.name_ar
    hadith = pick_authentic_hadith(active_entry.key, p_label, lang=lang)[:128]

    if now < active_entry.adhan:
        details = (
            f"Preparing for {p_label} prayer soon ⏳"
            if is_en
            else f"يستعد لصلاة {p_label} بعد قليل ⏳"
        )
        end_ts = int(active_entry.adhan.timestamp())
        timestamps = {"end": end_ts}
    elif now < active_entry.iqamah:
        details = (
            f"Heading to pray {p_label} — Time for Salah 🕌"
            if is_en
            else f"رايح أصلي {p_label} — قوموا للصلاة 🕌"
        )
        end_ts = int(active_entry.iqamah.timestamp())
        timestamps = {"end": end_ts}
    else:
        details = (
            f"In {p_label} prayer — Back shortly 🤲"
            if is_en
            else f"في صلاة {p_label} — راجع بعد قليل 🤲"
        )
        timestamps = {"start": int(active_entry.iqamah.timestamp())}

    return {
        "details": details[:128],
        "state": hadith,
        "timestamps": timestamps,
        "assets": {
            "large_image": "aqim_logo",
            "large_text": "Aqim Overlay — Prayer Times" if is_en else "أَقِمْ — تذكير الصلاة",
        },
        "buttons": buttons,
    }


class DiscordRpcClient:
    """Thread-safe Windows IPC client that pushes presence updates off the UI thread."""

    def __init__(self, client_id: str = DISCORD_CLIENT_ID) -> None:
        self._client_id = client_id
        self._lock = threading.Lock()
        self._pipe = None
        self._last_payload_json: Optional[str] = None
        self._pending_activity: Optional[dict] = None
        self._has_pending = False
        self._stop_event = threading.Event()
        self._wake_event = threading.Event()
        self._worker: Optional[threading.Thread] = None

    def start(self) -> None:
        if sys.platform != "win32":
            return
        if self._worker is not None and self._worker.is_alive():
            return
        self._stop_event.clear()
        self._worker = threading.Thread(
            target=self._run_loop, name="AqimDiscordRPC", daemon=True
        )
        self._worker.start()

    def set_activity(self, activity: Optional[dict]) -> None:
        if sys.platform != "win32":
            return
        serialized = json.dumps(activity, sort_keys=True, ensure_ascii=False)
        with self._lock:
            if serialized == self._last_payload_json and not self._has_pending:
                return
            self._pending_activity = activity
            self._has_pending = True
        self._wake_event.set()

    def clear(self) -> None:
        self.set_activity(None)

    def stop(self) -> None:
        self._stop_event.set()
        self._wake_event.set()
        self._close_pipe()

    def _close_pipe(self) -> None:
        if self._pipe is not None:
            try:
                self._pipe.close()
            except Exception:
                pass
            self._pipe = None

    def _write_frame(self, opcode: int, payload: dict) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        header = struct.pack("<II", opcode, len(data))
        self._pipe.write(header + data)
        self._pipe.flush()

    def _read_frame(self) -> Optional[dict]:
        raw_hdr = self._pipe.read(8)
        if not raw_hdr or len(raw_hdr) < 8:
            return None
        _op, length = struct.unpack("<II", raw_hdr)
        if length <= 0 or length > 1024 * 1024:
            return None
        body = self._pipe.read(length)
        return json.loads(body.decode("utf-8", errors="ignore"))

    def _connect(self) -> bool:
        for idx in range(10):
            pipe_path = rf"\\.\pipe\discord-ipc-{idx}"
            try:
                f = open(pipe_path, "r+b", buffering=0)
                self._pipe = f
                self._write_frame(0, {"v": 1, "client_id": self._client_id})
                resp = self._read_frame()
                if resp and resp.get("evt") == "ERROR":
                    self._close_pipe()
                    continue
                return True
            except OSError:
                self._close_pipe()
            except Exception:
                self._close_pipe()
        return False

    def _send_activity(self, activity: Optional[dict]) -> bool:
        # Don't open a pipe just to clear when we were never connected
        if activity is None and self._pipe is None:
            return True
        if self._pipe is None and not self._connect():
            return False
        payload = {
            "cmd": "SET_ACTIVITY",
            "args": {
                "pid": os.getpid(),
                "activity": activity,
            },
            "nonce": str(uuid.uuid4()),
        }
        try:
            self._write_frame(1, payload)
            resp = self._read_frame()
            if resp and resp.get("evt") == "ERROR":
                return False
            return True
        except Exception:
            self._close_pipe()
            return False

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            self._wake_event.wait(timeout=15.0)
            self._wake_event.clear()
            if self._stop_event.is_set():
                break

            with self._lock:
                if not self._has_pending:
                    continue
                activity = self._pending_activity
                self._has_pending = False

            ok = self._send_activity(activity)
            if ok:
                with self._lock:
                    self._last_payload_json = json.dumps(
                        activity, sort_keys=True, ensure_ascii=False
                    )
            else:
                # Discord may not be running yet; clear cache so next wake retries cleanly
                time.sleep(2.0)
                with self._lock:
                    self._last_payload_json = None
                    if activity is not None:
                        self._pending_activity = activity
                        self._has_pending = True
