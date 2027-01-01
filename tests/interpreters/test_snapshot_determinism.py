"""One program, run twice in one process, snapshots the same both times.

The cycle detector and the workspace ledger trust that equal states give
equal snapshots.  A snapshot built from ``id()`` breaks that quietly: Forbin
numbered scopes by their locals' ids, a binding freed the old mapping, and a
recycled id handed its serial to a new one, so 11 of 5,197 programs gave two
snapshot sequences.  Only the trace diff's large random corpus reached those
programs; samples and small tables did not, so this runs it, weekly.
"""

import pytest

import esolangs
from esolangs.registry import LANGUAGES
from esolangs.vm import make_vm
from tests.support.samples import SAMPLES
from tests.tooling.script_support import REPO_ROOT, load

tracediff = load(REPO_ROOT / "scripts" / "tracediff.py")

#: Steps traced per program, as the trace diff does.
_LIMIT = tracediff.LIMIT


def _programs(name: str) -> list[tuple[object, str]]:
    """The trace diff's corpus, plus the suite sample (a raster one included)."""
    return [SAMPLES[name], *tracediff.corpus(name)]


def _snapshots(name: str, program: object, stdin: str) -> tuple[list[object], int]:
    """The run's snapshots and the error it ended on, and how many snapshots."""
    # The corpus holds programs that do not load, and runs that end on the
    # language's own error: either is part of what is compared.  Any other
    # exception (a crash in make_vm, snapshot or step) fails the test.
    out: list[object] = []
    try:
        vm = make_vm(name, program, stdin=stdin)  # type: ignore[arg-type]
        for _ in range(_LIMIT):
            out.append(vm.snapshot())
            if vm.halted:
                break
            vm.step()
    except esolangs.EsolangError as error:
        taken = len(out)
        out.append((type(error).__name__, str(error)))
        return out, taken
    return out, len(out)


@pytest.mark.slow
@pytest.mark.weekly
@pytest.mark.cost_evidence("Forbin's id()-keyed scope serials (cf5c8d203)")
@pytest.mark.parametrize("name", sorted(LANGUAGES))
def test_a_program_snapshots_the_same_on_a_second_run(name: str) -> None:
    held = []
    differ = []
    stepped = 0
    for program, stdin in _programs(name):
        first, taken = _snapshots(name, program, stdin)
        stepped += taken > 0
        # Keep garbage alive between runs, so the allocator hands out
        # different addresses the second time.
        held.append([object() for _ in range(64)])
        if _snapshots(name, program, stdin)[0] != first:
            differ.append(program)
    assert not differ, f"{len(differ)} programs differ, e.g. {differ[0]!r:.200}"
    # The suite sample always loads, so at least one run took snapshots.
    assert stepped
