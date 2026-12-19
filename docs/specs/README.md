# Specifications

**Status: Draft, v0.1.** Nothing here is built. These specs turn [PLAN.md](../../PLAN.md) and the evidence in [docs/research/](../research/README.md) into something a contributor can build and review against. Each folder under [src/](../../src/README.md) names the spec it implements.

| Spec | What it fixes |
|---|---|
| [functional-spec.md](functional-spec.md) | User stories, scope for v0.1 and non-goals |
| [task-suite.md](task-suite.md) | The 20 tasks: goal, starting files, pass condition, failures each one detects |
| [cli.md](cli.md) | Commands, options, exit codes and outputs |
| [results-format.md](results-format.md) | Run record fields, result file, SQLite tables and the public table schema |
| [adapters.md](adapters.md) | What every agent adapter and server adapter must do |

## Rules for these specs

- Prose and tables only. The specs do not contain code.
- A change to a spec is made in a pull request that also updates any folder README that points to it.
- When the code exists, a spec that disagrees with the code is a bug in one of them; the pull request that finds it says which.
- Status moves from Draft to Accepted when v0.1.0 ships. After that, changes to [cli.md](cli.md) and [results-format.md](results-format.md) follow the public contract rules in [RELEASES.md](../RELEASES.md#versioning).
