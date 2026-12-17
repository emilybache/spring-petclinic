"""TextTest rig for the 'gui' suite: PetClinic's pages, used in a real browser.

Starts the jar that 'gradlew bootJar' builds, on a free port with its own in-memory H2 database
(so tests can run in parallel without seeing each other's data), opens headless Edge on the
welcome page, and runs the test's use_case.py: a few lines saying what a user does, with the
steps from step_definitions.py. A test with no use_case.py just opens the welcome page.

The browser's page is saved at the start, at the end and at each checkpoint the use case asks
for, as <name>_page.html. TextTest prints each one as text with html2ascii (see config.gui).

With PETCLINIC_DATABASE=mariadb (set by -v mariadb), the application runs on a MariaDB
database of its own instead, and the rows the test changed are written as results: see
petclinic_mariadb.py.
"""

import os
from pathlib import Path

import step_definitions
from petclinic_server import find_free_port, start_petclinic, stop_petclinic


def main():
    database = None
    process = None
    try:
        spring_arguments = []
        if os.getenv("PETCLINIC_DATABASE") == "mariadb":
            # Only here: the H2 runs don't need dbtext, or an ODBC driver
            from petclinic_mariadb import PetClinicTestDB
            database = PetClinicTestDB()
            database.create_from_project_schema()
            spring_arguments = database.spring_arguments()
        port = find_free_port()
        process = start_petclinic(port, spring_arguments)
        run_use_case(f"http://127.0.0.1:{port}")
    finally:
        if process:
            stop_petclinic(process)
        if database:
            try:
                # Once the application has stopped, so that everything it wrote is there
                database.write_changes()
            finally:
                database.drop()


def run_use_case(url):
    step_definitions.setup(url)
    try:
        use_case = Path("use_case.py")
        if use_case.is_file():
            code = compile(use_case.read_text(encoding="utf-8"), "use_case.py", "exec")
            exec(code, {"__name__": "use_case"})
    finally:
        step_definitions.close()


if __name__ == "__main__":
    main()
