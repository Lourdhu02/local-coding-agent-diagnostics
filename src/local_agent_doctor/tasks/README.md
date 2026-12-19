# tasks (module)

Implements loading and validation for the task definitions in the top-level [tasks/](../../../tasks/README.md) folder, as specified in [task-suite.md](../../../docs/specs/task-suite.md).

Will hold: the task definition reader, validation (fixture present, no agent config in the fixture, checker present, limits set), and the suite version.

Rules: task data lives in the top-level `tasks/` folder, not here. This module holds only the code that reads it.
