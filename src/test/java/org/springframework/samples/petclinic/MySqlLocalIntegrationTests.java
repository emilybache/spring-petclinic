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

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.DisabledInNativeImage;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.SpringBootTest.WebEnvironment;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.samples.petclinic.vet.VetRepository;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.context.aot.DisabledInAotMode;
import org.springframework.web.client.RestClient;

/**
 * Runs the same checks as {@link MySqlIntegrationTests} against an already running MySQL
 * or MariaDB server instead of a Testcontainers one, for machines without Docker. Enabled
 * only when the {@code MYSQL_URL} environment variable is set; the mysql properties also
 * read {@code MYSQL_USER} and {@code MYSQL_PASS}. Create the database and user first with
 * {@code src/main/resources/db/mysql/user.sql}. For MariaDB use a {@code jdbc:mariadb://}
 * URL, such as {@code jdbc:mariadb://localhost/petclinic}: the MySQL driver does not work
 * with MariaDB.
 * <p>
 * The properties file is loaded directly rather than by activating the "mysql" profile,
 * because that profile also enables the Testcontainers bean in
 * {@link MysqlTestApplication}, which needs Docker.
 */
@SpringBootTest(webEnvironment = WebEnvironment.RANDOM_PORT)
@TestPropertySource(locations = "classpath:application-mysql.properties")
@EnabledIfEnvironmentVariable(named = "MYSQL_URL", matches = ".+")
@DisabledInNativeImage
@DisabledInAotMode
class MySqlLocalIntegrationTests {

	@LocalServerPort
	int port;

	@Autowired
	private VetRepository vets;

	@Test
	void findAll() {
		vets.findAll();
		vets.findAll(); // served from cache
	}

	@Test
	void ownerDetails() {
		RestClient restClient = RestClient.builder().baseUrl("http://localhost:" + port).build();
		ResponseEntity<String> result = restClient.get().uri("/owners/1").retrieve().toEntity(String.class);
		assertThat(result.getStatusCode()).isEqualTo(HttpStatus.OK);
	}

}
