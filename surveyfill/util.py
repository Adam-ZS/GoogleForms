from __future__ import annotations

import random
import re
import time
import unicodedata


def clean(text: str | None) -> str:
    """Collapse whitespace and strip invisible bidi marks."""
    if not text:
        return ""
    text = text.replace("\u200e", "").replace("\u200f", "").replace("\ufeff", "")
    return re.sub(r"\s+", " ", text).strip()


def norm(text: str | None) -> str:
    """Comparison key: unicode-folded, lower-case, punctuation-tolerant."""
    text = unicodedata.normalize("NFKC", clean(text))
    text = text.replace("’", "'").replace("“", '"').replace("”", '"')
    text = re.sub(r"\s+", " ", text).strip().lower()
    return text.strip("* ").strip()


def truncate(text: str | None, width: int = 78) -> str:
    text = clean(text)
    if len(text) <= width:
        return text
    return text[: width - 1].rstrip() + "…"


def slug(text: str, width: int = 40) -> str:
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text or "").strip("-").lower()
    return text[:width] or "form"


def pause(base: float = 0.5, spread: float = 0.25) -> None:
    """A short, jittered wait so pages finish rendering between actions."""
    if base <= 0:
        return
    time.sleep(max(0.0, random.uniform(base - spread, base + spread)))


def looks_numeric(text: str) -> bool:
    return bool(re.fullmatch(r"[-+]?\d+(?:[.,]\d+)?", clean(text)))


def as_list(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [part.strip() for part in value.split(",") if part.strip()]
    if isinstance(value, (list, tuple, set)):
        return [str(item).strip() for item in value if str(item).strip()]
    return [str(value)]


def as_map(value) -> dict[str, str]:
    if isinstance(value, dict):
        return {str(k): str(v) for k, v in value.items()}
    return {}


def first_line(text: str) -> str:
    for line in (text or "").splitlines():
        if line.strip():
            return line.strip()
    return ""


OTHER_LABELS = {
    "other",
    "otros",
    "otro",
    "otra",
    "autre",
    "autres",
    "andere",
    "anderes",
    "outro",
    "outra",
    "أخرى",
    "أخر",
    "другое",
    "inne",
    "inny",
    "autre chose",
    "otro:",
}


def is_other(label: str) -> bool:
    """True when a choice label is the provider's free-text escape hatch."""
    key = norm(label).strip(" .:;-")
    if not key:
        return False
    if key in OTHER_LABELS:
        return True
    return key.startswith("other ") or key.startswith("other,") or key.startswith("other:")
