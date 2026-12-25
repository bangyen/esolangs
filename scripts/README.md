# Development command reference

<a id="scripts"></a>

Run recipes from the repository root with Just 1.37 or later. See the
[contributor guide](../docs/CONTRIBUTING.md) for the development workflow.

## Setup and help

| Command | Purpose |
| --- | --- |
| `just install-dev` | Install development dependencies and enable repository Git hooks |
| `just help` | Show the contributor workflow and list recipes |
| `just --list` | List recipes by group |
| `just --completions SHELL` | Print completions for a shell such as bash, fish, or zsh |

Without Just, set up the environment and hooks directly.

```sh
uv sync --group dev
git config core.hooksPath .githooks
```

Run Python tools through `uv run` or activate `.venv`. Most scripts offer
`--help`.

## Verification

| Command | Purpose |
| --- | --- |
| `just test` | Run branch-scoped pre-commit checks, mypy, and pytest |
| `just test-quick` | Run branch-scoped pre-commit checks and fast tests |
| `just test-mid` | Run fast and medium tests |
| `just test-full` | Run whole-tree checks, including slow tests |
| `just test-py` | Run pytest only, including slow tests |
| `just test-one NODE...` | Run named tests serially, regardless of band |
| `just test-costs` | Check the 1 s fast and 5 s medium cost bands serially without coverage |

`just test` invokes `uv run python scripts/verify/gate.py`. Pass `--list` to
list the steps, including CI-only checks, or `--only "<step>"` to select a
step. Pass `--quiet` to suppress successful step output. Individual gate
checks live under `checks/`.

## Language development

| Command | Purpose |
| --- | --- |
| `just new-language NAME --category CATEGORY` | Create language stubs. Run `just new-language --help` for categories |
| `just check-language NAME` | Report missing integration, run targeted checks, and list regenerated files |
| `just bounds NAME` | Print measured resource bounds and witnesses by arity |
| `just finish-language NAME` | Regenerate examples, docs, and size baselines, then run the full gate and CI-only checks |
| `just docs` | Refresh size anchors and generated documentation sections |
| `just examples [SET]` | Regenerate committed examples, optionally for one set |

The language commands invoke `scripts/new_language.py` subcommands
`start`, `check`, `bounds`, and `finish`, respectively. Documentation
and example generation use `scripts/docs/generate.py`.

## Generator and interpreter evidence

| Command | Purpose |
| --- | --- |
| `just benchmark LANGUAGE TABLE` | Measure emitted size, commands, and answers for one generated program. Use `--json` for the full report |
| `just sizes` | Check emitted sizes and step counts against the committed baselines using `checks/check_generator_sizes.py` |
| `just proofs` | Run the ledger tests and deep proofs |
| `just tracediff LANGUAGE` | Compare interpreter step traces against another revision |
| `just gendiff LANGUAGE` | Compare emitted programs against another revision |
| `just plain-audit LANGUAGE...` | Price each optimization in the package's `tests/plain.py` on the 12 benchmark tables, and check that none is unlisted |

Both diff commands default to `main`. Use `--mutant FILE` for a positive
control and `--speed` to check for regressions. The scripts are
`scripts/benchmark.py`, `scripts/tracediff.py`, and `scripts/gendiff.py`.

## Maintenance and CI

| Command | Purpose |
| --- | --- |
| `just deadcode [LANGUAGE...]` | List generator code the tests do not reach. Supply language names to narrow the scan |
| `just mutants PACKAGES --out FILE` | Run seeded generator mutations against their tests and record survivors |
| `just refresh-ci-timings RUN_DIR...` | Merge CI timing artifacts, one run per directory |

`scripts/deadcode.py` and `scripts/mutants.py` compare results against
`scripts/baselines/`. Use `just deadcode --update` to rewrite the dead-code
baseline. Weekly CI retains raw generator timings for manual comparison.

In CI, `scripts/ci/shard.py` shards tests and merges timing artifacts.
`scripts/ci/platforms_here.py` runs CI's platform jobs on this machine.
`scripts/ci/release.py` normalizes and smoke-tests a release and prints
its notes.
