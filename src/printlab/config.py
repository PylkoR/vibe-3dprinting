"""Project paths and printer configuration."""

from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]


def load_config() -> dict[str, Any]:
    """Read ``config/printer.yaml``."""
    with open(ROOT / "config" / "printer.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)
