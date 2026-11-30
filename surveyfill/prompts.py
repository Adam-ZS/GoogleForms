from __future__ import annotations

import re

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

from . import model as m
from .util import clean

PROMPT_HEADER = """You are helping me complete a survey. Write natural, specific answers in the
same language as each question. Use first person, stay factual, and keep short
answers to 1-2 sentences and long answers to 80-150 words. Do not mention that
you are an assistant or that the text was generated.

Return YAML only, in exactly this shape (keep the same keys):

```yaml
q01: |
  answer text
q02: |
  answer text
```
"""


def theory_questions(questions: list[m.Question]) -> list[m.Question]:
    return [question for question in questions if question.needs_theory]


def build_prompt(form_title: str, questions: list[m.Question]) -> str:
    theory = theory_questions(questions)
    if not theory:
        return ""

    lines = [f"# Written answers — {clean(form_title) or 'form'}", ""]
    lines.append("Paste everything between the markers into your preferred assistant, then paste")
    lines.append("the YAML reply into `theory-answers.yaml` (or pass it with `--theory`).")
    lines.append("")
    lines.append("<!-- COPY FROM HERE -->")
    lines.append("")
    lines.append(PROMPT_HEADER.rstrip())
    lines.append("")
    lines.append("Questions:")
    lines.append("")
    for question in theory:
        label = question.text
        if question.hint:
            label += f" ({clean(question.hint)})"
        lines.append(f"- `{question.qid}` — {label}")
        if question.options:
            lines.append(f"  options: {', '.join(question.option_labels())}")
        if question.has_other:
            lines.append("  note: this question has an Other free-text option; write the custom answer you would type there.")
    lines.append("")
    lines.append("<!-- COPY TO HERE -->")
    lines.append("")
    lines.append("## Reply format")
    lines.append("")
    lines.append("```yaml")
    for question in theory:
        lines.append(f"{question.qid}: |")
        lines.append("  ")
    lines.append("```")
    lines.append("")
    return "\n".join(lines)


def write_prompt(path: str, form_title: str, questions: list[m.Question]) -> bool:
    text = build_prompt(form_title, questions)
    if not text:
        return False
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return True


def build_theory_template(form_title: str, questions: list[m.Question]) -> str:
    theory = theory_questions(questions)
    if not theory:
        return ""
    lines = [
        f"# Written answers — {clean(form_title) or 'form'}",
        "# Fill each blank, or replace the whole file with the assistant reply.",
        "",
    ]
    for question in theory:
        lines.append(f"{question.qid}: |")
        lines.append("  ")
        lines.append("")
    return "\n".join(lines)


def write_theory_template(path: str, form_title: str, questions: list[m.Question]) -> bool:
    text = build_theory_template(form_title, questions)
    if not text:
        return False
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return True


def _strip_fences(text: str) -> str:
    text = text.strip()
    match = re.search(r"```(?:ya?ml)?\s*(.*?)```", text, re.S | re.I)
    if match:
        return match.group(1).strip()
    return text


def parse_reply(text: str) -> dict:
    """Accept a YAML reply, a fenced YAML block, or simple `q01: answer` lines."""
    if yaml is None:
        raise RuntimeError("PyYAML is required to read theory answers")
    body = _strip_fences(text)
    try:
        data = yaml.safe_load(body)
        if isinstance(data, dict):
            if "questions" in data and isinstance(data["questions"], dict):
                return data["questions"]
            return data
    except yaml.YAMLError:
        pass

    # Fallback: "q01: text" or "q01 - text", one per line.
    result: dict[str, str] = {}
    for line in body.splitlines():
        match = re.match(r"^\s*[-*]?\s*(q\d{1,3})\s*[:\-–]\s*(.+)$", line, re.I)
        if match:
            result[match.group(1).lower()] = match.group(2).strip()
    return result


def load_reply(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as handle:
        return parse_reply(handle.read())
