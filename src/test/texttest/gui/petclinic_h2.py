"""A private H2 database for one test of the 'gui' suite: the default, with no -v.

It does what petclinic_mariadb.py does on MariaDB, so that both give the same results:
- The tables come from the application's own schema (src/main/resources/db/h2/schema.sql).
- The rows come from the test's starting data, mysqldata/petclinic/<table>.json in the
  sandbox: the same files as on MariaDB. The rig turns them into a SQL script, which Spring
  runs at startup in place of the application's own data.sql.
- When the test has run, the rows it created, updated or deleted are written as
  db_petclinic_created.gui and so on, in the same format as dbtext writes for MariaDB.

The database is a file in the sandbox, not in memory, so that something other than the
application can read it. Python has no H2 driver, so H2Tables (in src/test/java) reads it,
through the running application (AUTO_SERVER): stopping the application kills it, which could
lose what H2 hadn't written to the file yet. It runs with the classpath in build/test-rig.args,
which 'gradlew testRig' writes after compiling it.
"""

import json
import os
import subprocess
from pathlib import Path

from dbtext import jsonutils

from petclinic_server import PROJECT_ROOT, find_java

TEST_RIG_ARGS = PROJECT_ROOT / "build" / "test-rig.args"
TABLE_PRINTER = "org.springframework.samples.petclinic.H2Tables"
# Where the starting data is in the sandbox: the dbtext_database_path in config.gui
TABLES_DIR = Path("mysqldata") / "petclinic"
USER = "sa"


class PetClinicH2DB:
    def __init__(self):
        sandbox = Path.cwd()
        self.url = f"jdbc:h2:file:{(sandbox / 'petclinicdb').as_posix()};AUTO_SERVER=TRUE"
        self.data_script = sandbox / "petclinic_data.sql"

    def create_from_project_schema(self):
        if not TEST_RIG_ARGS.is_file():
            raise SystemExit(f"Can't find {TEST_RIG_ARGS}: run 'gradlew testRig'")
        self.data_script.write_text(make_data_script(TABLES_DIR), encoding="utf-8")

    def spring_arguments(self):
        """Command-line arguments that point the application at this database"""
        return [f"--spring.datasource.url={self.url}",
                f"--spring.datasource.username={USER}",
                "--spring.datasource.password=",
                # Spring only sets up an in-memory database by itself, so: always. The schema
                # is the application's own (from application.properties), the rows are ours.
                "--spring.sql.init.mode=always",
                f"--spring.sql.init.data-locations=file:{self.data_script.as_posix()}"]

    def write_changes(self):
        """Call while the application is still running: H2 is read through it"""
        final_tables = self.read_tables()
        created, updated, deleted = {}, {}, {}
        for table_name, table in final_tables.items():
            initial_rows = read_table_file(TABLES_DIR / (table_name + ".json"))
            c, u, d = categorise(initial_rows, table["rows"], table["key"])
            if c:
                created[table_name] = c
            if u:
                updated[table_name] = u
            if d:
                deleted[table_name] = d
        for change_type, changes in [("created", created), ("updated", updated), ("deleted", deleted)]:
            if changes:
                jsonutils.dump_json_tables(changes, f"db_petclinic_{change_type}.gui", sort_keys=True)

    def read_tables(self):
        command = [find_java(), f"@{TEST_RIG_ARGS}", TABLE_PRINTER, self.url, USER]
        result = subprocess.run(command, capture_output=True, encoding="utf-8", stdin=subprocess.DEVNULL)
        if result.returncode != 0:
            raise SystemExit(f"H2Tables couldn't read the database:\n{result.stderr}")
        return json.loads(result.stdout)

    def drop(self):
        pass  # the database is a file in the sandbox, which TextTest removes


def make_data_script(tables_dir):
    """INSERT statements for every row in tables_dir/<table>.json"""
    # Rows go in table by table, in any order, so the foreign keys are checked at the end
    lines = ["SET REFERENTIAL_INTEGRITY FALSE;"]
    for table_file in sorted(tables_dir.glob("*.json")):
        table_name = table_file.stem
        rows = read_table_file(table_file)
        for row in rows:
            columns = ", ".join(row)
            values = ", ".join(sql_literal(value) for value in row.values())
            lines.append(f"INSERT INTO {table_name} ({columns}) VALUES ({values});")
        # The ids the application gives new rows follow on from these, as on MariaDB
        ids = [row["id"] for row in rows if isinstance(row.get("id"), int)]
        if ids:
            lines.append(f"ALTER TABLE {table_name} ALTER COLUMN id RESTART WITH {max(ids) + 1};")
    lines.append("SET REFERENTIAL_INTEGRITY TRUE;")
    return "\n".join(lines) + "\n"


def sql_literal(value):
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return repr(value)
    return "'" + str(value).replace("'", "''") + "'"


def read_table_file(path):
    if not path.is_file():
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def categorise(initial_rows, final_rows, key):
    """The same comparison dbtext makes on MariaDB (DBText.categorise): rows are matched on
    their primary key, and a row whose key is in both but whose values differ is updated"""
    def key_of(row):
        return tuple(row[column] for column in key if column in row)

    initial_keys = {key_of(row) for row in initial_rows}
    final_keys = {key_of(row) for row in final_rows}
    deleted = [row for row in initial_rows if key_of(row) not in final_keys]
    created, updated = [], []
    for row in final_rows:
        if key_of(row) not in initial_keys:
            created.append(row)
        elif row not in initial_rows:
            updated.append(row)
    return created, updated, deleted
