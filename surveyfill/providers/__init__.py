from __future__ import annotations

from .base import Provider
from .google import GoogleProvider
from .microsoft import MicrosoftProvider

PROVIDERS = (GoogleProvider, MicrosoftProvider)


def detect(url: str) -> Provider:
    for provider in PROVIDERS:
        instance = provider()
        if instance.matches(url):
            return instance
    raise ValueError(
        "Unsupported form URL. This build reads Google Forms and Microsoft Forms links."
    )


__all__ = ["Provider", "GoogleProvider", "MicrosoftProvider", "detect"]
