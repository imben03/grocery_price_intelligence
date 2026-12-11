"""Project paths and settings.

Anything you might want to change (dates, items, file locations) lives in
config/settings.yaml, so the code itself never hard-codes it.
"""

from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SETTINGS_FILE = PROJECT_ROOT / "config" / "settings.yaml"


def load_settings() -> dict:
    # Read fresh every time so edits show up without restarting a notebook.
    with SETTINGS_FILE.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def project_path(key: str) -> Path:
    """Absolute path for an entry under ``paths:`` in settings.yaml.

    Folders are created on first use so callers can write to them straight away.
    """
    path = PROJECT_ROOT / load_settings()["paths"][key]
    if not path.suffix:
        path.mkdir(parents=True, exist_ok=True)
    return path
