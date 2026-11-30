"""Local smoke test: serves the mock forms and drives them with Chrome."""
from __future__ import annotations

import http.server
import os
import socketserver
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from surveyfill.answers import build_book  # noqa: E402
from surveyfill.browser import build_driver  # noqa: E402
from surveyfill.config import DEFAULTS  # noqa: E402
from surveyfill.providers.google import GoogleProvider  # noqa: E402
from surveyfill.providers.microsoft import MicrosoftProvider  # noqa: E402
from surveyfill.runner import RunOptions, collect, run_submissions  # noqa: E402
from surveyfill.util import norm  # noqa: E402

PORT = 8766


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


class Server(socketserver.TCPServer):
    allow_reuse_address = True


def serve() -> socketserver.TCPServer:
    os.chdir(HERE)
    httpd = Server(("127.0.0.1", PORT), Quiet)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def set_answer(book, text: str, value) -> None:
    entry = book.by_text.get(norm(text))
    if entry is None:
        raise AssertionError(f"no answer entry for {text!r}")
    entry["answer"] = value
    entry["source"] = "test"


def run_case(driver, provider, url: str, answers: dict, expected: list[str], out: str) -> None:
    provider.page = 1
    provider.qbase = 0
    driver.get(url)
    provider.ready(driver)
    questions = collect(driver, provider, DEFAULTS, 7)
    got = [question.qtype for question in questions]
    print(f"\n{provider.name}: {len(questions)} questions")
    for question in questions:
        print(f"  {question.qid} {question.qtype:<14} {question.text}")
    if got != expected:
        raise AssertionError(f"{provider.name} types\n  expected {expected}\n  got      {got}")

    book = build_book(questions, DEFAULTS, 7)
    for text, value in answers.items():
        set_answer(book, text, value)

    options = RunOptions(count=1, shots=True, output_dir=out, retries=0, quiet=False)
    results = run_submissions(driver, provider, url, book, DEFAULTS, options)
    print(f"{provider.name} result: {results[0].status} {results[0].error}")
    if results[0].status != "submitted":
        raise AssertionError(f"{provider.name} did not submit: {results[0]}")


def main() -> int:
    httpd = serve()
    browser = os.environ.get("SURVEYFILL_BROWSER", "chrome")
    paths = {
        "chrome": ("/usr/bin/chromium", "/usr/bin/chromedriver"),
        "firefox": ("/usr/bin/firefox", "/usr/bin/geckodriver"),
    }[browser]
    driver = build_driver(browser, True, 20, 1280, 900, binary=paths[0], driver=paths[1])
    try:
        run_case(
            driver, GoogleProvider(),
            f"http://127.0.0.1:{PORT}/mock_google.html",
            {
                "Full name": "Test User",
                "Pick one": "Beta",
                "Pick any": ["Red", "Blue"],
                "Choose a track": "Engineering",
                "Explain your choice": "Because it fits.",
                "Preferred date": "2026-12-01",
                "Preferred time": "14:30",
                "Rate the idea": "4",
                "Rate each area": {"Speed": "Good", "Design": "Great"},
                "Which extras": {"Feature A": ["Needed"], "Feature B": ["Nice"]},
            },
            ["short", "radio", "checkbox", "dropdown", "paragraph",
             "date", "time", "scale", "grid_radio", "grid_checkbox"],
            "/tmp/opencode/smoke-google",
        )
        run_case(
            driver, MicrosoftProvider(),
            f"http://127.0.0.1:{PORT}/mock_ms.html",
            {
                "Full name": "Test User",
                "Pick one": "Beta",
                "Pick any": ["Red", "Blue"],
                "Choose a track": "Engineering",
                "Explain your choice": "Because it fits.",
                "Preferred date": "2026-12-01",
                "Preferred time": "14:30",
                "Rate the idea": "4",
                "Rate each area": {"Speed": "Good", "Design": "Great"},
                "Which extras": {"Feature A": ["Needed"], "Feature B": ["Nice"]},
            },
            ["short", "radio", "checkbox", "dropdown", "paragraph",
             "date", "time", "rating", "grid_radio", "grid_checkbox"],
            "/tmp/opencode/smoke-ms",
        )
    finally:
        driver.quit()
        httpd.shutdown()
    print("\nall smoke tests passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
