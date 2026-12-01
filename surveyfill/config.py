from __future__ import annotations

import copy
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover - surfaced by the CLI
    yaml = None

DEFAULTS: dict = {
    "browser": "auto",          # auto | chrome | firefox | edge
    "headless": True,
    "delay": 0.18,              # seconds between page actions
    "jitter": 0.04,             # +/- random spread
    "timeout": 20,              # element wait, seconds
    "max_pages": 30,
    "retries": 1,
    "width": 1024,
    "height": 768,
    "images": False,            # lite mode: skip images
    "autofill": True,           # fill blanks (including written answers) instead of stopping
    "avoid": [
        "prefer not to say", "none of the above", "medical",
        "لا أريد الإفصاح",
    ],
    "text_pool": [
        "Good", "Very good", "Excellent", "Satisfied", "Yes", "No",
        "N/A", "Okay", "Agree", "Strongly agree", "Noted", "Thank you",
    ],
    "paragraph_pool": [
        "The process was clear and easy to follow. Everything worked as expected and I had no issues along the way.",
        "Overall the experience was positive. The instructions were straightforward and the steps were easy to complete.",
        "I found it useful and well organised. A short summary at the beginning would make it even easier to follow.",
        "It met my expectations. The flow was logical, and I was able to finish without needing extra help.",
    ],
    "scale_avoid_endpoints": False,
    "screenshot_on_error": True,
    "output_dir": "runs",
}


def load_config(path: str | Path | None = None) -> dict:
    """Defaults + optional YAML file. Unknown keys are kept."""
    config = copy.deepcopy(DEFAULTS)
    if path:
        candidate = Path(path)
        if not candidate.exists():
            raise FileNotFoundError(f"config not found: {candidate}")
        if yaml is None:
            raise RuntimeError("PyYAML is required to read a config file")
        data = yaml.safe_load(candidate.read_text(encoding="utf-8")) or {}
        if not isinstance(data, dict):
            raise ValueError("config file must contain a mapping")
        config.update(data)
    return config
