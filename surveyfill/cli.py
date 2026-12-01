from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .answers import AnswerBook
from .browser import build_driver
from .config import load_config
from .prompts import load_reply
from .providers import detect
from .runner import RunOptions, collect, prepare, run_submissions, write_report
from .util import truncate

BANNER_WIDTH = 72


def _rule(char: str = "─") -> str:
    return char * BANNER_WIDTH


def _print_banner(banner: str, app: str) -> None:
    if banner:
        print(banner.rstrip())
    print(_rule())
    print(f"  {app}")
    print(_rule())
    print()


def _summary(results, url: str, provider_name: str, output_dir: str) -> None:
    submitted = sum(1 for result in results if result.status == "submitted")
    failed = sum(1 for result in results if result.status == "failed")
    dry = sum(1 for result in results if result.status == "dry")
    total = sum(result.seconds for result in results)
    print()
    print(_rule())
    bits = [f"{len(results)} run{'s' if len(results) != 1 else ''}", f"{submitted} submitted"]
    if failed:
        bits.append(f"{failed} failed")
    if dry:
        bits.append(f"{dry} dry")
    bits.append(f"{total:.1f}s")
    print("  " + " · ".join(bits))
    if results and any(result.missing for result in results):
        missing = [item for result in results for item in result.missing]
        if missing:
            print("  missing answers:")
            for item in dict.fromkeys(missing):
                print(f"    - {item}")
    try:
        path = write_report(results, url, provider_name, output_dir)
        print(f"  log: {path}")
    except OSError as exc:
        print(f"  log: could not write ({exc})")
    print(_rule())


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--config", help="YAML config file")
    parser.add_argument("--browser", choices=["auto", "chrome", "firefox", "edge"], help="browser engine")
    parser.add_argument("--provider", choices=["google", "microsoft"], help="force a provider (local test pages)")
    parser.add_argument("--headed", action="store_true", help="show the browser window")
    parser.add_argument("--delay", type=float, help="seconds between actions")
    parser.add_argument("--seed", type=int, help="seed for reproducible random answers")
    parser.add_argument("--binary", help="path to the browser executable")
    parser.add_argument("--driver", help="path to the webdriver executable")
    parser.add_argument("--images", action="store_true", help="load images (slower, off by default)")
    parser.add_argument("--quiet", action="store_true", help="only print the summary")


def build_parser(app: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=app,
        description="Read, fill and submit Google Forms or Microsoft Forms.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_prepare = sub.add_parser("prepare", help="inspect a form and write an editable answer file")
    p_prepare.add_argument("url")
    p_prepare.add_argument("-o", "--out", default="answers.yaml", help="answer file to write")
    p_prepare.add_argument("--prompts", default="prompts.md", help="written-answer prompt file")
    _add_common(p_prepare)

    p_fill = sub.add_parser("fill", aliases=["run"], help="fill and submit the form")
    p_fill.add_argument("url")
    p_fill.add_argument("-a", "--answers", help="answer file from `prepare`")
    p_fill.add_argument("--theory", help="YAML reply from your assistant")
    p_fill.add_argument("-n", "--count", type=int, default=1, help="number of submissions")
    p_fill.add_argument("--random", action="store_true", help="ignore the answer file and pick at random")
    p_fill.add_argument("--dry-run", action="store_true", help="fill without submitting")
    p_fill.add_argument("--shots", action="store_true", help="save a screenshot of every run")
    p_fill.add_argument("--out", default="runs", help="folder for logs and screenshots")
    p_fill.add_argument("--max-pages", type=int, default=30)
    p_fill.add_argument("--retries", type=int, default=1)
    _add_common(p_fill)

    p_inspect = sub.add_parser("inspect", help="dump every question as JSON")
    p_inspect.add_argument("url")
    p_inspect.add_argument("-o", "--out", default="form.json")
    _add_common(p_inspect)

    return parser


def _config(args) -> dict:
    config = load_config(getattr(args, "config", None))
    if getattr(args, "browser", None):
        config["browser"] = args.browser
    if getattr(args, "headed", False):
        config["headless"] = False
    if getattr(args, "delay", None) is not None:
        config["delay"] = args.delay
    if getattr(args, "binary", None):
        config["binary"] = args.binary
    if getattr(args, "driver", None):
        config["driver"] = args.driver
    if getattr(args, "images", False):
        config["images"] = True
    return config


def _driver(config: dict):
    return build_driver(
        kind=config.get("browser", "auto"),
        headless=bool(config.get("headless", True)),
        timeout=int(config.get("timeout", 20)),
        width=int(config.get("width", 1024)),
        height=int(config.get("height", 768)),
        binary=config.get("binary"),
        driver=config.get("driver"),
        images=bool(config.get("images", False)),
    )


def _wizard(banner: str, app: str) -> list[str]:
    """Ask for the link and a few options when launched with no arguments."""
    _print_banner(banner, app)
    print("  Interactive mode — press Enter to accept a default.")
    print()
    try:
        url = input("  Paste form link: ").strip()
        if not url:
            print("  Nothing to do.")
            return []
        count = input("  How many responses? [1]: ").strip() or "1"
        theory = input("  Theory answer file (optional): ").strip()
        headed = input("  Show the browser? [y/N]: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return []

    try:
        count = str(max(1, int(count)))
    except ValueError:
        count = "1"

    argv = ["fill", url, "-n", count]
    if theory:
        argv += ["--theory", theory]
    if headed.startswith("y"):
        argv += ["--headed"]
    print()
    return argv


def main(argv: list[str] | None = None, banner: str = "", app: str = "Form Auto Filler") -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    preprinted = False
    if not argv:
        argv = _wizard(banner, app)
        if not argv:
            return 0
        preprinted = True
    elif argv[0] not in {"prepare", "fill", "run", "inspect"} and not argv[0].startswith("-"):
        argv = ["fill", *argv]

    parser = build_parser(app)
    args = parser.parse_args(argv)
    if not args.quiet and not preprinted:
        _print_banner(banner, app)

    try:
        if args.provider == "google":
            from .providers.google import GoogleProvider

            provider = GoogleProvider()
        elif args.provider == "microsoft":
            from .providers.microsoft import MicrosoftProvider

            provider = MicrosoftProvider()
        else:
            provider = detect(args.url)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    config = _config(args)
    driver = None
    try:
        driver = _driver(config)

        if args.command == "inspect":
            driver.get(args.url)
            provider.ready(driver)
            title = provider.title(driver)
            questions = collect(driver, provider, config, args.seed)
            import json

            Path(args.out).write_text(
                json.dumps(
                    {"form_url": args.url, "form_title": title, "questions": [question.to_dict() for question in questions]},
                    indent=2,
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            if not args.quiet:
                width = max((len(question.type_label) for question in questions), default=12)
                print(f"  {len(questions)} questions · {title}")
                for question in questions:
                    flag = "!" if question.required else " "
                    print(f"  {flag} {question.qid}  {question.type_label:<{width}} {truncate(question.text, 60)}")
                print(f"\n  wrote {args.out}")
            return 0

        if args.command == "prepare":
            questions, book, title = prepare(
                driver, provider, args.url, config, args.out, args.prompts, args.seed
            )
            theory = sum(1 for question in questions if question.needs_theory)
            if not args.quiet:
                width = max((len(question.type_label) for question in questions), default=12)
                print(f"  {title}")
                prompts = f"{theory} written-answer prompt{'s' if theory != 1 else ''}"
                print(f"  {len(questions)} questions · {prompts}")
                for question in questions:
                    mark = "✎" if question.needs_theory else "·"
                    print(f"  {mark} {question.qid}  {question.type_label:<{width}} {truncate(question.text, 58)}")
                print(f"\n  answer file : {args.out}")
                if theory:
                    theory_path = str(Path(args.prompts).with_name("theory-answers.yaml"))
                    print(f"  prompt file : {args.prompts}")
                    print(f"  theory file : {theory_path}")
                    print("\n  Next: fill the blanks in the theory file, or replace it with the assistant reply,")
                    print(f"  then run: fill {args.url} -a {args.out} --theory {theory_path}")
                else:
                    print(f"\n  Next: fill {args.url} -a {args.out}")
            return 0

        # fill / run — one shot unless an answer file is supplied
        book = AnswerBook.from_file(args.answers) if args.answers and not args.random else None
        if args.theory:
            if book is None:
                book = AnswerBook()
            book.merge_theory(load_reply(args.theory))

        options = RunOptions(
            count=max(1, args.count),
            random=args.random,
            autofill=True,
            dry_run=args.dry_run,
            shots=args.shots,
            max_pages=args.max_pages,
            retries=max(0, args.retries),
            output_dir=args.out,
            quiet=args.quiet,
        )
        if not args.quiet:
            mode = "random" if options.random else ("answer file" if args.answers else "automatic")
            print(f"  {provider.name} · {options.count} run{'s' if options.count != 1 else ''} · {mode}")
            print()
        results = run_submissions(driver, provider, args.url, book, config, options)
        _summary(results, args.url, provider.name, args.out)
        return 0 if any(result.status == "submitted" for result in results) else 1

    except KeyboardInterrupt:
        print("\n  stopped", file=sys.stderr)
        return 130
    except Exception as exc:  # noqa: BLE001 - the CLI reports instead of tracebacking
        print(f"error: {exc}", file=sys.stderr)
        return 1
    finally:
        if driver is not None:
            try:
                driver.quit()
            except Exception:  # noqa: BLE001
                pass
