"""Load project settings and resolve paths from the project root."""
from __future__ import annotations

from pathlib import Path

import yaml

# src/utils/config.py -> project root is two levels above src/
PROJECT_ROOT = Path(__file__).resolve().parents[2]
SETTINGS_FILE = PROJECT_ROOT / "config" / "settings.yaml"


def load_settings() -> dict:
    """Read config/settings.yaml into a dict."""
    with open(SETTINGS_FILE, encoding="utf-8") as f:
        return yaml.safe_load(f)


def project_path(key: str) -> Path:
    """Return an absolute path for a key under `paths:` in settings.yaml.

    Example: project_path("raw") -> <project>/data/raw
    """
    settings = load_settings()
    path = PROJECT_ROOT / settings["paths"][key]
    if path.suffix == "":  # it's a folder
        path.mkdir(parents=True, exist_ok=True)
    return path
