"""Application version and remote update defaults for Aqim Overlay."""

from __future__ import annotations

APP_NAME = "AqimOverlay"
APP_DISPLAY_NAME_AR = "أَقِمْ"
APP_VERSION = "2.5.1"

# Default remote update manifest URL (GitHub Releases API — used by standalone GitHub edition).
# Users or maintainers can change this anytime from the Updates tab in settings.
DEFAULT_UPDATE_URL = "https://api.github.com/repos/IMMortal-8/aqim_overlay/releases/latest"

# Official Microsoft Store product identity (used when running as MSIX Store package).
MS_STORE_PRODUCT_ID = "9P18PPPX1B5G"
MS_STORE_URL = f"https://apps.microsoft.com/detail/{MS_STORE_PRODUCT_ID}"
MS_STORE_PROTOCOL_URL = f"ms-windows-store://pdp/?productid={MS_STORE_PRODUCT_ID}"
