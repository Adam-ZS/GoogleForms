from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.firefox.service import Service as FirefoxService

CHROME_NAMES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser")
CHROMEDRIVER_NAMES = ("chromedriver", "chromium-driver")
GECKO_NAMES = ("geckodriver",)
EDGE_NAMES = ("microsoft-edge", "microsoft-edge-stable", "msedge")
EDGEDRIVER_NAMES = ("msedgedriver",)

WINDOWS_HINTS = {
    "chrome": [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ],
    "edge": [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ],
    "firefox": [
        r"C:\Program Files\Mozilla Firefox\firefox.exe",
    ],
}


def _which(names: tuple[str, ...]) -> str | None:
    for name in names:
        found = shutil.which(name)
        if found:
            return found
    return None


def _first_file(paths: list[str]) -> str | None:
    for path in paths:
        if Path(path).exists():
            return path
    return None


def _binary(kind: str, explicit: str | None) -> str | None:
    if explicit:
        return explicit
    if sys.platform.startswith("win"):
        return _first_file(WINDOWS_HINTS.get(kind, []))
    if kind == "chrome":
        return _which(CHROME_NAMES)
    if kind == "edge":
        return _which(EDGE_NAMES)
    if kind == "firefox":
        return _which(("firefox",))
    return None


def _driver(kind: str, explicit: str | None) -> str | None:
    if explicit:
        return explicit
    env = {
        "chrome": "CHROMEDRIVER",
        "edge": "EDGEDRIVER",
        "firefox": "GECKODRIVER",
    }.get(kind)
    if env and os.environ.get(env):
        return os.environ[env]
    if kind == "chrome":
        return _which(CHROMEDRIVER_NAMES)
    if kind == "edge":
        return _which(EDGEDRIVER_NAMES)
    if kind == "firefox":
        return _which(GECKO_NAMES)
    return None


def _chrome(headless: bool, width: int, height: int, binary: str | None, driver: str | None, images: bool):
    options = ChromeOptions()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument(f"--window-size={width},{height}")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-background-networking")
    options.add_argument("--disable-default-apps")
    options.add_argument("--disable-sync")
    options.add_argument("--metrics-recording-only")
    options.add_argument("--no-first-run")
    options.add_argument("--mute-audio")
    options.add_argument("--lang=en-US")
    if not images:
        options.add_argument("--blink-settings=imagesEnabled=false")
    options.page_load_strategy = "eager"
    if binary:
        options.binary_location = binary
    service = ChromeService(executable_path=driver) if driver else ChromeService()
    return webdriver.Chrome(service=service, options=options)


def _edge(headless: bool, width: int, height: int, binary: str | None, driver: str | None, images: bool):
    options = EdgeOptions()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument(f"--window-size={width},{height}")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-extensions")
    options.add_argument("--no-first-run")
    options.add_argument("--mute-audio")
    if not images:
        options.add_argument("--blink-settings=imagesEnabled=false")
    options.page_load_strategy = "eager"
    if binary:
        options.binary_location = binary
    service = EdgeService(executable_path=driver) if driver else EdgeService()
    return webdriver.Edge(service=service, options=options)


def _firefox(headless: bool, width: int, height: int, binary: str | None, driver: str | None, images: bool):
    options = FirefoxOptions()
    if headless:
        options.add_argument("-headless")
    options.add_argument(f"--width={width}")
    options.add_argument(f"--height={height}")
    if not images:
        options.set_preference("permissions.default.image", 2)
        options.set_preference("dom.image.srcset.enabled", False)
    options.page_load_strategy = "eager"
    if binary:
        options.binary_location = binary
    service = FirefoxService(executable_path=driver) if driver else FirefoxService()
    return webdriver.Firefox(service=service, options=options)


def build_driver(
    kind: str = "auto",
    headless: bool = True,
    timeout: int = 20,
    width: int = 1024,
    height: int = 768,
    binary: str | None = None,
    driver: str | None = None,
    images: bool = False,
):
    """Create a driver, trying the requested browser then sensible fallbacks."""
    requested = (kind or "auto").lower()
    order = [requested] if requested != "auto" else ["chrome", "firefox", "edge"]
    errors: list[str] = []

    for name in order:
        try:
            path = _binary(name, binary)
            drv = _driver(name, driver)
            if name == "chrome":
                return _chrome(headless, width, height, path, drv, images)
            if name == "edge":
                return _edge(headless, width, height, path, drv, images)
            if name == "firefox":
                return _firefox(headless, width, height, path, drv, images)
            errors.append(f"{name}: unknown browser")
        except Exception as exc:  # noqa: BLE001 - fall through to the next engine
            errors.append(f"{name}: {exc}")

    raise RuntimeError(
        "Could not start a browser. Install Chrome, Firefox or Edge, or set "
        "browser/driver paths in config.yaml.\n  " + "\n  ".join(errors)
    )
