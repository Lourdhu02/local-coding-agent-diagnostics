# unit

Fast tests with no network, no agent and no model server ([TESTING.md](../../docs/TESTING.md#unit-tests)).

Will hold one folder per module in [src/local_agent_doctor/](../../src/local_agent_doctor/README.md): event stream parsing per agent, server response parsing, probe findings, failure classification rules, store reads and writes, result file export and import (including secret removal), and report formatting.

Rules: no test here may open a socket or start a process other than the Python interpreter.
