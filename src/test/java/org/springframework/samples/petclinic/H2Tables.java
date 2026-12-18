/*
 * Copyright 2012-2025 the original author or authors.
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *      https://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

package org.springframework.samples.petclinic;

import java.sql.Connection;
import java.sql.DatabaseMetaData;
import java.sql.DriverManager;
import java.sql.ResultSet;
import java.sql.ResultSetMetaData;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import tools.jackson.databind.json.JsonMapper;

/**
 * Prints every table of an H2 database as JSON, for the TextTest rig of the 'gui' suite
 * ({@code src/test/texttest/gui/petclinic_h2.py}), which can't read H2 from Python.
 * <p>
 * {@code java @build/test-rig.args org.springframework.samples.petclinic.H2Tables <jdbc url> <user> [<password>]}
 * <p>
 * The output is one object, keyed on the table's name in lower case: {@code {"owners":
 * {"key": ["id"], "rows": [{"id": 1, "first_name": "George", ...}]}}}. Column names are
 * in lower case and dates are ISO strings, as dbtext writes them for MariaDB.
 * {@code "key"} is the primary key, or every column for a table that has none.
 */
public class H2Tables {

	public static void main(String[] args) throws SQLException {
		String password = args.length > 2 ? args[2] : "";
		try (Connection connection = DriverManager.getConnection(args[0], args[1], password)) {
			Map<String, Object> tables = new LinkedHashMap<>();
			for (String table : tableNames(connection)) {
				tables.put(table.toLowerCase(Locale.ROOT),
						Map.of("key", primaryKey(connection, table), "rows", rows(connection, table)));
			}
			System.out.println(JsonMapper.builder().build().writeValueAsString(tables));
		}
	}

	private static List<String> tableNames(Connection connection) throws SQLException {
		List<String> names = new ArrayList<>();
		try (ResultSet tables = connection.getMetaData().getTables(null, "PUBLIC", "%", new String[] { "TABLE" })) {
			while (tables.next()) {
				names.add(tables.getString("TABLE_NAME"));
			}
		}
		names.sort(null);
		return names;
	}

	private static List<String> primaryKey(Connection connection, String table) throws SQLException {
		DatabaseMetaData metaData = connection.getMetaData();
		List<String> key = new ArrayList<>();
		try (ResultSet columns = metaData.getPrimaryKeys(null, "PUBLIC", table)) {
			while (columns.next()) {
				key.add(columns.getString("COLUMN_NAME").toLowerCase(Locale.ROOT));
			}
		}
		if (key.isEmpty()) {
			// As for vet_specialties on MariaDB: a row is matched on all its columns
			try (ResultSet columns = metaData.getColumns(null, "PUBLIC", table, "%")) {
				while (columns.next()) {
					key.add(columns.getString("COLUMN_NAME").toLowerCase(Locale.ROOT));
				}
			}
		}
		return key;
	}

	private static List<Map<String, Object>> rows(Connection connection, String table) throws SQLException {
		List<Map<String, Object>> rows = new ArrayList<>();
		try (Statement statement = connection.createStatement();
				ResultSet resultSet = statement.executeQuery("SELECT * FROM \"" + table + "\"")) {
			ResultSetMetaData columns = resultSet.getMetaData();
			while (resultSet.next()) {
				Map<String, Object> row = new LinkedHashMap<>();
				for (int c = 1; c <= columns.getColumnCount(); c++) {
					row.put(columns.getColumnLabel(c).toLowerCase(Locale.ROOT), jsonValue(resultSet.getObject(c)));
				}
				rows.add(row);
			}
		}
		return rows;
	}

	private static Object jsonValue(Object value) {
		if (value == null || value instanceof Number || value instanceof Boolean || value instanceof String) {
			return value;
		}
		if (value instanceof java.sql.Date date) {
			return date.toLocalDate().toString();
		}
		if (value instanceof java.sql.Timestamp timestamp) {
			return timestamp.toLocalDateTime().toString();
		}
		// java.time values, whose toString() is ISO already
		return value.toString();
	}

}
