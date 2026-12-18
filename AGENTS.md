# Notes for agents

## TextTest approval tests (`src/test/texttest`)

- Run them with Gradle, not `texttestc` directly: `./gradlew texttestAll` runs every suite on
  both databases (H2 and MariaDB); `./gradlew texttest` and `./gradlew texttestMariadb` run the
  two halves. Select tests with `-PtexttestArgs="-a gui -t ^add_owner$"`. The tasks build first,
  keep every sandbox (`-keeptmp`) in `build/texttest-tmp/<run>/`, give TextTest an empty stdin,
  and fail when no tests ran. Read a failure from the kept sandbox; don't rerun it to find out
  what happened.
- Don't approve results or commit them: the user does both. Show the differences, and list any
  result files that aren't committed yet (`git status`, which also shows untracked new results).
- How the suites work, and how to view and approve differences: `src/test/texttest/README.md`.
