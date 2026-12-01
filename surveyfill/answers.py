from __future__ import annotations

import datetime as _dt
import random
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

from . import model as m
from .util import as_list, as_map, is_other, norm

THEORY_KEYS = ("theory", "chatgpt", "assistant", "draft")


class AnswerBook:
    """Answers keyed by stable id, with a text fallback when ids shift."""

    def __init__(self, data: dict | None = None):
        self.meta: dict = {}
        self.entries: list[dict] = []
        self.by_id: dict[str, dict] = {}
        self.by_text: dict[str, dict] = {}
        if data:
            self.load(data)

    # ---------- loading ----------

    def load(self, data: dict) -> "AnswerBook":
        if not isinstance(data, dict):
            raise ValueError("answer file must contain a mapping")
        self.meta = {k: v for k, v in data.items() if k != "questions"}
        questions = data.get("questions") or []
        if isinstance(questions, dict):
            questions = [{"id": k, "answer": v} for k, v in questions.items()]
        for entry in questions:
            if not isinstance(entry, dict):
                continue
            entry = dict(entry)
            entry.setdefault("source", "answers")
            self.entries.append(entry)
            qid = str(entry.get("id") or "").strip()
            text = entry.get("text") or entry.get("question") or ""
            if qid:
                self.by_id[qid] = entry
            if text:
                self.by_text[norm(text)] = entry
        return self

    @classmethod
    def from_file(cls, path: str | Path) -> "AnswerBook":
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"answer file not found: {path}")
        raw = path.read_text(encoding="utf-8")
        if yaml is None:
            raise RuntimeError("PyYAML is required to read an answer file")
        data = yaml.safe_load(raw) or {}
        return cls(data)

    def merge_theory(self, data: dict) -> "AnswerBook":
        """Theory replies may be keyed by id or by the question text."""
        if not isinstance(data, dict):
            return self
        for key, value in data.items():
            if key in ("form", "form_url", "form_title", "questions"):
                continue
            if isinstance(value, dict):
                value = value.get("answer", "")
            if isinstance(value, list):
                value = "\n".join(str(item) for item in value)
            value = str(value).strip()
            if not value:
                continue
            entry = self.by_id.get(str(key)) or self.by_text.get(norm(str(key)))
            if entry is None:
                entry = {"id": str(key), "source": "theory"}
                self.entries.append(entry)
                self.by_id[str(key)] = entry
            entry["answer"] = value
            entry["source"] = "theory"
        return self

    # ---------- lookup ----------

    def resolve(self, question: m.Question) -> tuple[object | None, str | None]:
        entry = self.by_id.get(question.qid) or self.by_text.get(norm(question.text))
        if entry is None:
            return None, None
        answer = entry.get("answer")
        if _empty(answer):
            return None, entry.get("source") or "blank"
        return answer, entry.get("source") or "answers"

    def missing(self, questions: list[m.Question]) -> list[m.Question]:
        out = []
        for question in questions:
            value, _ = self.resolve(question)
            if value is None and question.required:
                out.append(question)
        return out

    # ---------- writing ----------

    def to_dict(self, form_url: str = "", form_title: str = "", seed: int | None = None) -> dict:
        data = {
            "form_url": form_url,
            "form_title": form_title,
            "generated": _dt.datetime.now().replace(microsecond=0).isoformat(),
            "questions": self.entries,
        }
        if seed is not None:
            data["seed"] = seed
        return data

    def save(self, path: str | Path, form_url: str = "", form_title: str = "", seed: int | None = None) -> None:
        if yaml is None:
            raise RuntimeError("PyYAML is required to write an answer file")
        Path(path).write_text(
            yaml.safe_dump(self.to_dict(form_url, form_title, seed), sort_keys=False, allow_unicode=True, width=100),
            encoding="utf-8",
        )


def _empty(value) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, (list, tuple, set, dict)):
        return len(value) == 0
    return False


def _pick(options: list[m.Option], config: dict, rng: random.Random) -> m.Option | None:
    if not options:
        return None
    avoid = [norm(item) for item in config.get("avoid", [])]
    allowed = [
        option
        for option in options
        if not any(word and word in norm(option.label) for word in avoid) and not is_other(option.label)
    ]
    if not allowed:
        allowed = [option for option in options if not is_other(option.label)]
    pool = allowed or options
    return rng.choice(pool)


def identity_answer(text: str) -> str | None:
    """A harmless placeholder for name/email/phone style questions."""
    key = norm(text)
    if "mail" in key:
        return "alex.morgan@example.com"
    if any(word in key for word in ("phone", "mobile", "whatsapp", "هاتف", "جوال")):
        return "+1 555 0134"
    if any(word in key for word in ("age", "birth", "عمر")):
        return "24"
    if any(word in key for word in ("address", "street", "عنوان")):
        return "12 Elm Street"
    if "city" in key or "town" in key or "مدينة" in key:
        return "Springfield"
    if "country" in key:
        return "United States"
    if any(word in key for word in ("postal", "zip")):
        return "12345"
    if any(word in key for word in ("name", "surname", "اسم")):
        return "Alex Morgan"
    return None


def _scale_choices(question: m.Question) -> list[m.Option]:
    return list(question.options)


def random_answer(question: m.Question, config: dict, rng: random.Random | None = None):
    """A sensible random answer for one question, or None if unsupported."""
    rng = rng or random.Random()
    qtype = question.qtype

    if qtype in (m.RADIO, m.DROPDOWN, m.SCALE, m.RATING):
        choices = _scale_choices(question) if qtype == m.SCALE else list(question.options)
        if qtype == m.SCALE and config.get("scale_avoid_endpoints") and len(choices) > 2:
            choices = choices[1:-1]
        picked = _pick(choices, config, rng)
        return picked.label if picked else None

    if qtype == m.CHECKBOX:
        options = list(question.options)
        if not options:
            return None
        avoid = [norm(item) for item in config.get("avoid", [])]
        allowed = [
            option
            for option in options
            if not any(word and word in norm(option.label) for word in avoid) and not is_other(option.label)
        ]
        if not allowed:
            allowed = [option for option in options if not is_other(option.label)]
        pool = allowed or options
        count = rng.randint(1, min(3, len(pool)))
        return [option.label for option in rng.sample(pool, count)]

    if qtype == m.GRID_RADIO:
        result = {}
        for row in question.rows:
            picked = _pick(question.options, config, rng)
            if picked:
                result[row] = picked.label
        return result or None

    if qtype == m.GRID_CHECKBOX:
        result = {}
        for row in question.rows:
            picked = _pick(question.options, config, rng)
            if picked:
                result[row] = [picked.label]
        return result or None

    if qtype in (m.SHORT, m.PARAGRAPH):
        ident = identity_answer(question.text)
        if ident:
            return ident
        if qtype == m.PARAGRAPH:
            return rng.choice(config.get("paragraph_pool") or ["No additional comments."])
        return rng.choice(config.get("text_pool") or ["Yes"])

    if qtype == m.DATE:
        days = rng.randint(0, 30)
        return (_dt.date.today() - _dt.timedelta(days=days)).isoformat()

    if qtype == m.TIME:
        return f"{rng.randint(9, 17):02d}:{rng.choice(['00', '15', '30', '45'])}"

    return None


def build_book(questions: list[m.Question], config: dict, seed: int | None = None) -> AnswerBook:
    """Prepare an editable answer file: closed questions pre-filled, writing blank."""
    rng = random.Random(seed)
    book = AnswerBook()
    for question in questions:
        entry = question.to_dict()
        if question.needs_theory:
            entry["answer"] = ""
            entry["source"] = "theory"
        elif question.qtype in (m.FILE, m.RANKING, m.UNKNOWN) or m.is_identity_question(question.text):
            entry["answer"] = ""
            entry["source"] = "manual"
        else:
            entry["answer"] = random_answer(question, config, rng)
            entry["source"] = "suggested"
        book.entries.append(entry)
        book.by_id[question.qid] = entry
        book.by_text[norm(question.text)] = entry
    return book


def normalise_answer(question: m.Question, value):
    """Coerce YAML values into the shape the provider expects."""
    if value is None:
        return None
    if question.qtype == m.CHECKBOX:
        return as_list(value)
    if question.qtype in (m.GRID_RADIO, m.GRID_CHECKBOX):
        data = as_map(value)
        if question.qtype == m.GRID_CHECKBOX:
            return {row: as_list(pick) for row, pick in data.items()}
        return data
    if isinstance(value, (list, tuple)):
        return ", ".join(str(item) for item in value)
    if isinstance(value, dict):
        return value
    return str(value)
