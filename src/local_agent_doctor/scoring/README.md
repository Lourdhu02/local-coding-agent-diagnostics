# scoring

Implements pass and fail in [METHODOLOGY.md](../../../docs/METHODOLOGY.md#pass-and-fail) and runs each task's checker from [task-suite.md](../../../docs/specs/task-suite.md).

Will hold: the checker runner, shared checker helpers (file equality apart from one line, JSON validity, event log queries), and the outcome values `pass`, `fail`, `error`, `not-supported`.

Rules: checkers are deterministic; no model judges a task.
