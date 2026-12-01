from __future__ import annotations

import time

from selenium.common.exceptions import StaleElementReferenceException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

from .. import model as m
from ..util import clean, is_other, norm, pause


class Provider:
    """Common behaviour shared by the Google and Microsoft readers."""

    name = "base"
    page = 1
    qbase = 0

    # ---------- discovery ----------

    def matches(self, url: str) -> bool:  # pragma: no cover - overridden
        return False

    def ready(self, driver) -> None:
        WebDriverWait(driver, 20).until(lambda d: self._ready_probe(d))

    def _ready_probe(self, driver) -> bool:  # pragma: no cover - overridden
        return True

    def title(self, driver) -> str:
        try:
            heading = driver.find_element(By.CSS_SELECTOR, "div[role='heading'], h1")
            text = clean(heading.text)
            if text:
                return text
        except WebDriverException:
            pass
        return clean(driver.title) or "Form"

    # ---------- reading ----------

    def extract(self, driver) -> list[m.Question]:  # pragma: no cover - overridden
        raise NotImplementedError

    # ---------- acting ----------

    def answer(self, driver, question: m.Question, value) -> bool:  # pragma: no cover
        raise NotImplementedError

    def advance(self, driver, submit: bool = True) -> str:  # pragma: no cover
        raise NotImplementedError

    def submitted(self, driver) -> bool:  # pragma: no cover
        return False

    def wait_submitted(self, driver, timeout: float = 8.0) -> bool:
        """Poll for the confirmation page instead of sleeping a fixed second."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.submitted(driver):
                return True
            time.sleep(0.12)
        return False

    def errors(self, driver) -> list[str]:
        out: list[str] = []
        for element in driver.find_elements(By.CSS_SELECTOR, "[aria-invalid='true'], [role='alert']"):
            try:
                if element.is_displayed():
                    text = clean(element.text or element.get_attribute("aria-label"))
                    if text:
                        out.append(text)
            except StaleElementReferenceException:
                continue
        return out

    # ---------- helpers ----------

    @staticmethod
    def visible(element) -> bool:
        try:
            return element.is_displayed()
        except (StaleElementReferenceException, WebDriverException):
            return False

    @staticmethod
    def js_click(driver, element) -> bool:
        try:
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", element)
            pause(0.03, 0.02)
            driver.execute_script("arguments[0].click();", element)
            return True
        except (StaleElementReferenceException, WebDriverException):
            return False

    @staticmethod
    def set_text(driver, element, value: str) -> bool:
        try:
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", element)
            element.click()
            element.clear()
            if value:
                element.send_keys(str(value))
            return True
        except (StaleElementReferenceException, WebDriverException):
            return False

    @staticmethod
    def set_value(driver, element, value: str) -> bool:
        try:
            driver.execute_script(
                "const el=arguments[0], v=arguments[1];"
                "el.value=v;"
                "el.dispatchEvent(new Event('input',{bubbles:true}));"
                "el.dispatchEvent(new Event('change',{bubbles:true}));"
                "el.blur();",
                element,
                str(value),
            )
            return True
        except (StaleElementReferenceException, WebDriverException):
            return False

    @staticmethod
    def label_for(driver, element) -> str:
        """Best-effort visible label for a checkbox/radio input."""
        try:
            aria = clean(element.get_attribute("aria-label"))
            if aria:
                return aria
            element_id = element.get_attribute("id")
            if element_id:
                try:
                    label = driver.find_element(By.CSS_SELECTOR, f"label[for='{element_id}']")
                    text = clean(label.text)
                    if text:
                        return text
                except WebDriverException:
                    pass
            try:
                parent = element.find_element(By.XPATH, "./ancestor::label[1]")
                text = clean(parent.text)
                if text:
                    return text
            except WebDriverException:
                pass
            value = clean(element.get_attribute("value"))
            return value
        except StaleElementReferenceException:
            return ""

    def other_option(self, driver, elements):
        """Find the free-text escape option in a choice group, if present."""
        for element in elements:
            label = (
                clean(element.get_attribute("aria-label"))
                or clean(element.get_attribute("data-value"))
                or self.label_for(driver, element)
                or clean(element.text)
            )
            if is_other(label):
                return element
        return None

    def fill_other(self, driver, container, text: str) -> bool:
        """Type into the field a provider reveals after Other is selected."""
        inputs = [
            element
            for element in container.find_elements(By.CSS_SELECTOR, "input[type='text'], textarea")
            if self.visible(element)
        ]
        if not inputs:
            return False
        return self.set_text(driver, inputs[-1], str(text))

    @staticmethod
    def match_label(label: str, wanted: str) -> bool:
        a, b = norm(label), norm(wanted)
        if not a or not b:
            return False
        return a == b or b in a or a in b

    def sweep(self, driver, config: dict) -> None:
        """Last-resort fill: answer every visible block at random."""
        from ..answers import random_answer

        for question in self.extract(driver):
            value = random_answer(question, config)
            if value is not None:
                self.answer(driver, question, value)
