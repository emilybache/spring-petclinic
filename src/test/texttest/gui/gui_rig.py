"""TextTest rig for the 'gui' suite: PetClinic's pages, used in a real browser.

Starts the jar that 'gradlew bootJar' builds, on a free port with its own in-memory H2 database
(so tests can run in parallel without seeing each other's data), opens headless Edge on the
welcome page, and runs the test's use_case.py: a few lines saying what a user does, with the
steps from step_definitions.py. A test with no use_case.py just opens the welcome page.

The browser's page is saved at the start, at the end and at each checkpoint the use case asks
for, as <name>_page.html. TextTest prints each one as text with html2ascii (see config.gui).
"""

import sys
from pathlib import Path

# petclinic_server.py, which starts the application, is shared with the 'web' suite's rig
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from petclinic_server import find_free_port, start_petclinic, stop_petclinic

import step_definitions


def main():
    port = find_free_port()
    process = start_petclinic(port)
    try:
        step_definitions.setup(f"http://127.0.0.1:{port}")
        try:
            use_case = Path("use_case.py")
            if use_case.is_file():
                code = compile(use_case.read_text(encoding="utf-8"), "use_case.py", "exec")
                exec(code, {"__name__": "use_case"})
        finally:
            step_definitions.close()
    finally:
        stop_petclinic(process)


if __name__ == "__main__":
    main()
