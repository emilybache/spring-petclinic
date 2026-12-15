"""Opens a page saved by the 'web' suite (page_1.web, or page_1.html in a sandbox) in the browser.

TextTest runs this to view page_* results (view_program in config.web). The browser needs a
file ending in .html, so the page is copied to one in the temporary folder. In the copy, links
to the application's stylesheet and images point at src/main/resources/static, so the page
looks as it does in the application. The icons and Bootstrap's script come from webjars,
which aren't on disk, so they're missing.

  uv run python view_page.py <page file>
"""

import re
import sys
import tempfile
import webbrowser
from pathlib import Path

STATIC = Path(__file__).resolve().parents[3] / "main" / "resources" / "static"


def main(page_file):
    page = Path(page_file).resolve()
    html = page.read_text(encoding="utf-8")
    # The session id Spring adds to links (or the filter's placeholder for it) would stop
    # the browser finding the files
    html = re.sub(r";jsessionid=(<session id>|[0-9A-F]+)", "", html)
    html = re.sub(r"(href|src)=\"/resources/", rf'\1="{STATIC.as_uri()}/resources/', html)
    # Named after the test: TextTest may pass its filtered copy, in the sandbox's framework_tmp
    test = page.parent.parent if page.parent.name == "framework_tmp" else page.parent
    copy = Path(tempfile.gettempdir()) / "petclinic-pages" / f"{test.name}_{page.stem}.html"
    copy.parent.mkdir(exist_ok=True)
    copy.write_text(html, encoding="utf-8")
    webbrowser.open(copy.as_uri())


if __name__ == "__main__":
    main(sys.argv[1])
