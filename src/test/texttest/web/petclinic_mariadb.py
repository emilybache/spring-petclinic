"""A private MariaDB database for one test of the 'web' suite, used with -v mariadb.

dbtext creates the database on the local server, the project's own schema creates the tables,
and the rows come from the test's starting data (mysqldata/petclinic/<table>.json in the
sandbox, which TextTest puts together from the suite's and the test's folders). The
application starts with Spring's own database setup turned off, so it adds no rows of its own.
When the test has run, the rows it created, updated or deleted are written as result files.

Needs a MariaDB or MySQL server on localhost with a passwordless root and an empty 'master'
database, and a MySQL or MariaDB ODBC driver: see the texttest-database skill (mysql.md).
"""

import os
from pathlib import Path

from dbtext import MySQL_DBText

PROJECT_ROOT = Path(__file__).resolve().parents[4]
SCHEMA_FILE = PROJECT_ROOT / "src" / "main" / "resources" / "db" / "mysql" / "schema.sql"
# Where the starting data is in the sandbox: the dbtext_database_path in config.web.mariadb.
# The database's name, petclinicdb_<pid>, makes a setup run write it back to the same place.
DATA_FOLDER = "mysqldata"
TABLES_DIR = DATA_FOLDER + "/petclinic"


class PetClinicTestDB(MySQL_DBText):
    def __init__(self):
        super().__init__("petclinicdb_" + str(os.getpid()))

    def create_from_project_schema(self):
        self.create_empty_db()
        self.iscreated = True  # so that drop() removes it, even if what follows fails
        # dbtext would send the whole file as one query, which the ODBC driver refuses, so
        # each statement goes separately. The file itself is the application's, unchanged.
        with self.make_connection(self.database_name) as connection:
            for statement in SCHEMA_FILE.read_text(encoding="utf-8").split(";"):
                if statement.strip():
                    self.execute_setup_query(connection, statement)
        self.populate_empty_db(None, tables_dir=TABLES_DIR)
        self.loaded = True

    def read_tables_dir(self, connection, tables_dir):
        # dbtext loads the tables in any order, and retries one that fails on a foreign key
        # once the others are in. But the MySQL ODBC driver reports that failure as a plain
        # pyodbc.Error, not the IntegrityError dbtext looks for, so pets.json fails for want of
        # types.json. Instead, the foreign keys are only checked once every row is in.
        self.execute_setup_query(connection, "SET FOREIGN_KEY_CHECKS=0")
        try:
            super().read_tables_dir(connection, tables_dir)
        finally:
            self.execute_setup_query(connection, "SET FOREIGN_KEY_CHECKS=1")

    def spring_arguments(self):
        """Command-line arguments that point the application at this database"""
        return ["--spring.profiles.active=mysql",
                "--spring.sql.init.mode=never",
                f"--spring.datasource.url=jdbc:mysql://localhost/{self.database_name}",
                "--spring.datasource.username=root",
                "--spring.datasource.password=",
                # The application's MySQL driver (Connector/J) can't read MariaDB's metadata:
                # it asks for information_schema.KEYWORDS.RESERVED, which only MySQL has, and
                # Hibernate then fails to start. Naming the dialect means Hibernate doesn't ask.
                "--spring.jpa.database-platform=org.hibernate.dialect.MariaDBDialect"]

    def write_changes(self):
        if not getattr(self, "loaded", False):
            return  # it never held the starting data, so every row would show as deleted
        self.dumpchanges("db_petclinic_{type}.web", tables_dir=TABLES_DIR)
        # A "Database setup run" from TextTest: save the database as the test's starting data
        if "TEXTTEST_DB_SETUP" in os.environ:
            self.write_data(DATA_FOLDER, json_format=True)

    def get_primary_key_columns(self, connection, table_name):
        # vet_specialties has no primary key. Without one, dbtext would report a new row in it
        # as "updated", so key it on all its columns: a row there is only added or removed.
        return super().get_primary_key_columns(connection, table_name) or \
            tuple(column.column_name for column in connection.cursor().columns(table=table_name))
