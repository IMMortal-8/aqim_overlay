"""Remote update checker, downloader, and safe self-updater for Aqim Overlay."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Callable, Optional
import zipfile

from packaging.version import InvalidVersion, Version
import requests

from aqim_overlay.config import APP_DIR, IS_FROZEN
from aqim_overlay.version import APP_VERSION


@dataclass
class UpdateCheckResult:
    status: str  # "up_to_date" | "update_available" | "not_configured" | "error"
    current_version: str = APP_VERSION
    latest_version: str = APP_VERSION
    changelog: str = ""
    download_url: str = ""
    release_url: str = ""
    published_at: str = ""
    sha256: str = ""
    message: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def _normalize_version(raw: str) -> str:
    cleaned = (raw or "").strip()
    if cleaned.lower().startswith("v"):
        cleaned = cleaned[1:]
    return cleaned


def is_newer_version(latest: str, current: str = APP_VERSION) -> bool:
    """Return True if `latest` is strictly newer than `current`."""
    lat_s = _normalize_version(latest)
    cur_s = _normalize_version(current)
    if not lat_s:
        return False
    try:
        return Version(lat_s) > Version(cur_s)
    except InvalidVersion:
        return lat_s != cur_s and lat_s > cur_s


def parse_update_payload(payload: dict, current_version: str = APP_VERSION) -> UpdateCheckResult:
    """Parse either a GitHub Releases API JSON or a custom manifest JSON."""
    if not isinstance(payload, dict):
        return UpdateCheckResult(
            status="error",
            current_version=current_version,
            message="صيغة ملف التحديث غير صالحة.",
        )

    # GitHub Releases API format
    if "tag_name" in payload:
        latest = _normalize_version(str(payload.get("tag_name", "")))
        changelog = str(payload.get("body") or "").strip()
        release_url = str(payload.get("html_url") or "").strip()
        published_at = str(payload.get("published_at") or "").strip()[:10]
        download_url = ""
        assets = payload.get("assets") or []
        if isinstance(assets, list):
            # When running as a frozen EXE, prefer the Windows .exe installer;
            # when running from Python source, prefer the .zip archive.
            preferred_exts = (".exe", ".zip") if IS_FROZEN else (".zip", ".exe")
            for ext in preferred_exts:
                for asset in assets:
                    name = str(asset.get("name", "")).lower()
                    url = str(asset.get("browser_download_url", ""))
                    if name.endswith(ext) and url:
                        download_url = url
                        break
                if download_url:
                    break
        if not download_url:
            download_url = str(payload.get("zipball_url") or "").strip()
        sha256 = ""
    else:
        # Custom JSON manifest format
        latest = _normalize_version(str(payload.get("version") or ""))
        changelog = str(payload.get("changelog") or payload.get("notes") or "").strip()
        download_url = str(payload.get("download_url") or payload.get("url") or "").strip()
        release_url = str(payload.get("release_url") or "").strip()
        published_at = str(payload.get("published_at") or payload.get("date") or "").strip()
        sha256 = str(payload.get("sha256") or "").strip().lower()

    if not latest:
        return UpdateCheckResult(
            status="error",
            current_version=current_version,
            message="لم يتم العثور على رقم الإصدار في رابط التحديث.",
        )

    if is_newer_version(latest, current_version):
        return UpdateCheckResult(
            status="update_available",
            current_version=current_version,
            latest_version=latest,
            changelog=changelog or "تحسينات عامة وإصلاحات للأخطاء.",
            download_url=download_url,
            release_url=release_url,
            published_at=published_at,
            sha256=sha256,
            message=f"يتوفر إصدار جديد ({latest}) جاهز للتثبيت!",
        )

    return UpdateCheckResult(
        status="up_to_date",
        current_version=current_version,
        latest_version=latest,
        changelog=changelog,
        download_url=download_url,
        release_url=release_url,
        published_at=published_at,
        sha256=sha256,
        message=f"التطبيق محدّث على آخر إصدار ({current_version}).",
    )


def check_for_updates(
    manifest_url: str,
    current_version: str = APP_VERSION,
    timeout: float = 8.0,
) -> UpdateCheckResult:
    """Fetch remote manifest or GitHub release and compare versions."""
    url = (manifest_url or "").strip()
    if not url:
        return UpdateCheckResult(
            status="not_configured",
            current_version=current_version,
            message="لم يتم تعيين رابط خادم التحديثات بعد. يمكنك إضافة رابط GitHub Releases أو ملف version.json أدناه.",
        )

    try:
        resp = requests.get(
            url,
            headers={
                "Accept": "application/vnd.github+json, application/json",
                "User-Agent": f"AqimOverlay/{current_version}",
            },
            timeout=timeout,
        )
        resp.raise_for_status()
        payload = resp.json()
        return parse_update_payload(payload, current_version=current_version)
    except requests.RequestException as exc:
        return UpdateCheckResult(
            status="error",
            current_version=current_version,
            message=f"تعذر الاتصال بخادم التحديثات: {exc}",
        )
    except Exception as exc:
        return UpdateCheckResult(
            status="error",
            current_version=current_version,
            message=f"حدث خطأ أثناء قراءة التحديث: {exc}",
        )


def download_update_package(
    download_url: str,
    expected_sha256: str = "",
    progress_cb: Optional[Callable[[int], None]] = None,
    timeout: float = 45.0,
) -> Path:
    """Download an update archive (.zip) or installer (.exe) and optionally verify SHA-256."""
    if not download_url:
        raise ValueError("لا يوجد رابط تنزيل صالح لهذا الإصدار.")

    stage_root = Path(tempfile.gettempdir()) / "aqim_overlay_update"
    if stage_root.exists():
        shutil.rmtree(stage_root, ignore_errors=True)
    stage_root.mkdir(parents=True, exist_ok=True)

    lower_url = download_url.lower().split("?")[0]
    ext = ".exe" if lower_url.endswith(".exe") else ".zip"
    target_path = stage_root / f"aqim_update{ext}"

    hasher = hashlib.sha256()
    with requests.get(
        download_url,
        stream=True,
        headers={"User-Agent": f"AqimOverlay/{APP_VERSION}"},
        timeout=timeout,
    ) as resp:
        resp.raise_for_status()
        total = int(resp.headers.get("Content-Length") or 0)
        downloaded = 0
        with target_path.open("wb") as fh:
            for chunk in resp.iter_content(chunk_size=65536):
                if not chunk:
                    continue
                fh.write(chunk)
                hasher.update(chunk)
                downloaded += len(chunk)
                if progress_cb and total > 0:
                    pct = min(99, int((downloaded * 100) / total))
                    progress_cb(pct)

    if expected_sha256:
        actual = hasher.hexdigest().lower()
        if actual != expected_sha256.strip().lower():
            target_path.unlink(missing_ok=True)
            raise ValueError("فشل التحقق من سلامة الملف (SHA-256 غير مطابق).")

    if progress_cb:
        progress_cb(100)
    return target_path


def _find_extracted_source_dir(extract_dir: Path) -> Path:
    """Locate the actual aqim_overlay folder inside an extracted archive."""
    # Direct layout: main.py inside extract_dir
    if (extract_dir / "main.py").exists():
        return extract_dir
    # Nested aqim_overlay/main.py
    direct_sub = extract_dir / "aqim_overlay"
    if (direct_sub / "main.py").exists():
        return direct_sub
    # GitHub zipball layout: repo-hash/aqim_overlay/main.py or repo-hash/main.py
    children = [p for p in extract_dir.iterdir() if p.is_dir()]
    if len(children) == 1:
        root = children[0]
        if (root / "main.py").exists():
            return root
        if (root / "aqim_overlay" / "main.py").exists():
            return root / "aqim_overlay"
    return extract_dir


def prepare_and_launch_updater(
    package_path: Path,
    app_dir: Path = APP_DIR,
) -> bool:
    """
    Apply a downloaded update safely on Windows:
    - For .exe: launch the installer directly.
    - For .zip: extract to temp, launch a detached .bat script that waits for the
      current process to exit, copies new files while preserving settings.json &
      cache.json, and restarts Aqim Overlay.
    """
    if not package_path.exists():
        return False

    if package_path.suffix.lower() == ".exe":
        # Launch Inno Setup detached so it survives parent exit and performs silent in-place upgrade + relaunch
        creation_flags = 0
        if sys.platform == "win32":
            creation_flags = (
                subprocess.CREATE_NEW_PROCESS_GROUP
                | subprocess.DETACHED_PROCESS
            )
        subprocess.Popen(
            [str(package_path), "/SILENT", "/CLOSEAPPLICATIONS", "/RESTARTAPPLICATIONS"],
            creationflags=creation_flags,
            close_fds=True,
        )
        return True

    extract_dir = package_path.parent / "extracted"
    if extract_dir.exists():
        shutil.rmtree(extract_dir, ignore_errors=True)
    extract_dir.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(package_path, "r") as zf:
        zf.extractall(extract_dir)

    src_dir = _find_extracted_source_dir(extract_dir)

    pythonw = Path(sys.executable).with_name("pythonw.exe")
    launcher_exe = str(pythonw if pythonw.exists() else Path(sys.executable))
    pid = os.getpid()

    bat_path = package_path.parent / "apply_update.bat"
    bat_content = f"""@echo off
chcp 65001 >nul
set "PID={pid}"
set "SRC={src_dir}"
set "DST={app_dir}"

:waitloop
tasklist /FI "PID eq %PID%" 2>NUL | find /I "%PID%" >NUL
if "%ERRORLEVEL%"=="0" (
    timeout /t 1 /nobreak >nul
    goto waitloop
)

robocopy "%SRC%" "%DST%" /E /IS /IT /XF settings.json cache.json /XD __pycache__ .git >nul
start "" "{launcher_exe}" "{app_dir / 'main.py'}"
exit /b 0
"""
    bat_path.write_text(bat_content, encoding="utf-8")

    creation_flags = 0
    if sys.platform == "win32":
        creation_flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
    subprocess.Popen(
        ["cmd.exe", "/c", str(bat_path)],
        creationflags=creation_flags,
        close_fds=True,
    )
    return True
