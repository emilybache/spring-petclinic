"""TextTest rig for the 'gui' suite: PetClinic's pages, used in a real browser.

Starts the jar that 'gradlew bootJar' builds, on a free port with a database of its own (so
tests can run in parallel without seeing each other's data), opens headless Edge on the
welcome page, and runs the test's use_case.py: a few lines saying what a user does, with the
steps from step_definitions.py. A test with no use_case.py just opens the welcome page.

The browser's page is saved at the start, at the end and at each checkpoint the use case asks
for, as <name>_page.html. TextTest prints each one as text with html2ascii (see config.gui).

The database starts with the rows in mysqldata/petclinic, and the rows the test changed are
written as results. It's H2 (petclinic_h2.py), or with PETCLINIC_DATABASE=mariadb (set by
-v mariadb) MariaDB (petclinic_mariadb.py). Both give the same results.
"""

import os
from pathlib import Path

import step_definitions
from petclinic_server import find_free_port, start_petclinic, stop_petclinic


def main():
    database = make_database()
    process = None
    try:
        database.create_from_project_schema()
        port = find_free_port()
        process = start_petclinic(port, database.spring_arguments())
        try:
            run_use_case(f"http://127.0.0.1:{port}")
        finally:
            # While the application still runs: H2 can only be read through it. Each step
            # waits for its page, so what the application saved is in the database by now.
            database.write_changes()
    finally:
        if process:
            stop_petclinic(process)
        database.drop()


def make_database():
    if os.getenv("PETCLINIC_DATABASE") == "mariadb":
        # Only here: the H2 runs don't need an ODBC driver
        from petclinic_mariadb import PetClinicTestDB
        return PetClinicTestDB()
    else:
        from petclinic_h2 import PetClinicH2DB
        return PetClinicH2DB()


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
