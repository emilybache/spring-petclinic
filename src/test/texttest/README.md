# TextTest demonstration suites

Approval tests for PetClinic with [TextTest](https://texttest.org). TextTest runs a program, saves
everything it printed (and any files it wrote), and compares that with results a person has read
and approved. The approved files in each test folder are the assertions.

The plan for these suites is in [docs/texttest_demo_plan.md](../../../docs/texttest_demo_plan.md).

| Suite | App | Shows |
|---|---|---|
| [`pets`](pets) | `pets` | A Java test rig for library code: the "Add New Pet" form rules, without starting Spring |

## Running

You need TextTest (`texttestc` on the PATH) and a JDK 17 or newer.

```
./gradlew texttest
```

compiles the application and the test rigs, then runs every suite in the console. A failing test
fails the build. Gradle's JDK runs the tests.

To look at differences and approve them, build first, then open the TextTest GUI:

```
./gradlew testRig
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
