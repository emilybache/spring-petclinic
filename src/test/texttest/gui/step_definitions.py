"""What a user can do in PetClinic, for the use cases (use_case.py) of the 'gui' suite.

The use cases say what the user does; this file says how, with Selenium. Elements are found by
their data-test-id attribute (buttons and links, added to the templates for these tests) or by
the id Thymeleaf gives each form field (name, birthDate, type...), never by CSS classes or the
page's layout.

At each checkpoint the browser's current page is saved as <name>_page.html, which TextTest
prints as text with html2ascii and compares as <name>_page.gui.
"""

import os
import sys
import time

from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

# Well above the slowest normal answer, also with every test's server starting at once
WAIT_TIMEOUT = 30

driver = None
base_url = None
# Set by TextTest's "Replay pause" (-delay) for tests with a usecase.gui file, or by hand:
# the browser is then visible, and each action waits this many seconds, so a person can watch.
delay = float(os.getenv("USECASE_REPLAY_DELAY", "0") or 0)


# --- Opening and closing the browser -----------------------------------------------------

def setup(url):
    global driver, base_url
    base_url = url
    options = webdriver.EdgeOptions()
    if not delay:
        options.add_argument("--headless=new")
    # The same size headless and visible, and on every machine: the layout responds to it
    options.add_argument("--window-size=1920,1080")
    # The application answers in the browser's language: pinned, so it's English everywhere
    options.add_argument("--lang=en-US")
    options.add_experimental_option("prefs", {"intl.accept_languages": "en-US"})
    # Keep the browser console, so close() can report JavaScript errors
    options.set_capability("ms:loggingPrefs", {"browser": "ALL"})
    driver = webdriver.Edge(options=options)
    driver.get(url)
    checkpoint("start")


def close():
    """Saves the page the browser ended on and closes the browser. The rig calls this even when
    a step failed, so a failed test shows the page as it was when it went wrong."""
    if driver is None:
        return
    try:
        checkpoint("end")
        report_console_errors()
    finally:
        driver.quit()


def checkpoint(name):
    """Saves the page as it is now, as <name>_page.html."""
    with open(f"{name}_page.html", "w", encoding="utf-8") as f:
        f.write(driver.page_source)


def report_console_errors():
    """Warnings and errors in the browser console go to stderr, which is compared, so a
    JavaScript error that the page doesn't show still fails the test."""
    for entry in driver.get_log("browser"):
        if entry["level"] in ("WARNING", "SEVERE"):
            message = entry["message"].replace(base_url, "<petclinic>")
            sys.stderr.write(f"Browser console {entry['level']}: {message}\n")


# --- Things a user does -------------------------------------------------------------------

def go_to_find_owners():
    click_and_wait_for_page(by_test_id("menu-owners"))


def find_owners_by_last_name(last_name):
    """One match opens that owner's page; several show the list of owners."""
    enter_text("lastName", last_name)
    click_and_wait_for_page(by_test_id("find-owner"))


def start_adding_owner():
    """From the Find Owners page."""
    click_and_wait_for_page(by_test_id("add-owner"))


def enter_owner_details(first_name, last_name, address, city, telephone):
    enter_text("firstName", first_name)
    enter_text("lastName", last_name)
    enter_text("address", address)
    enter_text("city", city)
    enter_text("telephone", telephone)


def submit_owner():
    click_and_wait_for_page(by_test_id("submit-owner"))


def go_to_error_page():
    """The menu's 'Error' item, which makes the application fail on purpose."""
    click_and_wait_for_page(by_test_id("menu-error"))


def open_owner(full_name):
    """From the list of owners."""
    click_and_wait_for_page(by_test_id(f"owner {full_name}"))


def start_adding_pet():
    """From the owner's page."""
    click_and_wait_for_page(by_test_id("add-pet"))


def enter_pet_details(name, birth_date, pet_type):
    enter_text("name", name)
    enter_date("birthDate", birth_date)
    pause()
    Select(driver.find_element(By.ID, "type")).select_by_visible_text(pet_type)


def submit_pet():
    click_and_wait_for_page(by_test_id("submit-pet"))


def start_booking_visit(pet_name):
    """From the owner's page."""
    click_and_wait_for_page(by_test_id(f"add-visit {pet_name}"))


def enter_visit_details(date, description):
    enter_date("date", date)
    enter_text("description", description)


def submit_visit():
    click_and_wait_for_page(by_test_id("submit-visit"))


def print_form_state():
    """Prints what is in each field of the form on the page. html2ascii can't show it: it never
    prints what's in a text field, and prints every option of a drop-down, not the one chosen."""
    print("Form fields:")
    for field in driver.find_elements(By.CSS_SELECTOR, "form input, form select"):
        if field.get_attribute("type") in ("hidden", "submit", "button"):
            continue
        if field.tag_name == "select":
            chosen = Select(field).all_selected_options
            value = chosen[0].text if chosen else ""
        else:
            value = field.get_attribute("value")
        print(f"  {field.get_attribute('id')} = {value}")


# --- How ---------------------------------------------------------------------------------

def by_test_id(test_id):
    return By.CSS_SELECTOR, f'[data-test-id="{test_id}"]'


def pause():
    if delay:
        time.sleep(delay)


def enter_text(field_id, text):
    pause()
    field = driver.find_element(By.ID, field_id)
    field.clear()
    field.send_keys(text)


def enter_date(field_id, iso_date):
    """Sets a date field to a date written as yyyy-mm-dd. Typing it, as a user does, would
    depend on the browser's locale (mm/dd/yyyy in the US, dd.mm.yyyy in Germany...), so the
    value is set directly, which is what the browser sends with the form either way."""
    pause()
    field = driver.find_element(By.ID, field_id)
    driver.execute_script("arguments[0].value = arguments[1]", field, iso_date)


def click_and_wait_for_page(locator):
    """Clicks a link or button that loads a new page, and waits until it has."""
    pause()
    old_page = driver.find_element(By.TAG_NAME, "html")
    wait_for(EC.element_to_be_clickable(locator), f"{locator[1]} to be clickable").click()
    wait_for(EC.staleness_of(old_page), f"a new page after clicking {locator[1]}")
    wait_for(lambda d: d.execute_script("return document.readyState") == "complete",
             f"the page after clicking {locator[1]} to load")


def wait_for(condition, what):
    try:
        return WebDriverWait(driver, WAIT_TIMEOUT).until(condition)
    except TimeoutException:
        sys.stderr.write(f"Timed out after {WAIT_TIMEOUT} seconds waiting for {what}\n")
        raise
