# Plan: TextTest demonstration suites for Spring PetClinic

The goal is to show what [TextTest](https://texttest.org) can do, and how it fits a standard Java
project, using PetClinic as the example.

The demo builds up in four stages, from a plain Java program to the whole app in a browser. Each
stage shows one TextTest capability and follows the skill from `texttest-agentic-skills` (a local
checkout beside this project) that covers it. Everything goes under
`src/test/texttest/` (the Java layout from `texttest-commandline/java.md`) and runs through Gradle.
The Maven build stays as it is.

## What's already in place

- TextTest, CaptureMock and uv are installed. Python 3.14 is installed.
- MariaDB is running with a passwordless root user and an empty `master` database. That's exactly
  what dbtext expects.
- Gradle builds on JDK 26.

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

## Stage 2: the running web app, record and replay over HTTP

Skills: `texttest-mock-http`, `texttest-setup-capturemock`.

Shows CaptureMock as the client: requests are recorded once, then replayed against the real server
on every run.

- A Python rig starts the jar that `bootJar` builds on a free port, waits for "Started
  PetClinicApplication", replays the recorded requests, and stops the server.
- Recording is easy here because every page link is relative. You browse the app through
  CaptureMock's proxy and everything you click gets recorded. Plain curl works too.
- Tests: the `/vets` JSON endpoint, finding owners by last name, adding an owner (a form post
  answered with a redirect), adding a visit, a form with validation errors, and `/oups` (an error
  page the app produces on purpose).
- Shows how to write a test by hand: copy recorded requests into a new `httpmocks` file and approve
  the responses it gets.
- It starts with the built-in H2 database, so no setup is needed. Each test runs its own server, and
  the app startup takes about 5–10 seconds per test.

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

## Stage 4: the GUI in a browser

Skill: `texttest-webgui`.

Shows a web page as a readable text diff.

- A Selenium rig, with each test a short use case written in the user's words: find an owner, add a
  pet, book a visit. Pages are saved at checkpoints and printed as text with html2ascii.
- The demo should show html2ascii's limits too: it doesn't show what you typed into a field, and form
  state needs printing separately.
- **Needs installing:** the `selenium` and `uitext` Python packages. Edge is installed; Chrome isn't,
  but Selenium can download it.
- The templates only have a few element ids, so the use cases would have to find elements in more
  fragile ways.

## Running all of it

Skills: `texttest-running-tests`, `texttest-ci`.

- The Python rigs share one uv project in `src/test/texttest`. The config runs them with `uv run`, so
  the same paths work on Windows and Linux.
- `./gradlew texttest` builds what the rigs need and runs every suite without prompts, and a failing
  test fails the build.
- Optional: a GitHub Actions job running Stages 1–2, with JUnit results and the sandboxes kept as
  artifacts. Stage 3 would also need a MySQL service in CI.
- A `README.md` in `src/test/texttest` lists what each suite demonstrates and how to run and approve
  it. What each suite covers, what's left to unit tests and what isn't tested goes in the
  project's [test strategy](test_strategy.md), not in the suites.

## Order of work

Build one stage at a time and stop after each so the first results can be reviewed and approved.
Approving decides what the tests check, so it's done by a person. Stages 1 and 2 need no installs.

## Decisions

1. **Stages:** built one at a time, each only when asked for. Nothing is built ahead.
2. **Installs:** each one is installed when the stage that needs it begins (the ODBC driver and
   `dbtext`/`pyodbc` for Stage 3, `selenium`/`uitext` for Stage 4), not before.
3. **Element ids:** Stage 4 adds `data-test-id` attributes to the Thymeleaf templates in
   `src/main/resources/templates`, so the use cases can find elements by stable ids. The templates
   aren't changed before Stage 4.
4. **Browser:** decided at the start of Stage 4 (the installed Edge, or Chrome downloaded by
   Selenium).
