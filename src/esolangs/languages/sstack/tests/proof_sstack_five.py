"""Close the five-input size bound with the admitted single-label form."""

from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

import esolangs
from esolangs.generation.shared_block import repeated_block
from esolangs.languages.sstack.generator import _sstack_tree, sstack
from esolangs.languages.sstack.tests.resource_witnesses import FIVE_INPUT_SIZE_WITNESS
from tests.support.evaluation import _evaluate

BAND = "by-hand"
COST = 6.0


def main() -> int:
    """Prune by the first two admitted forms, then price every survivor."""
    source = Path(__file__).with_suffix(".c")
    with TemporaryDirectory() as scratch:
        probe = Path(scratch) / "candidates"
        run(["cc", "-std=c11", "-O3", str(source), "-o", str(probe)], check=True)
        output = run([str(probe)], check=True, capture_output=True, text=True).stdout

    # A k-input tree path costs at most 6k+1 commands. Dispatch adds
    # at most five commands to such a path, plus the two-command prologue.
    # The single-label form therefore meets the generator's n=5 cap of 38.
    peak = 0
    reached_witness = False
    survivors = output.splitlines()
    # One representative of each price pair checks the independent filter.
    observed_prices: set[tuple[int, int]] = set()
    for line in survivors:
        word, plain, deferred = map(int, line.split())
        table = f"{word:032b}"
        prices = (plain, deferred)
        if prices not in observed_prices:
            observed_prices.add(prices)
            assert len(_sstack_tree(table)[0]) == plain
            block = repeated_block(table)
            if block is None:
                assert deferred == plain
            else:
                candidate, commands = _sstack_tree(table, block)
                assert len(candidate) == deferred
                assert commands <= 38
        peak = max(peak, len(sstack(table)))
        reached_witness |= table == FIVE_INPUT_SIZE_WITNESS

    assert reached_witness
    program = esolangs.generate("SStack", FIVE_INPUT_SIZE_WITNESS)
    assert len(program.source) == peak == 570
    assert (
        _evaluate("SStack", program, inputs=5, max_rows=32) == FIVE_INPUT_SIZE_WITNESS
    )
    print(f"{len(survivors):,} surviving tables, maximum {peak} characters")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
