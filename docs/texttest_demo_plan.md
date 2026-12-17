# Plan: TextTest demonstration suites for Spring PetClinic

The goal is to show what [TextTest](https://texttest.org) can do, and how it fits a standard Java
project, using PetClinic as the example.

The demo builds up in four stages, from a plain Java program to the whole app in a browser. Each
stage shows one TextTest capability and follows the skill from `texttest-agentic-skills` (a local
checkout beside this project) that covers it. Everything goes under
`src/test/texttest/` (the Java layout from `texttest-commandline/java.md`) and runs through Gradle.
The Maven build stays as it is.

**Where it ended up:** two suites. `pets` (Stage 1) tests the domain rules with a Java rig, and
`gui` (Stage 4) tests use cases in a browser, also on MariaDB with `-v mariadb` (Stage 3). Stage
2's `web` suite was built and then dropped (Decision 6): PetClinic has no API, so testing it over
HTTP was the GUI tests again in a less readable form. Its section stays below as a record of
what was learned.

## What's already in place

- TextTest, CaptureMock and uv are installed. Python 3.14 is installed.
- MariaDB is running with a passwordless root user and an empty `master` database. That's exactly
  what dbtext expects.
- Gradle builds on JDK 26.
- Edge 159 is installed (used by Stage 4).

## Stage 1: a Java test rig

Skills: `texttest-commandline` (with `java.md`), `texttest-design`.

Shows the basics: one test is one run of a program, stdout, stderr and the exit code are compared,
and the approved files are the assertions.

- PetClinic has no command line, so a small `TestRig` class goes in `src/test/java`. It reads a
  scenario from plain text files, calls the real domain code, and prints the result for a person to
  read. A good target is the pet registration rules: name required, birth date not in the future, no
  duplicate pet names for one owner. Those rules are spread across `PetValidator` and
  `PetController`.
- The data files are layered: the suite holds the shared pet types and owners, and each test holds
  only the pet it tries to add. They combine with `copy_test_path_merge`.
- About 6–8 tests: a valid pet, each rule failing, and the edge cases (birth date today, the same
  name in different capitals).
- A Gradle `testRig` task writes the classpath into an argument file for `java`. A `texttest` task
  builds and runs the suite (both are in `java.md`).
- Java-specific details to show: the locale is pinned so dates print the same on every machine, and
  stack-trace line numbers are filtered out.
- These tests run in seconds because nothing starts Spring.

## Stage 2: the running web app, record and replay over HTTP (dropped)

Skills: `texttest-mock-http`, `texttest-setup-capturemock`.

**Dropped after Stage 4** (Decision 6): the suite, its rig and CaptureMock are gone, and its
scenarios are covered by the `gui` suite instead. What follows is the record of what was built.

Shows CaptureMock as the client: requests are recorded once, then replayed against the real server
on every run.

**Built** (suite `web`, in `src/test/texttest/web`). How to run, record and view pages is in
`src/test/texttest/README.md`; what it covers and what it found is in the
[test strategy](test_strategy.md).

- `petclinic_rig.py` starts the jar that `bootJar` builds on a free port, with a fresh H2 database,
  waits for "Started PetClinicApplication", replays the recorded requests, and stops the server.
  The app's log goes to `petclinic.log` in the sandbox, which isn't compared. The locale is pinned
  to English, because recordings leave out the browser's `Accept-Language`.
- 7 tests: `vets_json`, `find_owners_by_last_name`, `add_owner`, `add_owner_with_errors`,
  `add_visit`, `crash_page`, and `add_owner_then_find`. That last one was written by hand from the
  requests of two recorded tests.
- **Every HTML page is a result of its own.** The rig moves each HTML answer out of `httpmocks.web`
  into `page_1.html`, `page_2.html`... in request order, and TextTest collects them as
  `page_N.web`. In `httpmocks.web` the answer just names its page (`->SRV:200 <page_1>`), so the
  file stays short. TextTest doesn't allow a `.` in a result's name, so a page can't be stored as
  `.html`. Instead, `view_page.py` is the GUI's `view_program` for `page_*`. It opens a copy in the
  browser, styled with the app's own CSS and images from `src/main/resources/static`. The
  icons are missing, because they come from webjars.
- The jsessionid that Spring puts in links on the page after a form post is filtered in
  `config.web`.
- `add_visit` books a visit in 2099, because the app only accepts visits after today by the real
  clock.
- Each test takes 10–15 seconds to start its server. The tests run in parallel, so the whole
  suite takes about 50 seconds.

Different from what was planned:

- **Recording.** The rig records until no request has come for 60 seconds
  (`PETCLINIC_RECORD_IDLE`); the skill's example rig stops after the first request. It also
  removes the browser's requests for stylesheets, scripts and images, because CaptureMock can't
  exclude paths. Setting `PETCLINIC_PROXY_PORT` fixes the proxy's port and doesn't open a browser,
  so recording with curl can be scripted. The proxy only starts once the app is ready. All the
  recordings so far were made with curl; recording through a browser hasn't been tried.
- **CaptureMock 2.11 bug, worked around in the rig.** On re-recording (`-rectraffic 1`) a test
  that already has an `httpmocks.web`, the proxy answers from the old file instead of the app.
  `start_server_from_texttest` compares the mode (a string from the environment) with a number.
  The rig removes `TEXTTEST_CAPTUREMOCK_REPLAY` before starting the proxy. This is worth fixing in
  CaptureMock.
- **`-t add_owner` also matches `add_owner_with_errors`**, which then starts recording and waits.
  Anchor the name: `-t '^add_owner$'`. A recording that gets no request gives up after 10 minutes.
- **Results show three oddities in the app:**
  - a stray `</a></a>` in the owners list;
  - the "There was an error in creating the owner." flash message is never shown;
  - the error page's message paragraph is always empty.
- **Not checked yet:** opening a page in the browser from the TextTest GUI. The viewer has only
  been run directly, with the command TextTest uses.

Status: removed (Decision 6). The last version is in git history, before the commit that
removed `src/test/texttest/web`.

## Stage 3: a private MariaDB database per test

Skills: `texttest-database` (with `sql.md` and `mysql.md`), `texttest-versions`.

Shows the database contents as both the input and the output of a test.

- The same HTTP suite gets a version that runs on MariaDB (`-v mariadb`). Each test gets its own
  database (`petclinicdb_<pid>`), loaded from JSON files checked in with the tests. Afterwards,
  dbtext writes the rows that were created, updated or deleted as result files. So "add owner" shows
  the new `owners` row, and tests that only read show no changes at all.
- This also shows one suite running on two databases with the same expected HTTP results.
- **To settle when building it:** the app sets up its own schema and seed data at startup. The schema
  should come from the project's `schema.sql` and the rows from the test's own data, so the results
  show only what the test did. Find a way to do that without keeping a second copy of the schema.
- **Needs installing:** a MySQL or MariaDB ODBC driver (a Windows install), and the `dbtext` and
  `pyodbc` Python packages.

**Built** as version `mariadb` of the `web` suite, and **moved** to the `gui` suite when `web`
was dropped (Decision 6). The notes below are from the `web` build; the files are now
`config.gui.mariadb`, `environment.gui.mariadb`, `gui/mysqldata/petclinic` and
`gui/petclinic_mariadb.py`, and the results `db_petclinic_*.gui.mariadb`. How it works and how
to run it is in `src/test/texttest/README.md`.

On `gui`: `add_owner` creates owner 11, `add_pet` creates pet 14 (Fluffy, for owner 1), and
`book_visit` creates visit 5 (for Leo, in 2099). `add_pet_name_taken`, whose form is refused,
and the tests that only read save nothing. Every page is the same as on H2.

- `config.web.mariadb` sets `dbtext_database_path:mysqldata/petclinic`, and
  `environment.web.mariadb` sets `PETCLINIC_DATABASE=mariadb`. The rig then uses
  `petclinic_mariadb.py`, which is imported only for this version, so the H2 runs don't need
  `pyodbc` or an ODBC driver.
- **The schema question, settled:** the rig runs the project's own `db/mysql/schema.sql` one
  statement at a time (dbtext would send it as one query, which the ODBC driver refuses). Then
  dbtext loads the rows from `web/mysqldata/petclinic/*.json`, and the app starts with
  `spring.sql.init.mode=never`. No second copy of the schema.
- The starting JSON is the H2 sample data, written out once with dbtext. **The H2 and MySQL
  sample data differ** (pets' birth dates, visit dates). Only the H2 rows give the approved pages.
- Results: `add_owner` and `add_owner_then_find` create owner 11; `add_visit` creates visit 5
  for pet 7 in 2099. The four tests that only read have no database results. Every page and
  `httpmocks.web` is the same as on H2.
- The MySQL ODBC driver was already installed (26.10); `dbtext` and `pyodbc` were added to
  `pyproject.toml`.

Different from what was planned:

- **The app's `mysql` profile doesn't start on MariaDB.** The jar only has MySQL Connector/J,
  which reads `information_schema.KEYWORDS.RESERVED` (MySQL only), and Hibernate then fails. The
  rig passes `spring.jpa.database-platform=org.hibernate.dialect.MariaDBDialect` to get past it.
  The alternative would be adding the MariaDB driver to the app's runtime dependencies.
- **dbtext's foreign-key retry doesn't work with the MySQL ODBC driver.** The driver reports a
  foreign-key failure as a plain `pyodbc.Error`, not an `IntegrityError`, so `pets.json` failed
  before `types.json` was loaded. The rig turns `FOREIGN_KEY_CHECKS` off while loading. Worth
  fixing in dbtext and noting in the skill's `mysql.md`.
- The rig writes no changes if loading failed. Otherwise every starting row shows as deleted,
  which hides the real error in `stderr`.
- `vet_specialties` has no primary key, so the rig keys it on all columns. The app never writes
  to it, so that hasn't been exercised.
- `./gradlew texttest` still runs only the H2 version, as MariaDB isn't everywhere. Keeping
  MariaDB opt-in, rather than running it by default, is Decision 5.
- The dialect workaround stays in the rig for now; the app's dependencies are unchanged.
- **Not tried yet:** the "Database setup run", and a test with its own starting data.

Status: on `gui`, not committed. The three `db_petclinic_created.gui.mariadb` results are still
to be approved.

## Stage 4: the GUI in a browser

Skill: `texttest-webgui`.

Shows a web page as a readable text diff.

- A Selenium rig, with each test a short use case written in the user's words: find an owner, add a
  pet, book a visit. Pages are saved at checkpoints and printed as text with html2ascii.
- The demo should show html2ascii's limits too: it doesn't show what you typed into a field, and form
  state needs printing separately.
- **Needs installing:** the `selenium` and `uitext` Python packages (done, see below). Edge is
  installed; Chrome isn't, but Selenium can download it.
- The templates only have a few element ids, so the use cases would have to find elements in more
  fragile ways.

**Built** as suite `gui` (in `src/test/texttest/gui`), on headless Edge (Decision 4). How it
works, and what a printout doesn't show, is in `src/test/texttest/README.md`.

- `gui_rig.py` starts the application from the jar on a free port with a fresh H2 database,
  then opens Edge and runs the test's `use_case.py`. The code that starts the application came
  from the `web` rig, and is in `gui/petclinic_server.py`.
- 8 tests: `welcome` (no use case), `find_owner`, `add_owner`, `add_owner_with_errors`,
  `add_pet`, `add_pet_name_taken`, `book_visit`, `error_page`. Each saves a start and an end
  page, and `find_owner` and `book_visit` save one checkpoint each. The owner tests and
  `error_page` were added when the `web` suite was dropped, to cover what only it did.
- `add_owner_with_errors` shows the bug the `web` suite found, as a user sees it: the form
  comes back with its errors, but without "There was an error in creating the owner.".
- `error_page`'s `stderr` has the browser's report that `/oups` answered 500: right for that
  page, and it pins the status.
- Pages are printed with `html2ascii`, run with `uv run` like the rigs, so the same config works
  on Windows and Linux (no `config.gui.posix`).
- The demo of html2ascii's limits: `book_visit`'s `visit_form_page` shows a filled-in form as
  empty, and `add_pet_name_taken` prints its form state to stdout with `print_form_state()`.
- `data-test-id` added to buttons and links only (Decision 3). Form fields already have stable
  ids from `th:field`, and the steps use those.
- Each step that loads a page clicks and then waits for the old page to go and the new one to
  finish loading, never a fixed sleep. A wait that times out after 30 seconds says on `stderr`
  what it was waiting for.
- The browser's language is pinned to English (`--lang=en-US` and `Accept-Language`), and the
  window is 1920x1080 whether headless or visible, so the pages are the same on every machine.
- The browser console's warnings and errors go to `stderr`. None so far.
- The step names come from the user's actions (`find_owners_by_last_name`, `start_adding_pet`,
  `start_booking_visit`...), and links that depend on data take their id from it
  (`owner Betty Davis`, `add-visit Leo`).
- `selenium` and `uitext` added to `pyproject.toml`. Selenium Manager fetched `msedgedriver`.
- The suite takes about 50 seconds. Two runs gave identical results.

Different from what was planned:

- **The template change failed the `web` suite.** Its pages were raw HTML, so each one showed
  the new `data-test-id` attributes, a change no user sees. Printing them as text was tried
  (html2ascii, plus the values the server filled into fields), and then the suite was dropped
  instead (Decision 6).
- **Things the printouts show that aren't obvious:**
  - the menu's toggle button, which CSS hides in a wide window, prints as `Button ''`;
  - the owner's page hides its success message after 3 seconds, so the page has to be saved
    straight after it loads. Two runs agreed, but this is the most likely cause if a test ever
    becomes flaky.
- Dates are set in date fields with JavaScript rather than typed, because what to type depends
  on the browser's locale.
- `./gradlew texttest` now runs `gui` too, so it needs Edge as well as Java and uv.
- **Not tried yet:** watching a test in a visible browser (`USECASE_REPLAY_DELAY`), and Edge on
  Linux.

Status: the first 5 tests are committed. The 3 new tests' results, and the suite's move onto
MariaDB, are still to be approved.

## Running all of it

Skills: `texttest-running-tests`, `texttest-ci`.

- The Python rig uses a uv project in `src/test/texttest`. The config runs it with `uv run`, so
  the same paths work on Windows and Linux. **Done** in Stage 2: `pyproject.toml` and `uv.lock`.
  The `.venv` is git-ignored. CaptureMock was removed from it with the `web` suite.
- `./gradlew texttest` builds what the rigs need and runs every suite without prompts, and a failing
  test fails the build. **Done:** it depends on `testRig` and `bootJar`, and needs `texttestc` and
  `uv` on the PATH, and Edge. It runs `pets`, and `gui` on H2 only; the MariaDB version is run
  by hand (`texttestc -d src/test/texttest -a gui -v mariadb -con`), see Decision 5.
- Since Stage 3, `pyproject.toml` also has `dbtext` and `pyodbc`. Only the MariaDB version
  imports them. Since Stage 4 it also has `selenium` and `uitext`, which only the `gui` rig and
  its `html2ascii` printouts use.
- Optional: a GitHub Actions job running `pets` and `gui`, with JUnit results and the
  sandboxes kept as artifacts. Stage 3 would also need a MySQL service in CI, and Stage 4 needs
  Edge on the agent: GitHub's Linux runners come with Chrome, so either install Edge there or
  let the rig use Chrome on CI (the steps would be the same; Chrome would need its own approved
  pages only if it printed them differently).
- A `README.md` in `src/test/texttest` lists what each suite demonstrates and how to run and approve
  it. What each suite covers, what's left to unit tests and what isn't tested goes in the
  project's [test strategy](test_strategy.md), not in the suites.

## Order of work

Build one stage at a time and stop after each so the first results can be reviewed and approved.
Approving decides what the tests check, so it's done by a person. Stages 1 and 2 need no installs.

All four stages have been built, and Stage 2 dropped. What's left:
- approve the results of `gui`'s new tests (`add_owner`, `add_owner_with_errors`,
  `error_page`), and the three `db_petclinic_created.gui.mariadb` results, then commit;
- optional: the CI job (see "Running all of it").

## Decisions

1. **Stages:** built one at a time, each only when asked for. Nothing is built ahead.
2. **Installs:** each one is installed when the stage that needs it begins (the ODBC driver and
   `dbtext`/`pyodbc` for Stage 3, `selenium`/`uitext` for Stage 4), not before.
3. **Element ids:** Stage 4 adds `data-test-id` attributes to the Thymeleaf templates in
   `src/main/resources/templates`, so the use cases can find elements by stable ids. The templates
   aren't changed before Stage 4. Done: only buttons and links got one, since form fields already
   have stable ids from `th:field`.
4. **Browser:** Edge, the one installed (decided at the start of Stage 4). Chrome, downloaded by
   Selenium, was the other option; it's more common on Linux CI agents.
5. **MariaDB stays an opt-in version** (decided after Stage 3 was built). The MariaDB tests run
   only with `-v mariadb`, so they don't show in a plain run of the GUI or console, and
   `./gradlew texttest` doesn't run them. That's a known cost: they're easy to forget. The
   reasons for keeping it:
   - one set of tests and pages serves both databases, and only real differences
     get a `.mariadb` file (so far just the database results), so a page that differs between
     the databases fails instead of drifting apart;
   - a plain run needs no database server, so the suite runs anywhere with Java and uv.

   Considered and not chosen:
   - `extra_version:mariadb` in the config, which runs every test on both databases in a
     plain run, but then every machine and CI job needs MariaDB;
   - a separate application, which would need a copy of every test and page;
   - MariaDB only, which drops the setup-free H2 run.
6. **No HTTP-level suite** (decided after Stage 4 was built). The `web` suite (Stage 2) is
   dropped, and the MariaDB version moved to `gui`. PetClinic renders its pages on the server
   and has no API (only `/vets` also answers JSON, which a controller test covers), so its HTTP
   traffic is just what a browser sends. Testing that repeated the `gui` tests in HTTP terms,
   approved markup users never see, and needed the most plumbing of any suite (session-id
   filters, a CaptureMock workaround, recording sessions). The example aims to show TextTest
   for approved scenarios that users care about: `pets` for the rules, `gui` for the use cases.

   What was given up: the CaptureMock HTTP demo, which fits a project with a real API or an
   outside service to mock, and running every page test without a browser.
