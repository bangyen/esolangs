"""Two-counter machines in Kiss: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial

import pytest

from esolangs.languages.kiss.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
)
from tests.support.lambda_machine import Term, chained, combinators, lower, spell
from tests.support.two_stacks import check_stacks, extra_steps, long_steps


def compile_machine(
    machine: Machine,
    start: tuple[int, int],
    *,
    fix: Callable[[Term], Term] | None = chained,
) -> str:
    """Return the program: ``K x`` prints 0 and runs ``x``, ``S x`` prints 1."""
    names = {"K": "K", "S": "S", "I": "(SKK)", "0": "K", "1": "S"}
    term = lower(machine, start, "K", lambda digit, go: [digit, go], fix=fix)
    return spell(
        combinators(term), names, lambda f, x: f"{f}({x})" if len(x) > 1 else f + x
    )


_run = native_runner(run)


@pytest.mark.medium
def test_compiled_machines_agree_at_a_constant_cost() -> None:
    check_compiler(compile_machine, _run)
    check_stacks(compile_machine, _run)
    # A step costs the same on a higher stack, and later in a run.
    first, second = extra_steps(compile_machine, "Kiss")
    assert second <= 2 * first
    assert (first, second) == (1201, 2397)  # docs/proofs/efficiency.md
    earlier, later = long_steps(compile_machine, "Kiss")
    assert later < 1.01 * earlier
    # The control: a table given to itself.
    table = partial(compile_machine, fix=None)
    earlier, later = long_steps(table, "Kiss")
    assert later > 1.05 * earlier
