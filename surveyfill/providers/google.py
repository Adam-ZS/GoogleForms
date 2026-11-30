from __future__ import annotations

import re

from selenium.common.exceptions import StaleElementReferenceException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait

from .. import model as m
from ..util import clean, looks_numeric, norm, pause
from .base import Provider

REQUIRED_HINTS = ("required", "مطلوب", "obligatoire", "obligatorio", "erforderlich")
CONFIRM_HINTS = (
    "your response has been recorded",
    "your response was recorded",
    "تم تسجيل ردك",
    "تم استلام ردك",
    "تم إرسال ردك",
)


class GoogleProvider(Provider):
    name = "google"

    def matches(self, url: str) -> bool:
        return "docs.google.com/forms" in url or "forms.gle" in url

    def _ready_probe(self, driver) -> bool:
        if self.submitted(driver):
            return True
        return any(self.visible(block) for block in driver.find_elements(By.CSS_SELECTOR, "div[role='listitem']"))

    # ---------- reading ----------

    def _blocks(self, driver) -> list:
        blocks = driver.find_elements(By.CSS_SELECTOR, "div[role='listitem']")
        return [block for block in blocks if self.visible(block)]

    def _title(self, block) -> str:
        try:
            headings = block.find_elements(By.CSS_SELECTOR, "div[role='heading']")
            for heading in headings:
                text = clean(heading.text)
                if text:
                    return text.split("\n")[0].strip()
        except (StaleElementReferenceException, WebDriverException):
            pass
        try:
            return clean(block.text).split("\n")[0].strip()
        except StaleElementReferenceException:
            return ""

    def _required(self, block, title: str) -> bool:
        if title.strip().endswith("*"):
            return True
        try:
            for element in block.find_elements(By.CSS_SELECTOR, "[aria-label]"):
                label = norm(element.get_attribute("aria-label"))
                if any(hint in label for hint in REQUIRED_HINTS):
                    return True
        except (StaleElementReferenceException, WebDriverException):
            pass
        return False

    def _options(self, elements) -> list[m.Option]:
        out: list[m.Option] = []
        for element in elements:
            try:
                label = clean(element.get_attribute("data-value")) or clean(element.get_attribute("aria-label")) or clean(element.text)
                if label:
                    out.append(m.Option(label=label, value=clean(element.get_attribute("data-value"))))
            except StaleElementReferenceException:
                continue
        return out

    def _dropdown_options(self, driver, block) -> list[m.Option]:
        try:
            trigger = block.find_element(By.CSS_SELECTOR, "div[role='listbox'], div[role='combobox']")
        except WebDriverException:
            return []
        if not self.js_click(driver, trigger):
            return []
        pause(0.3)
        options = []
        for element in driver.find_elements(By.CSS_SELECTOR, "div[role='option']"):
            if not self.visible(element):
                continue
            label = clean(element.get_attribute("data-value")) or clean(element.text)
            if label:
                options.append(m.Option(label=label, value=clean(element.get_attribute("data-value"))))
        try:
            trigger.send_keys(Keys.ESCAPE)
        except WebDriverException:
            pass
        return options

    def _grid(self, block, selector: str):
        rows = [row for row in block.find_elements(By.CSS_SELECTOR, "div[role='row']") if self.visible(row)]
        if len(rows) < 2:
            return [], []
        headers = [clean(cell.text) for cell in block.find_elements(By.CSS_SELECTOR, "div[role='columnheader']")]
        headers = [header for header in headers if header]
        labels: list[str] = []
        for row in rows:
            try:
                header = row.find_element(By.CSS_SELECTOR, "div[role='rowheader']")
                label = clean(header.text)
            except WebDriverException:
                label = clean(row.text).split("\n")[0].strip()
            if label and not row.find_elements(By.CSS_SELECTOR, selector):
                continue
            if label:
                labels.append(label)
        if not labels:
            return [], []
        return labels, headers

    def extract(self, driver) -> list[m.Question]:
        questions: list[m.Question] = []
        for index, block in enumerate(self._blocks(driver)):
            title = self._title(block)
            if not title:
                continue
            question = m.Question(
                qid=f"q{self.qbase + len(questions) + 1:02d}",
                text=title.rstrip("*").strip(),
                page=self.page,
                index=index,
                required=self._required(block, title),
            )
            self._detect(driver, block, question)
            questions.append(m.mark_theory(question))
        return questions

    def _detect(self, driver, block, question: m.Question) -> None:
        try:
            if block.find_elements(By.CSS_SELECTOR, "input[type='file']"):
                question.qtype = m.FILE
                return

            if block.find_elements(By.CSS_SELECTOR, "textarea"):
                question.qtype = m.PARAGRAPH
                return

            date_inputs = block.find_elements(By.CSS_SELECTOR, "input[type='date']")
            if date_inputs:
                question.qtype = m.DATE
                return

            time_inputs = block.find_elements(By.CSS_SELECTOR, "input[type='time']")
            if time_inputs:
                question.qtype = m.TIME
                return

            listboxes = block.find_elements(By.CSS_SELECTOR, "div[role='listbox'], div[role='combobox']")
            if listboxes:
                question.qtype = m.DROPDOWN
                question.options = self._dropdown_options(driver, block)
                return

            radiogroups = [group for group in block.find_elements(By.CSS_SELECTOR, "div[role='radiogroup']") if self.visible(group)]
            radios = [radio for radio in block.find_elements(By.CSS_SELECTOR, "div[role='radio']") if self.visible(radio)]

            if len(radiogroups) > 1:
                rows, headers = self._grid(block, "div[role='radio']")
                if rows:
                    question.qtype = m.GRID_RADIO
                    question.rows = rows
                    question.options = [m.Option(label=header) for header in headers]
                    return

            if radios:
                options = self._options(radios)
                question.options = options
                if len(options) >= 2 and all(looks_numeric(option.label) for option in options):
                    question.qtype = m.SCALE
                    numbers = [int(float(option.label.replace(",", "."))) for option in options]
                    question.min = min(numbers)
                    question.max = max(numbers)
                else:
                    question.qtype = m.RADIO
                return

            checkboxes = [box for box in block.find_elements(By.CSS_SELECTOR, "div[role='checkbox']") if self.visible(box)]
            if checkboxes:
                rows, headers = self._grid(block, "div[role='checkbox']")
                if rows:
                    question.qtype = m.GRID_CHECKBOX
                    question.rows = rows
                    question.options = [m.Option(label=header) for header in headers]
                    return
                question.qtype = m.CHECKBOX
                question.options = self._options(checkboxes)
                return

            text_inputs = [
                element for element in block.find_elements(By.CSS_SELECTOR, "input[type='text'], input:not([type])")
                if self.visible(element)
            ]
            if text_inputs:
                aria = norm(text_inputs[0].get_attribute("aria-label"))
                if "date" in aria or "تاريخ" in aria:
                    question.qtype = m.DATE
                elif "time" in aria or "وقت" in aria:
                    question.qtype = m.TIME
                else:
                    question.qtype = m.SHORT
                return

            question.qtype = m.UNKNOWN
        except (StaleElementReferenceException, WebDriverException):
            question.qtype = m.UNKNOWN

    # ---------- acting ----------

    def _block_for(self, driver, question: m.Question):
        blocks = self._blocks(driver)
        for block in blocks:
            if norm(self._title(block)) == norm(question.text):
                return block
        if 0 <= question.index < len(blocks):
            return blocks[question.index]
        return None

    def _click_option(self, driver, elements, wanted: str) -> bool:
        for element in elements:
            label = clean(element.get_attribute("data-value")) or clean(element.get_attribute("aria-label")) or clean(element.text)
            if self.match_label(label, wanted):
                return self.js_click(driver, element)
        return False

    def answer(self, driver, question: m.Question, value) -> bool:
        block = self._block_for(driver, question)
        if block is None:
            return False
        qtype = question.qtype

        try:
            if qtype == m.SHORT or qtype == m.PARAGRAPH:
                selector = "textarea" if qtype == m.PARAGRAPH else "input[type='text'], input:not([type])"
                inputs = [element for element in block.find_elements(By.CSS_SELECTOR, selector) if self.visible(element)]
                if not inputs:
                    return False
                return self.set_text(driver, inputs[0], str(value))

            if qtype == m.DATE or qtype == m.TIME:
                selector = "input[type='date']" if qtype == m.DATE else "input[type='time']"
                inputs = block.find_elements(By.CSS_SELECTOR, selector)
                if not inputs:
                    inputs = block.find_elements(By.CSS_SELECTOR, "input[type='text']")
                if not inputs:
                    return False
                return self.set_value(driver, inputs[0], str(value))

            if qtype == m.DROPDOWN:
                trigger = block.find_element(By.CSS_SELECTOR, "div[role='listbox'], div[role='combobox']")
                if not self.js_click(driver, trigger):
                    return False
                pause(0.35)
                options = [element for element in driver.find_elements(By.CSS_SELECTOR, "div[role='option']") if self.visible(element)]
                for option in options:
                    label = clean(option.get_attribute("data-value")) or clean(option.text)
                    if self.match_label(label, str(value)):
                        return self.js_click(driver, option)
                try:
                    trigger.send_keys(Keys.ESCAPE)
                except WebDriverException:
                    pass
                return False

            if qtype in (m.RADIO, m.SCALE, m.RATING):
                radios = [element for element in block.find_elements(By.CSS_SELECTOR, "div[role='radio']") if self.visible(element)]
                if self._click_option(driver, radios, str(value)):
                    return True
                other = self.other_option(driver, radios)
                if other is not None and self.js_click(driver, other):
                    pause(0.25)
                    return self.fill_other(driver, block, str(value))
                return False

            if qtype == m.CHECKBOX:
                values = value if isinstance(value, (list, tuple)) else [value]
                boxes = [element for element in block.find_elements(By.CSS_SELECTOR, "div[role='checkbox']") if self.visible(element)]
                clicked = False
                unmatched = []
                for wanted in values:
                    if self._click_option(driver, boxes, str(wanted)):
                        clicked = True
                    else:
                        unmatched.append(str(wanted))
                if unmatched:
                    other = self.other_option(driver, boxes)
                    if other is not None and self.js_click(driver, other):
                        pause(0.25)
                        clicked = self.fill_other(driver, block, ", ".join(unmatched)) or clicked
                return clicked

            if qtype in (m.GRID_RADIO, m.GRID_CHECKBOX):
                selector = "div[role='radio']" if qtype == m.GRID_RADIO else "div[role='checkbox']"
                answers = value if isinstance(value, dict) else {}
                clicked = False
                for row in block.find_elements(By.CSS_SELECTOR, "div[role='row']"):
                    if not self.visible(row):
                        continue
                    try:
                        header = row.find_element(By.CSS_SELECTOR, "div[role='rowheader']")
                        row_label = clean(header.text)
                    except WebDriverException:
                        row_label = clean(row.text).split("\n")[0].strip()
                    wanted = answers.get(row_label)
                    if not wanted:
                        continue
                    cells = [element for element in row.find_elements(By.CSS_SELECTOR, selector) if self.visible(element)]
                    for cell in cells:
                        label = clean(cell.get_attribute("aria-label")) or clean(cell.get_attribute("data-value"))
                        if self.match_label(label, str(wanted)):
                            clicked = self.js_click(driver, cell) or clicked
                            break
                return clicked
        except (StaleElementReferenceException, WebDriverException):
            return False
        return False

    # ---------- navigation ----------

    def _find_button(self, driver, names: list[str], text_words: list[str]):
        for name in names:
            for element in driver.find_elements(By.CSS_SELECTOR, f"div[jsname='{name}'], button[jsname='{name}']"):
                if self.visible(element):
                    return element
        for element in driver.find_elements(By.CSS_SELECTOR, "div[role='button'], button"):
            if not self.visible(element):
                continue
            text = norm(element.text or element.get_attribute("aria-label"))
            if any(word in text for word in text_words):
                return element
        return None

    def advance(self, driver, submit: bool = True) -> str:
        submit_button = self._find_button(driver, ["M2UYVd"], ["submit", "إرسال", "ارسال", "envoyer", "enviar"])
        if submit_button is not None:
            if not submit:
                return "ready_to_submit"
            if not self.js_click(driver, submit_button):
                return "blocked"
            pause(1.0)
            return "submitted" if self.submitted(driver) else "blocked"

        next_button = self._find_button(driver, ["OCpkoe"], ["next", "التالي", "suivant", "siguiente", "weiter"])
        if next_button is not None:
            if not self.js_click(driver, next_button):
                return "blocked"
            pause(0.8)
            self.page += 1
            return "next"

        return "end"

    def submitted(self, driver) -> bool:
        try:
            if "formResponse" in driver.current_url:
                return True
            body = norm(driver.find_element(By.TAG_NAME, "body").text)
            return any(hint in body for hint in CONFIRM_HINTS)
        except WebDriverException:
            return False

    def errors(self, driver) -> list[str]:
        out = super().errors(driver)
        try:
            body = driver.find_element(By.TAG_NAME, "body").text
            for line in body.splitlines():
                key = norm(line)
                if "required question" in key or "هذا السؤال مطلوب" in key or "هذا الحقل مطلوب" in key:
                    out.append(clean(line))
        except WebDriverException:
            pass
        return list(dict.fromkeys(out))
