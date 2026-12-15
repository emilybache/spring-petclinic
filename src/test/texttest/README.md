# TextTest demonstration suites

Approval tests for PetClinic with [TextTest](https://texttest.org). TextTest runs a program, saves
everything it printed (and any files it wrote), and compares that with results a person has read
and approved. The approved files in each test folder are the assertions.

The plan for these suites is in [docs/texttest_demo_plan.md](../../../docs/texttest_demo_plan.md).

| Suite | App | Shows |
|---|---|---|
| [`pets`](pets) | `pets` | A Java test rig for library code: the "Add New Pet" form rules, without starting Spring |
| [`web`](web) | `web` | The whole application over HTTP: CaptureMock records requests once, then replays them to the real server on every run |
| [`web`](web), `-v mariadb` | `web` | The same tests on MariaDB, each with a private database loaded from JSON files, and the rows each test changed as results (dbtext) |

## Running

You need TextTest (`texttestc` on the PATH), a JDK 17 or newer, and for the `web` suite
[uv](https://docs.astral.sh/uv/), which installs the Python rig's packages (`pyproject.toml` in
this folder) the first time it runs.

```
./gradlew texttest
```

compiles the application and the test rigs, then runs every suite in the console. A failing test
fails the build. Gradle's JDK runs the tests.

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

## How the `web` suite works

Each test is a few HTTP requests to the running application, and what it answered.

- `web/petclinic_rig.py` is the program TextTest runs (with `uv run`). It starts the jar from
  `build/libs` on a free port, with its own in-memory H2 database loaded with the usual sample
  data, waits for "Started PetClinicApplication", hands over to CaptureMock, and stops the
  application. Its log goes to `petclinic.log` in the sandbox: not compared, but kept with
  `-keeptmp`, and the place to look when a request gets an error.
- Each test's `httpmocks.web` holds the requests (`<-CLI:` lines) and the answers (`->SRV:`).
  On every run CaptureMock sends the requests to the application, writes its answers into a
  new `httpmocks.web`, and TextTest compares that with the approved one. Only the requests are
  read from the approved file, so a test can be written by hand: see below.
- Each HTML page that comes back is moved out of `httpmocks.web` into a result of its own,
  `page_1.web`, `page_2.web`... in the order of the requests, so `httpmocks.web` stays short:
  the answer there just names its page (`->SRV:200 <page_1>`). JSON and other answers stay in
  `httpmocks.web`. TextTest won't let a result's name end in `.html`, so the rig writes
  `page_1.html` into the sandbox and TextTest collects it as `page_1.web`.
- To see how a page looks, view it from the TextTest GUI: `config.web` sets `view_page.py` as
  the viewer for `page_*` results, which opens a copy in your browser. The copy uses the
  application's own stylesheet and images from `src/main/resources/static`. The icons and
  Bootstrap's script come from webjars, which aren't on disk, so the icons are missing. From a
  command line: `uv run --project src/test/texttest python src/test/texttest/web/view_page.py <page file>`.
- A form post is answered with a redirect, which CaptureMock follows: the answer recorded is
  the page the browser would end up on, with its "New Owner Created" message. The session id
  Spring puts in that page's links changes every run, so `config.web` filters it.
- The application answers in its default language, as the recordings leave out the browser's
  `Accept-Language`. The rig pins that to English.
- Each test starts its own server, which takes 10-15 seconds.
- `add_visit` books a visit in 2099, because the application only accepts visits after
  today by the real clock: a nearer date would start failing once it had passed.

### Recording a test

Make the test's folder, add its name to `testsuite.web`, build (`./gradlew bootJar`) and run
it with recording on, either from the GUI (the CaptureMock option on the "Running" tab) or:

```
texttestc -d src/test/texttest -a web -con -rectraffic 1 -t '^my_test$'
```

A test with no `httpmocks.web` yet records anyway. (Anchor the name: `-t add_owner` would also
pick `add_owner_with_errors`, which would then start recording too.)

The rig opens a browser on CaptureMock's proxy, which passes everything on to the application.
Click through the use case; everything you do is recorded. Recording stops after 60 seconds
with no new request (set `PETCLINIC_RECORD_IDLE` to change that). The rig then removes the
requests for stylesheets, scripts and images, which the browser makes as well. Read the new
`httpmocks.web` and its pages before approving them: they're the test's input and its
expected output.

Recording a test again (`-rectraffic 1` on a test that has an `httpmocks.web`) sends the
requests to the application afresh. The rig makes sure of that: CaptureMock 2.11 would
otherwise answer the requests from the old file.

To record with curl or a script instead, set `PETCLINIC_PROXY_PORT`: the proxy then runs on that
port and no browser opens. Wait until the port answers (the proxy only starts once the
application is ready), then send the requests to `http://127.0.0.1:<port>`.

### On MariaDB: `-v mariadb`

```
./gradlew bootJar
texttestc -d src/test/texttest -a web -v mariadb -con
```

runs the same tests with the application on MariaDB. `./gradlew texttest` doesn't, as it needs a
database server. You need:
- a MariaDB (or MySQL) server on `localhost`, whose `root` user has no password, with an empty
  database called `master` (`create database master;`), which dbtext connects to first;
- a MySQL ODBC driver (`MySQL ODBC ... Unicode Driver`, from MySQL Connector/ODBC; it works with
  MariaDB too). Check with
  `uv run --project src/test/texttest python -c "import pyodbc; print(pyodbc.drivers())"`.

How it works:
- `-v mariadb` reads `config.web.mariadb` and `environment.web.mariadb` as well as the usual
  files. The environment file sets `PETCLINIC_DATABASE=mariadb`, and the rig then uses
  `petclinic_mariadb.py`.
- Each test gets its own database on the server, `petclinicdb_<pid>`, dropped at the end. The
  tables come from the application's own `src/main/resources/db/mysql/schema.sql`, so there's no
  copy of the schema to keep up to date. The rows come from `web/mysqldata/petclinic`, one JSON
  file per table: the same sample data as on H2. The application starts with its `mysql`
  profile and Spring's own database setup turned off, so it adds nothing to that.
- A test can start from different data by having its own `mysqldata/petclinic/<table>.json`: it
  replaces that table's file, and the other tables still come from the suite's folder.
- When the application has stopped, the rig compares every table with its starting file and
  writes what changed: `db_petclinic_created.web`, `..._updated.web`, `..._deleted.web`. Only
  the files with something in them are written, so a test that only reads has none. They're
  approved as version `mariadb` (`db_petclinic_created.web.mariadb`), since on H2 there are none.
  Everything else should be the same on both databases: approve a difference there only as
  version `mariadb`, and only if the application really does behave differently on MariaDB.
- Rows are matched on their primary key. `vet_specialties` has none, so the rig matches its rows
  on all their columns.
- The "Database setup run" option (`-dbtext-setup-default`, or on the GUI's Running tab) saves
  what a test leaves in the database as that test's own starting data, straight into the test's
  folder. Run it on a copy of a test, never on one you want to keep. (The rig supports it, but
  it hasn't been tried with this suite yet.)

### Writing a test by hand

The requests are plain text, so a new test can be made from recorded ones. `add_owner_then_find`
is the request from `add_owner` followed by a search, copied from `find_owners_by_last_name` and
changed to the new owner's last name. Write only the `<-CLI:` lines and their `--HEA:` headers,
run the test, read the answers it gets, and approve them.
