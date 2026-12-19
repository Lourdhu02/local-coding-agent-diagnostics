# runner

Implements the run loop in [functional-spec.md](../../../docs/specs/functional-spec.md) and step 5 of [ARCHITECTURE.md](../../../docs/ARCHITECTURE.md#how-a-run-flows).

Will hold: the loop over agent x task x repeat, time and turn limits, interruption handling that stores partial results as `incomplete`, and the hand-off to scoring and diagnosis.

Rules:

- Whether this module wraps Harbor or runs agents itself is decided in milestone 1 ([ADR 0010](../../../docs/adr/0010-evaluate-harbor-as-runner.md)).
- The runner never runs an agent in the user's own repository.
