# Test strategy

What kinds of tests PetClinic has, what each kind is for, and which kind covers what. When you
add a test, use this to decide where it goes, and update the coverage section.

All tests are in `src/test`: JUnit tests in `src/test/java/org/springframework/samples/petclinic`
(the class names below are relative to it), and TextTest approval tests in `src/test/texttest`.

## Kinds of tests

| Kind | What it's for | Classes | Needs |
|---|---|---|---|
| **Unit tests** | One class or rule, with no Spring context | `owner/PetValidatorTests`, `owner/PetTypeFormatterTests`, `owner/OwnerTests`, `model/ValidatorTests`, `vet/VetTests`, `system/CrashControllerTests` | nothing |
| **Resource checks** | Every page text is translated, and every language has the same message keys | `system/I18nPropertiesSyncTest` | nothing |
| **Controller tests** | One controller through Spring MVC (`@WebMvcTest`, MockMvc): request binding, validation, which page comes next. Repositories are mocked | `owner/OwnerControllerTests`, `owner/PetControllerTests`, `owner/VisitControllerTests`, `vet/VetControllerTests`, `system/WelcomeControllerTests` | nothing |
| **Repository tests** | Queries and saving through the JPA repositories (`@DataJpaTest`) | `service/ClinicServiceTests` | nothing (H2 in memory) |
| **Application tests** | The whole application started on a random port, on H2 (`@SpringBootTest`) | `PetClinicIntegrationTests`, `PetClinicConcurrencyTests`, `system/CrashControllerIntegrationTests` | nothing |
| **Database tests** | The application on MySQL or Postgres instead of H2 | `MySqlIntegrationTests` (Testcontainers), `PostgresIntegrationTests` (Docker Compose), `MySqlLocalIntegrationTests` (a server that's already running) | Docker, or for the last one a MySQL/MariaDB server and `MYSQL_URL`. Without them they're skipped |
| **Approval tests** | A whole user action, where all of the outcome matters: every error, the messages a user sees, what gets saved. TextTest compares the full printout with one a person approved | `src/test/texttest/pets` (a Java rig, no Spring); `src/test/texttest/web` (the running application, over HTTP, on H2, or on MariaDB with `-v mariadb`); `src/test/texttest/gui` (the running application in a browser) | TextTest (`texttestc` on the PATH); for `web` and `gui` also uv; for `gui` Microsoft Edge; for `-v mariadb` a MariaDB server and a MySQL ODBC driver |

## Choosing a kind

- **A single rule with one clear outcome** ("a 31-character name is too long") is a unit test, or a
  controller test when the rule is in a controller. It's quick to write, quick to run, and says
  exactly which rule broke.
- **A whole action whose result has several parts** ("submit an empty form") is an approval test.
  The printout shows everything that happened, including results nobody thought to assert, such as
  a second error on the same field.
- **Don't test one scenario both ways.** Pick the kind that fits, and list it below.
- **Behaviour that depends on the database engine** goes in the database tests, which can't run
  everywhere. Keep everything else runnable on H2 with no setup.

## Coverage by feature

### Adding a pet

The rules are in `PetValidator` (name, type and birth date required; name at most 30 characters)
and in `PetController.processCreationForm` (no duplicate name for the owner, no birth date in the
future).

| Scenario | Tested by |
|---|---|
| a valid pet is saved, and the owner's page shows "New Pet has been Added" | `owner/PetControllerTests.processCreationFormSuccess`; approval test `pets/add_pet` (also shows the saved pets) |
| a name of exactly 30 characters is allowed | `owner/PetValidatorTests.validateWithMaxLengthPetName` |
| a name of 31 characters is too long | `owner/PetValidatorTests.validateWithLongPetName` |
| a blank name counts as missing | `owner/PetControllerTests.processCreationFormWithBlankName`, `owner/PetValidatorTests.validateWithInvalidPetName` |
| a name the owner already uses | `owner/PetControllerTests.processCreationFormWithDuplicateName` |
| the same name in other case | `owner/PetControllerTests.processCreationFormWithDuplicateNameInOtherCase` |
| a name used by the owner's second pet, not the first | approval test `pets/name_used_by_second_pet` |
| the database refuses a duplicate name | `owner/PetControllerTests.processCreationFormWithDataIntegrityViolation` (mocked); `PetClinicConcurrencyTests` (two requests at once, on H2) |
| missing type | `owner/PetControllerTests.processCreationFormWithMissingPetType`, `owner/PetValidatorTests.validateWithInvalidPetType` |
| missing birth date | `owner/PetValidatorTests.validateWithInvalidBirthDate` |
| a birth date in the future | `owner/PetControllerTests.processCreationFormWithInvalidBirthDate` |
| an impossible birth date (2020-02-30) | approval test `pets/birth_date_not_a_date` |
| a type that isn't in the list | approval test `pets/unknown_type`; the conversion alone in `owner/PetTypeFormatterTests.shouldThrowParseException` |
| nothing filled in | approval test `pets/empty_form` |

The approval tests show some behaviour worth knowing about:
- An impossible date, or an unknown type, gives two errors on the same field: the conversion
  error, then "is required" from `PetValidator`, because the field is still empty after the
  conversion failed.
- An unknown type's message is Spring's own conversion error, as no message is defined for it. In
  the browser the type is a drop-down list, so only a hand-made request can send one.

Not tested:
- **A birth date of today or tomorrow.** The controller compares with `LocalDate.now()`, the real
  clock, so a test near today would pass or fail depending on the day it runs. Testing the
  boundary needs the controller to take a `Clock` that a test can set: a change to production code.
- **Messages in languages other than English.** Only the English messages are printed by the
  approval tests; `system/I18nPropertiesSyncTest` checks that every language has every message.

Editing a pet (`processUpdateForm`) has the same rules, and is covered by the `processUpdateForm...`
tests in `owner/PetControllerTests` only.

### The web application over HTTP

The approval tests in `src/test/texttest/web` start the whole application (H2, the sample
data) and send it the requests a browser would. Each one checks the whole page the
application answers with. They overlap with the controller and application tests on purpose,
as a demonstration of TextTest; they don't replace them.

| Scenario | Tested by |
|---|---|
| the vets as JSON | approval test `web/vets_json` |
| finding owners by the start of a last name, with two matches | approval test `web/find_owners_by_last_name` |
| adding an owner, and the page shown afterwards with "New Owner Created" | approval test `web/add_owner` |
| an owner added can then be found (one match goes straight to the owner) | approval test `web/add_owner_then_find`, written by hand from the two tests above |
| an owner form with a blank first name and a short telephone number | approval test `web/add_owner_with_errors` |
| booking a visit | approval test `web/add_visit` |
| the error page for `/oups` | approval test `web/crash_page` |

The same tests also run on MariaDB (`-v mariadb`), each with a database of its own, and then
also check what each test saved: the rows it created, updated or deleted. The pages and answers
are the same as on H2, and the tests that only read must leave the database unchanged. That
makes them database tests too: they need a local MariaDB server (see "Running the tests").

The approval tests show some behaviour worth knowing about:
- The owners list ends each owner's link with a stray `</a></a>`: `owners/ownersList.html` closes
  a self-closing `<a .../>` again.
- When the owner form has errors, the controller sets "There was an error in creating the
  owner." as a flash message, but shows the form again instead of redirecting. Flash messages
  only survive a redirect, and only the owner's page displays one, so it's never shown.
- The error page has a paragraph for the exception's message, which stays empty: Spring Boot
  leaves the message out of error pages by default.
- The `mysql` profile doesn't start against a MariaDB server. The jar has only the MySQL
  driver (Connector/J), which asks for `information_schema.KEYWORDS.RESERVED`, a column only
  MySQL has, and Hibernate then can't work out the dialect. The approval tests name the dialect
  (`spring.jpa.database-platform`) to get past this. `MySqlLocalIntegrationTests` doesn't run
  into it because it uses the MariaDB driver, which is only on the test classpath.
- The sample data isn't the same on each database: in `db/mysql/data.sql` the pets' birth dates
  and the visits' dates differ from those in `db/h2/data.sql`. The MariaDB approval tests
  start from the H2 rows, so the pages match.

Not tested:
- **A visit on or before today.** As with pets' birth dates, the controller compares with the
  real clock, so `add_visit` books one in 2099.

### The application in a browser

The approval tests in `src/test/texttest/gui` use the application the way a person does, in
headless Edge: each test is a short use case, and each page it reaches is printed as text with
html2ascii. They check what the pages say, the links and buttons a user follows, and that the
browser shows no JavaScript errors. Like the `web` tests, they overlap with other tests on
purpose, as a demonstration.

| Scenario | Tested by |
|---|---|
| the welcome page | approval test `gui/welcome` |
| finding owners by last name, then opening one from the list | approval test `gui/find_owner` |
| adding a pet from the owner's page, with "New Pet has been Added" | approval test `gui/add_pet` |
| a pet name the owner already uses: the form again, with its values kept | approval test `gui/add_pet_name_taken` |
| booking a visit from the owner's page | approval test `gui/book_visit` |

The approval tests show some behaviour worth knowing about:
- The owner's page hides its success message after 3 seconds, so the tests save it as soon as
  it has loaded.

Not tested:
- **What's in a field, from the page printout.** html2ascii never prints a field's value, or
  which option a drop-down has. `add_pet_name_taken` prints them separately.
- **How the pages look**: layout, colours, what the stylesheet hides. The printouts show what a
  page says, not how it's drawn.
- **Other browsers**, and other window sizes (the tests use 1920x1080).

## Running the tests

| What | Command |
|---|---|
| All JUnit tests | `./gradlew test` (or `./mvnw test`) |
| The full build, with every check | `./gradlew build` (or `./mvnw verify`) |
| The MySQL test against a server that's already running, e.g. a local MariaDB | set `MYSQL_URL=jdbc:mariadb://localhost/petclinic`, then `./gradlew test`. Create the database and user first with `src/main/resources/db/mysql/user.sql` |
| The TextTest approval tests | `./gradlew texttest`; to view and approve differences, see `src/test/texttest/README.md` |
| The `gui` approval tests alone | `texttestc -d src/test/texttest -a gui -con`, after `./gradlew bootJar`. Needs Microsoft Edge |
| The `web` approval tests on MariaDB | `texttestc -d src/test/texttest -a web -v mariadb -con`, after `./gradlew bootJar`. Needs a local MariaDB server with a passwordless `root` and an empty `master` database, and a MySQL ODBC driver; see `src/test/texttest/README.md` |

## Known oddities

- `service/ClinicServiceTests` loads `application-postgres.properties`, but runs on the in-memory
  H2 database (its log shows `jdbc:h2:mem:...`), so it doesn't test Postgres.
- Without Docker, `MySqlIntegrationTests` and `PostgresIntegrationTests` are skipped, not failed, so
  a green build doesn't say they ran.
