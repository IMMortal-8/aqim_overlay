"""Build an unsigned Microsoft Store-ready MSIX package from dist/AqimOverlay.

Usage:
    python installer/msix/build_msix.py [--version 2.5.1]

Requirements:
    - PyInstaller output already built at dist/AqimOverlay/AqimOverlay.exe
    - Windows 10/11 SDK installed (makeappx.exe)

Note:
    Packages uploaded to Microsoft Partner Center do NOT need to be signed
    locally; Microsoft signs the MSIX automatically during Store certification.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from aqim_overlay.version import APP_VERSION  # noqa: E402


def find_makeappx() -> Path | None:
    which = shutil.which("makeappx.exe") or shutil.which("makeappx")
    if which:
        return Path(which)
    kits_root = Path(r"C:\Program Files (x86)\Windows Kits\10\bin")
    if kits_root.is_dir():
        candidates = sorted(kits_root.glob("10.*/x64/makeappx.exe"), reverse=True)
        if candidates:
            return candidates[0]
    return None


def to_msix_version(ver: str) -> str:
    clean = ver.strip().lstrip("vV")
    parts = [p for p in clean.split(".") if p.isdigit()]
    while len(parts) < 3:
        parts.append("0")
    return f"{parts[0]}.{parts[1]}.{parts[2]}.0"


def build_msix(version: str) -> Path:
    src_app = ROOT / "dist" / "AqimOverlay"
    if not (src_app / "AqimOverlay.exe").is_file():
        raise FileNotFoundError(
            f"PyInstaller build not found at {src_app}. "
            "Run: python -m PyInstaller --noconfirm --clean installer/AqimOverlay.spec"
        )

    makeappx = find_makeappx()
    if makeappx is None:
        raise FileNotFoundError(
            "Windows SDK makeappx.exe not found. Install Windows 10/11 SDK or build via GitHub Actions."
        )

    msix_ver = to_msix_version(version)
    stage_dir = ROOT / "build" / "msix_stage"
    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    stage_dir.mkdir(parents=True, exist_ok=True)

    # Copy PyInstaller bundle
    shutil.copytree(src_app, stage_dir / "AqimOverlay")

    # Copy Store PNG visual assets
    shutil.copytree(ROOT / "installer" / "msix" / "Assets", stage_dir / "Assets")

    # Render AppxManifest.xml with exact version
    manifest_src = (ROOT / "installer" / "msix" / "AppxManifest.xml").read_text(encoding="utf-8")
    manifest_out = re.sub(
        r'Version="[^"]+"',
        f'Version="{msix_ver}"',
        manifest_src,
        count=1,
    )
    (stage_dir / "AppxManifest.xml").write_text(manifest_out, encoding="utf-8")

    out_dir = ROOT / "dist" / "msix"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_msix = out_dir / "AqimOverlay.msix"
    if out_msix.exists():
        out_msix.unlink()

    cmd = [str(makeappx), "pack", "/d", str(stage_dir), "/p", str(out_msix), "/o"]
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    print(f"[OK] Built Microsoft Store MSIX ({msix_ver}): {out_msix}")
    return out_msix


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Aqim Overlay MSIX package for Microsoft Store")
    parser.add_argument("--version", default=APP_VERSION, help="App version (e.g. 2.5.1)")
    args = parser.parse_args()
    build_msix(args.version)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
