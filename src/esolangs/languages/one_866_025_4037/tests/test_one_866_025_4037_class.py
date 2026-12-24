"""Two-counter machines in 1-866-025-4037: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial

import pytest

from esolangs.languages.one_866_025_4037.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
)
from tests.support.lambda_machine import Term, apply, combinators, lower, spell
from tests.support.two_stacks import check_stacks, extra_steps, long_steps

#: The page's B, C, I, K and W.
_B, _C, _I, _K, _W = "``rqr", "``rrr", "`kk", "``rkr", "``r``qr`o`kkr"
#: ``S = B (B W) (B B C)``.
_S = f"``{_B}`{_B}{_W}``{_B}{_B}{_C}"


def _chained(step: Term) -> Term:
    """Return ``chained(step)`` in the language's own combinators.

    ``S`` spelled with them would wrap ``y`` anew for each step of a round.  Here
    ``O (R step Q) y`` is ``y (Q y step)``, and ``Q y step w`` is ``step (y w)``.
    """
    longer = ["O", apply("R", step, "Q")]
    return [longer, apply("Q", longer, step)]


def compile_machine(
    machine: Machine,
    start: tuple[int, int],
    *,
    fix: Callable[[Term], Term] | None = _chained,
) -> str:
    """Return the program: a digit prints itself and returns its argument."""
    names = {"K": _K, "S": _S, "I": _I, "0": "0", "1": "1"}
    names |= {"O": "o", "Q": "q", "R": "r"}
    term = lower(machine, start, "I", lambda digit, go: [digit, go], fix=fix)
    return spell(combinators(term), names, lambda f, x: f"`{f}{x}")


_run = native_runner(run)


@pytest.mark.medium
def test_compiled_machines_agree_at_a_constant_cost() -> None:
    check_compiler(compile_machine, _run, count=100)
    check_stacks(compile_machine, _run)
    # A step costs the same on a higher stack, and later in a run.
    first, second = extra_steps(compile_machine, "1-866-025-4037")
    assert second == 2 * first
    earlier, later = long_steps(compile_machine, "1-866-025-4037")
    assert later < 1.01 * earlier
    # The control: a table given to itself.
    table = partial(compile_machine, fix=None)
    earlier, later = long_steps(table, "1-866-025-4037")
    assert later > 1.05 * earlier
