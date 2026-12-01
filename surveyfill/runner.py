from __future__ import annotations

import datetime as _dt
import json
import random
import time
from dataclasses import dataclass, field
from pathlib import Path

from selenium.common.exceptions import WebDriverException
from selenium.webdriver.common.by import By

from . import model as m
from .answers import AnswerBook, build_book, normalise_answer, random_answer
from .prompts import write_prompt, write_theory_template
from .util import clean, pause, truncate

MAX_PAGES_HARD = 40


def _blank(value) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, (list, tuple, set, dict)):
        return not value
    return False


@dataclass
class RunOptions:
    count: int = 1
    random: bool = False
    autofill: bool = True
    dry_run: bool = False
    shots: bool = False
    max_pages: int = 30
    retries: int = 1
    output_dir: str = "runs"
    quiet: bool = False


@dataclass
class RunResult:
    index: int
    status: str
    seconds: float
    error: str = ""
    missing: list[str] = field(default_factory=list)
    shot: str = ""

    def to_dict(self) -> dict:
        data = {
            "index": self.index,
            "status": self.status,
            "seconds": round(self.seconds, 2),
        }
        if self.error:
            data["error"] = self.error
        if self.missing:
            data["missing"] = self.missing
        if self.shot:
            data["shot"] = self.shot
        return data


def _shot(driver, output_dir: str, index: int) -> str:
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    path = str(Path(output_dir) / f"submission-{index:02d}.png")
    try:
        driver.save_screenshot(path)
        return path
    except WebDriverException:
        return ""


def _sweep(provider, driver, config: dict) -> None:
    try:
        provider.sweep(driver, config)
    except Exception:  # noqa: BLE001 - best-effort recovery
        pass


def collect(driver, provider, config: dict, seed: int | None = None) -> list[m.Question]:
    """Walk the form with random answers and return every question, without submitting."""
    rng = random.Random(seed)
    questions: list[m.Question] = []
    provider.page = 1
    provider.qbase = 0
    seen: set[tuple[str, int]] = set()
    max_pages = min(int(config.get("max_pages", 30)), MAX_PAGES_HARD)

    for _ in range(max_pages):
        page_questions = provider.extract(driver)
        for question in page_questions:
            key = (question.qid, question.page)
            if key in seen:
                continue
            seen.add(key)
            questions.append(question)

        for question in page_questions:
            value = random_answer(question, config, rng)
            if value is not None:
                provider.answer(driver, question, value)

        provider.qbase = len(questions)
        action = provider.advance(driver, submit=False)
        if action in ("ready_to_submit", "submitted", "end"):
            break
        if action == "blocked":
            _sweep(provider, driver, config)
            action = provider.advance(driver, submit=False)
            if action in ("ready_to_submit", "submitted", "end"):
                break
            if action != "next":
                break
        pause(config.get("delay", 0.18), config.get("jitter", 0.04))

    # Renumber globally so ids stay stable across pages.
    for index, question in enumerate(questions, start=1):
        question.qid = f"q{index:02d}"
    return questions


def prepare(driver, provider, url: str, config: dict, answers_path: str, prompt_path: str, seed: int | None = None) -> tuple[list[m.Question], AnswerBook, str]:
    provider.page = 1
    driver.get(url)
    provider.ready(driver)
    title = provider.title(driver)
    questions = collect(driver, provider, config, seed)
    book = build_book(questions, config, seed)
    book.save(answers_path, url, title, seed)
    write_prompt(prompt_path, title, questions)
    theory_path = str(Path(prompt_path).with_name("theory-answers.yaml"))
    write_theory_template(theory_path, title, questions)
    return questions, book, title


def run_submissions(driver, provider, url: str, book: AnswerBook | None, config: dict, options: RunOptions) -> list[RunResult]:
    results: list[RunResult] = []
    rng = random.Random()
    max_pages = min(int(options.max_pages), MAX_PAGES_HARD)

    for index in range(1, options.count + 1):
        started = time.time()
        provider.page = 1
        provider.qbase = 0
        missing: list[str] = []
        error = ""
        status = "failed"

        try:
            driver.get(url)
            provider.ready(driver)
        except WebDriverException as exc:
            results.append(RunResult(index, "failed", time.time() - started, error=f"page load: {exc}"))
            continue

        for _ in range(max_pages):
            questions = provider.extract(driver)
            if not questions:
                error = "no questions detected on this page"
                break

            for question in questions:
                value, _source = book.resolve(question) if book else (None, None)
                if _blank(value) and (options.random or options.autofill):
                    value = random_answer(question, config, rng)
                if _blank(value):
                    if question.required:
                        missing.append(f"{question.qid} ({truncate(question.text, 48)})")
                    continue
                value = normalise_answer(question, value)
                provider.answer(driver, question, value)

            provider.qbase += len(questions)

            if missing:
                error = "missing answers for required questions"
                break

            if options.dry_run:
                status = "dry"
                break

            action = provider.advance(driver, submit=True)
            if action == "submitted":
                status = "submitted"
                break
            if action == "blocked":
                errors = provider.errors(driver)
                _sweep(provider, driver, config)
                action = provider.advance(driver, submit=True)
                if action == "submitted":
                    status = "submitted"
                    break
                error = "; ".join(errors) or "the form blocked the submission"
                break
            if action == "end":
                error = "no submit button found"
                break

        seconds = time.time() - started
        shot = ""
        if options.shots or (error and config.get("screenshot_on_error", True)):
            shot = _shot(driver, options.output_dir, index)
        result = RunResult(index, status, seconds, error=error, missing=missing, shot=shot)
        results.append(result)

        if not options.quiet:
            mark = {"submitted": "✓", "dry": "•"}.get(status, "✗")
            line = f"{mark} {index}/{options.count} {status}  {seconds:.1f}s"
            if error:
                line += f"  — {error}"
            print(line)

        try:
            driver.delete_all_cookies()
        except WebDriverException:
            pass

        if status != "submitted" and options.retries > 0 and not options.dry_run:
            for attempt in range(1, options.retries + 1):
                if not options.quiet:
                    print(f"  retry {attempt}/{options.retries}…")
                retry = _retry_once(driver, provider, url, book, config, options, index, rng)
                if retry.status == "submitted":
                    retry.index = index
                    results[-1] = retry
                    break

    return results


def _retry_once(driver, provider, url, book, config, options, index, rng) -> RunResult:
    started = time.time()
    provider.page = 1
    provider.qbase = 0
    status = "failed"
    error = ""
    try:
        driver.get(url)
        provider.ready(driver)
        for _ in range(min(options.max_pages, MAX_PAGES_HARD)):
            questions = provider.extract(driver)
            for question in questions:
                value, _ = book.resolve(question) if book else (None, None)
                if _blank(value) and (options.random or options.autofill):
                    value = random_answer(question, config, rng)
                if _blank(value):
                    continue
                provider.answer(driver, question, normalise_answer(question, value))
            provider.qbase += len(questions)
            action = provider.advance(driver, submit=True)
            if action == "submitted":
                status = "submitted"
                break
            if action == "blocked":
                _sweep(provider, driver, config)
                if provider.advance(driver, submit=True) == "submitted":
                    status = "submitted"
                    break
                error = "; ".join(provider.errors(driver)) or "blocked"
                break
            if action == "end":
                error = "no submit button"
                break
    except WebDriverException as exc:
        error = str(exc)
    return RunResult(index, status, time.time() - started, error=error)


def write_report(results: list[RunResult], url: str, provider_name: str, output_dir: str) -> str:
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    stamp = _dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = Path(output_dir) / f"run-{stamp}.json"
    submitted = sum(1 for result in results if result.status == "submitted")
    payload = {
        "url": url,
        "provider": provider_name,
        "started": _dt.datetime.now().replace(microsecond=0).isoformat(),
        "count": len(results),
        "submitted": submitted,
        "failed": sum(1 for result in results if result.status == "failed"),
        "seconds": round(sum(result.seconds for result in results), 2),
        "runs": [result.to_dict() for result in results],
    }
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return str(path)
