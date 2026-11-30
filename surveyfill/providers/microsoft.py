from __future__ import annotations

from selenium.common.exceptions import StaleElementReferenceException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import Select

from .. import model as m
from ..util import clean, looks_numeric, norm, pause
from .base import Provider

REQUIRED_HINTS = ("required", "مطلوب", "obligatoire", "obligatorio", "erforderlich")
SUBMIT_WORDS = ("submit", "إرسال", "ارسال", "envoyer", "enviar", "senden", "提交", "送信", "제출", "indienen")
NEXT_WORDS = ("next", "التالي", "suivant", "siguiente", "weiter", "下一步", "次へ", "다음", "volgende")
CONFIRM_HINTS = (
    "your response was submitted",
    "your response has been submitted",
    "thanks for your response",
    "thank you for your response",
    "تم إرسال ردك",
    "شكراً",
    "شكرا",
)


class MicrosoftProvider(Provider):
    name = "microsoft"

    def matches(self, url: str) -> bool:
        return "forms.office.com" in url or "forms.microsoft.com" in url or "forms.cloud.microsoft" in url

    def _ready_probe(self, driver) -> bool:
        if self.submitted(driver):
            return True
        return any(self.visible(item) for item in driver.find_elements(By.CSS_SELECTOR, "div[data-automation-id='questionItem']"))

    # ---------- reading ----------

    def _items(self, driver) -> list:
        items = driver.find_elements(By.CSS_SELECTOR, "div[data-automation-id='questionItem']")
        if not items:
            items = driver.find_elements(By.CSS_SELECTOR, "div[data-automation-id='questionContainer']")
        return [item for item in items if self.visible(item)]

    def _title(self, item) -> str:
        for selector in (
            "[data-automation-id='questionTitle']",
            "[data-automation-id='questionTitleText']",
            "span[data-automation-id='questionTitle']",
            "div[role='heading']",
        ):
            try:
                for element in item.find_elements(By.CSS_SELECTOR, selector):
                    text = clean(element.text)
                    if text:
                        return text.split("\n")[0].strip()
            except (StaleElementReferenceException, WebDriverException):
                continue
        try:
            return clean(item.text).split("\n")[0].strip()
        except StaleElementReferenceException:
            return ""

    def _required(self, item, title: str) -> bool:
        if title.strip().endswith("*"):
            return True
        try:
            if item.find_elements(By.CSS_SELECTOR, "[data-automation-id='requiredStar'], [data-automation-id='required']"):
                return True
            for element in item.find_elements(By.CSS_SELECTOR, "[aria-label]"):
                if any(hint in norm(element.get_attribute("aria-label")) for hint in REQUIRED_HINTS):
                    return True
        except (StaleElementReferenceException, WebDriverException):
            pass
        return False

    def _options(self, driver, elements) -> list[m.Option]:
        out: list[m.Option] = []
        for element in elements:
            try:
                label = self.label_for(driver, element)
                if label:
                    out.append(m.Option(label=label, value=clean(element.get_attribute("value"))))
            except StaleElementReferenceException:
                continue
        return out

    def _dropdown_options(self, driver, item) -> list[m.Option]:
        native = item.find_elements(By.CSS_SELECTOR, "select")
        if native:
            try:
                return [m.Option(label=clean(option.text), value=clean(option.get_attribute("value")))
                        for option in Select(native[0]).options
                        if clean(option.text) and clean(option.get_attribute("value"))]
            except WebDriverException:
                return []
        trigger = None
        for selector in ("button[aria-haspopup='listbox']", "div[role='combobox']", "[data-automation-id='dropdown']"):
            found = item.find_elements(By.CSS_SELECTOR, selector)
            if found:
                trigger = found[0]
                break
        if trigger is None:
            return []
        if not self.js_click(driver, trigger):
            return []
        pause(0.3)
        options = []
        for element in driver.find_elements(By.CSS_SELECTOR, "div[role='option'], [role='option']"):
            if not self.visible(element):
                continue
            label = clean(element.text)
            if label:
                options.append(m.Option(label=label))
        try:
            trigger.send_keys(Keys.ESCAPE)
        except WebDriverException:
            pass
        return options

    def _grid(self, item):
        rows = [row for row in item.find_elements(By.CSS_SELECTOR, "table tr") if self.visible(row)]
        if len(rows) < 2:
            return [], []
        headers = [clean(cell.text) for cell in item.find_elements(By.CSS_SELECTOR, "thead th")]
        if not headers:
            first = item.find_elements(By.CSS_SELECTOR, "table tr")
            if first:
                headers = [clean(cell.text) for cell in first[0].find_elements(By.CSS_SELECTOR, "th, td")]
        headers = [header for header in headers if header]
        labels: list[str] = []
        for row in rows:
            cells = row.find_elements(By.CSS_SELECTOR, "th, td")
            if not cells:
                continue
            label = clean(cells[0].text)
            if label and len(row.find_elements(By.CSS_SELECTOR, "input[type='radio'], input[type='checkbox']")):
                labels.append(label)
        return labels, headers

    def extract(self, driver) -> list[m.Question]:
        questions: list[m.Question] = []
        for index, item in enumerate(self._items(driver)):
            title = self._title(item)
            if not title:
                continue
            question = m.Question(
                qid=f"q{self.qbase + len(questions) + 1:02d}",
                text=title.rstrip("*").strip(),
                page=self.page,
                index=index,
                required=self._required(item, title),
            )
            self._detect(driver, item, question)
            questions.append(m.mark_theory(question))
        return questions

    def _detect(self, driver, item, question: m.Question) -> None:
        try:
            if item.find_elements(By.CSS_SELECTOR, "input[type='file']"):
                question.qtype = m.FILE
                return

            if item.find_elements(By.CSS_SELECTOR, "textarea"):
                question.qtype = m.PARAGRAPH
                return

            if item.find_elements(By.CSS_SELECTOR, "input[type='date']"):
                question.qtype = m.DATE
                return

            if item.find_elements(By.CSS_SELECTOR, "input[type='time']"):
                question.qtype = m.TIME
                return

            if item.find_elements(By.CSS_SELECTOR, "[data-automation-id='ranking'], [data-automation-id='rankingItem']"):
                question.qtype = m.RANKING
                return

            if item.find_elements(By.CSS_SELECTOR, "select"):
                question.qtype = m.DROPDOWN
                question.options = self._dropdown_options(driver, item)
                return

            dropdown_trigger = item.find_elements(
                By.CSS_SELECTOR,
                "button[aria-haspopup='listbox'], div[role='combobox'], [data-automation-id='dropdown']",
            )
            if dropdown_trigger:
                question.qtype = m.DROPDOWN
                question.options = self._dropdown_options(driver, item)
                return

            radios = [element for element in item.find_elements(By.CSS_SELECTOR, "input[type='radio']") if self.visible(element)]
            checkboxes = [element for element in item.find_elements(By.CSS_SELECTOR, "input[type='checkbox']") if self.visible(element)]

            if radios:
                rows, headers = self._grid(item)
                if len(rows) > 1:
                    question.qtype = m.GRID_RADIO
                    question.rows = rows
                    question.options = [m.Option(label=header) for header in headers]
                    return
                question.options = self._options(driver, radios)
                if len(question.options) >= 2 and all(looks_numeric(option.label) for option in question.options):
                    question.qtype = m.RATING
                else:
                    question.qtype = m.RADIO
                return

            if checkboxes:
                rows, headers = self._grid(item)
                if len(rows) > 1:
                    question.qtype = m.GRID_CHECKBOX
                    question.rows = rows
                    question.options = [m.Option(label=header) for header in headers]
                    return
                question.qtype = m.CHECKBOX
                question.options = self._options(driver, checkboxes)
                return

            text_inputs = [
                element for element in item.find_elements(By.CSS_SELECTOR, "input[type='text'], input:not([type])")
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

    def _item_for(self, driver, question: m.Question):
        items = self._items(driver)
        for item in items:
            if norm(self._title(item)) == norm(question.text):
                return item
        if 0 <= question.index < len(items):
            return items[question.index]
        return None

    def _click_option(self, driver, elements, wanted: str) -> bool:
        for element in elements:
            label = self.label_for(driver, element)
            if self.match_label(label, wanted):
                if self.js_click(driver, element):
                    return True
                try:
                    element.click()
                    return True
                except WebDriverException:
                    continue
        return False

    def answer(self, driver, question: m.Question, value) -> bool:
        item = self._item_for(driver, question)
        if item is None:
            return False
        qtype = question.qtype

        try:
            if qtype in (m.SHORT, m.PARAGRAPH):
                selector = "textarea" if qtype == m.PARAGRAPH else "input[type='text'], input:not([type])"
                inputs = [element for element in item.find_elements(By.CSS_SELECTOR, selector) if self.visible(element)]
                if not inputs:
                    return False
                return self.set_text(driver, inputs[0], str(value))

            if qtype in (m.DATE, m.TIME):
                selector = "input[type='date']" if qtype == m.DATE else "input[type='time']"
                inputs = item.find_elements(By.CSS_SELECTOR, selector)
                if not inputs:
                    inputs = item.find_elements(By.CSS_SELECTOR, "input[type='text']")
                if not inputs:
                    return False
                return self.set_value(driver, inputs[0], str(value))

            if qtype == m.DROPDOWN:
                native = item.find_elements(By.CSS_SELECTOR, "select")
                if native:
                    try:
                        select = Select(native[0])
                        for option in select.options:
                            if self.match_label(clean(option.text), str(value)):
                                select.select_by_visible_text(option.text)
                                return True
                    except WebDriverException:
                        return False
                    return False
                trigger = item.find_element(
                    By.CSS_SELECTOR,
                    "button[aria-haspopup='listbox'], div[role='combobox'], [data-automation-id='dropdown']",
                )
                if not self.js_click(driver, trigger):
                    return False
                pause(0.35)
                for option in driver.find_elements(By.CSS_SELECTOR, "div[role='option'], [role='option']"):
                    if self.visible(option) and self.match_label(clean(option.text), str(value)):
                        return self.js_click(driver, option)
                return False

            if qtype in (m.RADIO, m.RATING):
                radios = [element for element in item.find_elements(By.CSS_SELECTOR, "input[type='radio']") if self.visible(element)]
                if self._click_option(driver, radios, str(value)):
                    return True
                other = self.other_option(driver, radios)
                if other is not None and self.js_click(driver, other):
                    pause(0.25)
                    return self.fill_other(driver, item, str(value))
                return False

            if qtype == m.CHECKBOX:
                values = value if isinstance(value, (list, tuple)) else [value]
                boxes = [element for element in item.find_elements(By.CSS_SELECTOR, "input[type='checkbox']") if self.visible(element)]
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
                        clicked = self.fill_other(driver, item, ", ".join(unmatched)) or clicked
                return clicked

            if qtype in (m.GRID_RADIO, m.GRID_CHECKBOX):
                selector = "input[type='radio']" if qtype == m.GRID_RADIO else "input[type='checkbox']"
                answers = value if isinstance(value, dict) else {}
                clicked = False
                for row in item.find_elements(By.CSS_SELECTOR, "table tr"):
                    if not self.visible(row):
                        continue
                    cells = row.find_elements(By.CSS_SELECTOR, "th, td")
                    if not cells:
                        continue
                    row_label = clean(cells[0].text)
                    wanted = answers.get(row_label)
                    if not wanted:
                        continue
                    inputs = [element for element in row.find_elements(By.CSS_SELECTOR, selector) if self.visible(element)]
                    if isinstance(wanted, (list, tuple)):
                        for choice in wanted:
                            clicked = self._click_option(driver, inputs, str(choice)) or clicked
                    else:
                        clicked = self._click_option(driver, inputs, str(wanted)) or clicked
                return clicked
        except (StaleElementReferenceException, WebDriverException):
            return False
        return False

    # ---------- navigation ----------

    def _button(self, driver, automation_id: str, words: tuple[str, ...]):
        for selector in (f"button[data-automation-id='{automation_id}']", f"[data-automation-id='{automation_id}']"):
            for element in driver.find_elements(By.CSS_SELECTOR, selector):
                if self.visible(element):
                    return element
        for element in driver.find_elements(By.CSS_SELECTOR, "button, div[role='button']"):
            if not self.visible(element):
                continue
            text = norm(element.text or element.get_attribute("aria-label"))
            if any(word in text for word in words):
                return element
        return None

    def advance(self, driver, submit: bool = True) -> str:
        submit_button = self._button(driver, "submitButton", SUBMIT_WORDS)
        if submit_button is not None:
            if not submit:
                return "ready_to_submit"
            if not self.js_click(driver, submit_button):
                return "blocked"
            pause(1.2)
            return "submitted" if self.submitted(driver) else "blocked"

        next_button = self._button(driver, "nextButton", NEXT_WORDS)
        if next_button is not None:
            if not self.js_click(driver, next_button):
                return "blocked"
            pause(0.9)
            self.page += 1
            return "next"

        return "end"

    def submitted(self, driver) -> bool:
        try:
            if "ResponsePage" in driver.current_url or "responsepage" in driver.current_url.lower():
                return True
            body = norm(driver.find_element(By.TAG_NAME, "body").text)
            return any(hint in body for hint in CONFIRM_HINTS)
        except WebDriverException:
            return False

    def errors(self, driver) -> list[str]:
        out = super().errors(driver)
        try:
            for element in driver.find_elements(By.CSS_SELECTOR, "[data-automation-id='validationError']"):
                if self.visible(element):
                    text = clean(element.text)
                    if text:
                        out.append(text)
            body = driver.find_element(By.TAG_NAME, "body").text
            for line in body.splitlines():
                key = norm(line)
                if "required" in key and len(key) < 120:
                    out.append(clean(line))
        except WebDriverException:
            pass
        return list(dict.fromkeys(out))
