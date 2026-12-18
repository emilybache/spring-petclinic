# TextTest demonstration suites

Approval tests for PetClinic with [TextTest](https://texttest.org). TextTest runs a program, saves
everything it printed (and any files it wrote), and compares that with results a person has read
and approved. The approved files in each test folder are the assertions.

The plan for these suites is in [docs/texttest_demo_plan.md](../../../docs/texttest_demo_plan.md).

| Suite | App | Shows |
|---|---|---|
| [`pets`](pets) | `pets` | A Java test rig for library code: the "Add New Pet" form rules, without starting Spring |
| [`gui`](gui) | `gui` | The whole application in a real browser (headless Edge, driven by Selenium): each test is a use case in the user's words, each page is printed as text with html2ascii. Each test has a private H2 database loaded from JSON files, and the rows it saved are results |
| [`gui`](gui), `-v mariadb` | `gui` | The same tests, with the same results, on MariaDB (dbtext) |

The `pets` suite tests the rules where they're coded, quickly; the `gui` suite tests what users
do, from end to end. There's no suite at the HTTP level: PetClinic's pages are rendered on the
server, so its HTTP traffic is just what a browser sends, and testing that would be the GUI
tests again in a less readable form. (CaptureMock's HTTP record and replay is the tool for an
application with a real API, or one that calls another service.)

## Running

You need TextTest (`texttestc` on the PATH) and a JDK 17 or newer. For the `gui` suite you also
need [uv](https://docs.astral.sh/uv/), which installs the Python rig's packages
(`pyproject.toml` in this folder) the first time it runs, and Microsoft Edge. Selenium
downloads the matching driver (`msedgedriver`) the first time, so that run needs the network.

| Command | Runs |
|---|---|
| `./gradlew texttest` | every suite that runs anywhere: `pets`, and `gui` on H2 |
| `./gradlew texttestMariadb` | `gui` on MariaDB (needs a local server: see "On MariaDB" below) |
| `./gradlew texttestAll` | both: every test there is (add `--continue` to run MariaDB even when the first part fails) |

Each one compiles the application and the test rigs, then runs the tests in the console, with
Gradle's JDK. A failing test fails the build, and so does a selection that matches no test
(TextTest's "Rejected Application", which it reports with exit code 0). To pass more options,
e.g. to run one test:

```
./gradlew texttest -PtexttestArgs="-a gui -t ^add_owner$"
```

Every test's sandbox is kept, passed or failed, in `build/texttest-tmp/<run>/`: what the program
wrote, its log (`gui/<test>/petclinic.log`), and for H2 the database. That's where to look when a
test fails, after the run. `./gradlew clean` removes them. These commands are the ones to use for
people, agents and CI alike, so every run keeps what's needed to investigate a failure.

To look at differences and approve them, build first, then open the TextTest GUI:

```
./gradlew testRig bootJar
texttest -d src/test/texttest
```

Or in the console, with a single suite: `texttestc -d src/test/texttest -a pets -con`. It asks
about each failed test: `v` shows the differences, `a` approves.

TextTest runs whatever is in `build/`, so build again after every code change.

## How the `pets` suite works

- `PetFormTestRig` (in `src/test/java`, package `...owner`) is the program TextTest runs. It reads
  the scenario from files in its working folder, submits the form to the real `PetController`, and
  prints the result. It makes no assertions.
- `config.pets` runs it with `java @build/test-rig.args`: a file that the `testRig` Gradle task
  writes, holding the full classpath.
- Data shared by every test is in the suite folder (`owner.txt`, `pet_types.txt`, `pets.csv`).
  Each test folder holds only what makes it different, usually just `form.txt`. A test's own
  `pets.csv` adds to the suite's (`copy_test_path_merge`), as in `name_used_by_second_pet`.
- What each test covers, and which rules are left to unit tests instead, is in the
  [test strategy](../../../docs/test_strategy.md).

To add a test: make a folder with a `form.txt`, add its name to `testsuite.pets`, run it, read the
new results, and approve them.

## How the `gui` suite works

Each test is something a user does in the browser, and the pages they saw.

- `gui/gui_rig.py` starts the application (with `petclinic_server.py`) from the jar that
  `bootJar` builds, on a free port, with a database of its own (see "The database" below), so
  the tests run in parallel without seeing each other's data. It waits for
  "Started PetClinicApplication", opens headless Edge on the welcome page, runs the test's
  `use_case.py`, and stops the application. The application's log goes to `petclinic.log` in
  the sandbox: not compared, but kept with `-keeptmp`, and the place to look when a page shows
  an error.
- Each test starts its own server, which takes 10-15 seconds; the tests run in parallel.
- A use case is a few lines in the user's words:
  ```python
  go_to_find_owners()
  find_owners_by_last_name("Franklin")
  start_adding_pet()
  enter_pet_details("Fluffy", "2020-05-17", "hamster")
  submit_pet()
  ```
  How each step is done is in `gui/step_definitions.py`, the only file that knows about Selenium
  and the page's markup. To write a test, make a folder with a `use_case.py`, add it to
  `testsuite.gui`, run it, read the pages, and approve them. If a user action is missing, add a
  step. `welcome` has no use case: it just opens the welcome page.
- Steps find buttons and links by a `data-test-id` attribute, added to the templates in
  `src/main/resources/templates` for these tests (`find-owner`, `add-pet`,
  `owner George Franklin`, `add-visit Leo`...), and form fields by the id Thymeleaf gives
  them (`lastName`, `birthDate`, `type`...). Keep those when changing a template.
- The page is saved when the test starts, when it ends (also when a step failed) and wherever
  the use case says `checkpoint("<name>")`, as `<name>_page.html`. `config.gui` passes each
  one through `html2ascii` (from the uitext package), which prints the page as text: headings,
  tables, buttons, `=== ===` for a field, `:fa-search:` for an icon. That's the result,
  `<name>_page.gui`.
- Warnings and errors in the browser's console go to `stderr`, so a JavaScript error fails the
  test even if the page looks fine.
- To watch a test, set `USECASE_REPLAY_DELAY` (seconds to wait before each action) for one
  test: the browser is then visible. E.g. in Git Bash:
  `USECASE_REPLAY_DELAY=1 texttestc -d src/test/texttest -a gui -con -t '^add_pet$'`.

Know what a printout doesn't show before approving one:
- **What's in a field.** html2ascii never prints a field's value: `book_visit`'s
  `visit_form_page` shows the date and description fields empty, though they were filled in.
  A drop-down prints all its options, not the one chosen. When the values matter, the use case
  calls `print_form_state()`, which prints each field's value to `stdout`, as
  `add_pet_name_taken` does.
- **Whether CSS hides something.** Only elements hidden in the HTML itself are left out. The
  menu's toggle button, which the stylesheet hides in a wide window, prints as `Button ''`.
- **Things that change with time.** The owner's page hides its "New Pet has been Added"
  message after 3 seconds (with an inline `display:none`, which html2ascii does obey). The page
  is saved as soon as it has loaded, so the message is there, but a step that waited before
  saving would lose it.
- Dates are set in date fields directly, as `yyyy-mm-dd`, not typed: what to type depends on
  the browser's locale.
- If a printout stops early, look in the sandbox's `framework_tmp/*.collate_errs`: html2ascii
  stops at some markup it can't read, without failing.

### The database

Each test has a private database, which starts with the rows in `gui/mysqldata/petclinic`, one
JSON file per table, and the rows the test saved are results. That's the same on H2 (the
default) and on MariaDB (`-v mariadb`, below), and so are the results: one approved
`db_petclinic_created.gui` is checked on both.

- The tables come from the application's own schema (`src/main/resources/db/h2/schema.sql`, or
  `.../mysql/schema.sql`), so there's no copy of the schema to keep up to date. The rows come
  from the JSON files, not from the application's `data.sql`; they hold the same sample data.
- A test can start from different data by having its own `mysqldata/petclinic/<table>.json`: it
  replaces that table's file, and the other tables still come from the suite's folder.
- When the use case has run, while the application is still running, the rig compares every
  table with its starting file and writes what changed: `db_petclinic_created.gui`,
  `..._updated.gui`, `..._deleted.gui`. Only the files with something in them are written, so a
  test that only reads has none. So `add_owner` shows the new `owners` row, `add_pet` the new
  pet and `book_visit` the new visit, while `add_pet_name_taken` and the tests that only look at
  pages show that nothing was saved.
- Rows are matched on their primary key. `vet_specialties` has none, so the rig matches its rows
  on all their columns. New rows get the next id after the starting data's, on both databases.
- A difference between H2 and MariaDB is a real difference in how the application behaves on
  them: approve it only as version `mariadb`, and only if that's what the application should do.

On H2 (`gui/petclinic_h2.py`):
- The database is a file in the sandbox, `petclinicdb.mv.db`, kept with `-keeptmp`. The rig
  writes the JSON rows as `petclinic_data.sql` in the sandbox, and Spring runs it at startup in
  place of `data.sql`.
- Python can't read H2, so `H2Tables` (in `src/test/java`, package `org.springframework.samples.petclinic`)
  prints the tables as JSON for the rig. Like `PetFormTestRig`, it runs with
  `java @build/test-rig.args`, so it needs `./gradlew testRig` (which `./gradlew texttest` does). It reads the database through the running application
  (`AUTO_SERVER=TRUE`), because stopping the application kills it, and H2 might not have written
  everything to the file by then.
- The comparison and the file format are dbtext's, as on MariaDB.

### On MariaDB: `-v mariadb`

```
./gradlew texttestMariadb
```

runs the same tests with the application on MariaDB (`texttestc ... -a gui -v mariadb`).
`./gradlew texttest` doesn't, as it needs a database server; `./gradlew texttestAll` does both. You need:
- a MariaDB (or MySQL) server on `localhost`, whose `root` user has no password, with an empty
  database called `master` (`create database master;`), which dbtext connects to first;
- a MySQL ODBC driver (`MySQL ODBC ... Unicode Driver`, from MySQL Connector/ODBC; it works with
  MariaDB too). Check with
  `uv run --project src/test/texttest python -c "import pyodbc; print(pyodbc.drivers())"`.

How it works:
- `-v mariadb` reads `config.gui.mariadb` and `environment.gui.mariadb` as well as the usual
  files. The environment file sets `PETCLINIC_DATABASE=mariadb`, and the rig then uses
  `petclinic_mariadb.py`.
- Each test gets its own database on the server, `petclinicdb_<pid>`, dropped at the end. The
  application starts with its `mysql` profile and Spring's own database setup turned off, so it
  adds nothing to the starting data.
- The "Database setup run" option (`-dbtext-setup-default`, or on the GUI's Running tab) saves
  what a test leaves in the database as that test's own starting data, straight into the test's
  folder. Run it on a copy of a test, never on one you want to keep. Only on MariaDB: H2 doesn't
  support it. (The rig supports it, but it hasn't been tried with this suite yet.)
