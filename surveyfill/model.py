from __future__ import annotations

from dataclasses import dataclass, field

from .util import norm, is_other

# Canonical question types used by every provider.
SHORT = "short"
PARAGRAPH = "paragraph"
RADIO = "radio"
CHECKBOX = "checkbox"
DROPDOWN = "dropdown"
SCALE = "scale"
RATING = "rating"
GRID_RADIO = "grid_radio"
GRID_CHECKBOX = "grid_checkbox"
DATE = "date"
TIME = "time"
FILE = "file"
RANKING = "ranking"
UNKNOWN = "unknown"

TEXT_TYPES = {SHORT, PARAGRAPH}
CHOICE_TYPES = {RADIO, CHECKBOX, DROPDOWN, SCALE, RATING}
GRID_TYPES = {GRID_RADIO, GRID_CHECKBOX}

LABELS = {
    SHORT: "short answer",
    PARAGRAPH: "paragraph",
    RADIO: "multiple choice",
    CHECKBOX: "checkboxes",
    DROPDOWN: "dropdown",
    SCALE: "linear scale",
    RATING: "rating",
    GRID_RADIO: "choice grid",
    GRID_CHECKBOX: "checkbox grid",
    DATE: "date",
    TIME: "time",
    FILE: "file upload",
    RANKING: "ranking",
    UNKNOWN: "unknown",
}

# Free-text fields that are personal data, not written answers.
IDENTITY_WORDS = (
    "name", "full name", "first name", "last name", "surname", "username",
    "email", "e-mail", "mail address", "phone", "mobile", "whatsapp",
    "age", "birth", "student id", "id number", "employee id", "national id",
    "address", "city", "country", "postal", "zip", "gender", "sex",
    "الاسم", "البريد", "الهاتف", "الجوال", "العمر", "العنوان", "المدينة",
)


@dataclass
class Option:
    label: str
    value: str = ""

    def to_dict(self) -> dict:
        data = {"label": self.label}
        if self.value and self.value != self.label:
            data["value"] = self.value
        return data


@dataclass
class Question:
    qid: str
    text: str
    qtype: str = UNKNOWN
    page: int = 1
    index: int = 0
    required: bool = False
    options: list[Option] = field(default_factory=list)
    rows: list[str] = field(default_factory=list)
    min: int | None = None
    max: int | None = None
    hint: str = ""
    needs_theory: bool = False

    @property
    def type_label(self) -> str:
        return LABELS.get(self.qtype, self.qtype)

    @property
    def is_text(self) -> bool:
        return self.qtype in TEXT_TYPES

    @property
    def is_choice(self) -> bool:
        return self.qtype in CHOICE_TYPES

    @property
    def is_grid(self) -> bool:
        return self.qtype in GRID_TYPES

    @property
    def has_other(self) -> bool:
        return any(is_other(option.label) for option in self.options)

    def option_labels(self) -> list[str]:
        return [option.label for option in self.options]

    def to_dict(self) -> dict:
        data = {
            "id": self.qid,
            "text": self.text,
            "type": self.qtype,
            "page": self.page,
            "required": self.required,
            "needs_theory": self.needs_theory,
        }
        if self.options:
            data["options"] = self.option_labels()
        if self.rows:
            data["rows"] = list(self.rows)
        if self.min is not None:
            data["min"] = self.min
        if self.max is not None:
            data["max"] = self.max
        if self.hint:
            data["hint"] = self.hint
        return data


def is_identity_question(text: str) -> bool:
    key = norm(text)
    return any(word in key for word in IDENTITY_WORDS)


def mark_theory(question: Question) -> Question:
    """Free-text answers that need a human (or an assistant) to write."""
    if question.qtype in TEXT_TYPES and not is_identity_question(question.text):
        question.needs_theory = True
    elif question.qtype in CHOICE_TYPES and question.has_other:
        question.needs_theory = True
    return question
