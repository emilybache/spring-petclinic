"""TextTest rig for the 'web' suite: the whole PetClinic application, tested over HTTP.

Starts the jar that 'gradlew bootJar' builds, on a free port with its own in-memory H2
database (or, with PETCLINIC_DATABASE=mariadb, set by -v mariadb, a MariaDB database of its
own: see petclinic_mariadb.py), then either

- replays: sends the requests recorded in the test's httpmocks file to the application, and
  CaptureMock writes what it answered into a new httpmocks file for TextTest to compare, or
- records: starts CaptureMock's proxy in front of the application. Every request sent to the
  proxy (from a browser, or curl) is passed on and recorded with its answer.

Then it stops the application, and moves each HTML page in the new httpmocks file into a file
of its own (page_1.html, ...), which TextTest compares as page_1.web. The application's log is
kept in petclinic.log in the sandbox, which isn't compared: run with -keeptmp to read it.

While recording, these environment variables apply:
  PETCLINIC_PROXY_PORT  run the proxy on this port, and don't open a browser: you send the
                        requests yourself, e.g. with curl
  PETCLINIC_RECORD_IDLE seconds without a new request before recording stops (default 60)
"""

import os
import re
import sys
import time
import webbrowser
from pathlib import Path

import capturemock

# petclinic_server.py, which starts the application, is shared with the 'gui' suite's rig
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from petclinic_server import find_free_port, start_petclinic, stop_petclinic

# A browser fetches these as well as the pages. They aren't what the tests are about, and
# would fill the recording with CSS, fonts and images, so they're removed from it.
STATIC_PATHS = re.compile(r"<-CLI:\w+ /(resources/|webjars/|favicon|\.well-known/)")


def main():
    port = find_free_port()
    url = f"http://127.0.0.1:{port}"
    recording = capturemock.texttest_is_recording()
    process = None
    database = None
    try:
        spring_arguments = []
        if os.getenv("PETCLINIC_DATABASE") == "mariadb":
            # Only here: the H2 runs don't need dbtext, or an ODBC driver
            from petclinic_mariadb import PetClinicTestDB
            database = PetClinicTestDB()
            database.create_from_project_schema()
            spring_arguments = database.spring_arguments()
        process = start_petclinic(port, spring_arguments)
        print("PetClinic started")
        if recording:
            # Only now, so that nothing reaches the proxy before the application can answer
            proxy_port = os.getenv("PETCLINIC_PROXY_PORT")
            # When re-recording a test, TextTest also names its approved httpmocks file, and
            # CaptureMock 2.11 hands that to the proxy, which then answers from the old file
            # instead of the application. (It compares the mode from the environment, a
            # string, with a number.) A recording should only ever see the real application.
            os.environ.pop("TEXTTEST_CAPTUREMOCK_REPLAY", None)
            env = capturemock.start_server_from_texttest(url, port=int(proxy_port or 0))
            proxy_url = "http://" + env["CAPTUREMOCK_SERVER"]
            if not proxy_port:
                webbrowser.open_new(proxy_url)
            wait_until_idle(os.environ["TEXTTEST_CAPTUREMOCK_RECORD"])
        else:
            capturemock.replay_for_server(serverAddress=url)
    finally:
        if process:
            stop_petclinic(process)
            print("PetClinic stopped")
        capturemock.terminate()
        if database:
            try:
                # Once the application has stopped, so that everything it wrote is there
                database.write_changes()
            finally:
                database.drop()
    record_file = os.environ["TEXTTEST_CAPTUREMOCK_RECORD"]
    if recording:
        drop_static_requests(record_file)
    split_out_pages(record_file)


def wait_until_idle(record_file):
    """Records until there's been no new request for PETCLINIC_RECORD_IDLE seconds.
    Gives up if no request comes at all, e.g. when a new test starts recording by itself."""
    idle_limit = float(os.getenv("PETCLINIC_RECORD_IDLE", "60"))
    path = Path(record_file)
    last_size, last_change = 0, time.monotonic()
    while True:
        size = path.stat().st_size if path.exists() else 0
        if size != last_size:
            last_size, last_change = size, time.monotonic()
        elif size > 0 and time.monotonic() - last_change > idle_limit:
            return
        elif size == 0 and time.monotonic() - last_change > 10 * 60:
            sys.stderr.write("Recording, but no request came in 10 minutes: stopped\n")
            return
        time.sleep(0.5)


def drop_static_requests(record_file):
    path = Path(record_file)
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    exchanges = re.split(r"(?m)^(?=<-CLI:)", text)
    path.write_text("".join(e for e in exchanges if not STATIC_PATHS.match(e)), encoding="utf-8")


def split_out_pages(record_file):
    """Moves each HTML page the application answered with into a file of its own, page_1.html,
    page_2.html..., in the order of the requests, so httpmocks.web shows just the requests and
    what came back, and each page can be opened in a browser. The answer in httpmocks.web then
    names its page: '->SRV:200 <page_1>'. CaptureMock only reads the requests when replaying,
    so this makes no difference to what is sent."""
    path = Path(record_file)
    if not path.exists():
        return
    parts = re.split(r"(?m)^(?=<-CLI:|->SRV:)", path.read_text(encoding="utf-8"))
    page_count = 0
    for i, part in enumerate(parts):
        # An answer: status, body, then its headers, one per line
        answer = re.fullmatch(r"->SRV:(\d+) (.*?)((?:\n--HEA:[^\n]*)*)\n?", part, re.DOTALL)
        if answer and "--HEA:Content-Type=text/html" in answer.group(3):
            page_count += 1
            page = f"page_{page_count}"
            Path(page + ".html").write_text(answer.group(2), encoding="utf-8")
            parts[i] = f"->SRV:{answer.group(1)} <{page}>{answer.group(3)}\n"
    path.write_text("".join(parts), encoding="utf-8")


if __name__ == "__main__":
    main()
