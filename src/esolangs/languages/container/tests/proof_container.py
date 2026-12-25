"""Machine checks backing the Container wide-table proof."""

from __future__ import annotations

import random
import re
import sys
from collections import Counter
from pathlib import Path

# Run as a script (not under pytest), the repo root is not on the path.
sys.path.insert(0, str(Path(__file__).resolve().parents[5]))

from esolangs import encode_inputs
from esolangs.languages.container.generator import _threshold_program, input_weights
from esolangs.languages.container.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO

#: Cost band; see ``__main__.py``. L1 enumerates every row of twelve arities
#: and L4 executes every row of six wide tables; 3.1s measured.  Weakening a
#: proof to fit a gate is the wrong trade.
BAND = "by-hand"
COST = 4.0

_ASCII_ZERO = 48
_STEP = re.compile(r"([+-]?\d+) (\w+)>=(\d+)")
_WEIGHT = re.compile(r"\+?(\d+) (\w+)>=(\w+)")


def container_threshold(table: str) -> str:
    """The plain threshold sum, each input at its own weight."""
    n = len(table).bit_length() - 1
    return _threshold_program(n, *input_weights(table, n))


def parse(program: str) -> tuple[int, list[int], list[tuple[int, int]]]:
    """Return ``(base, weights, steps)`` read out of the *emitted* program."""
    lines = program.splitlines()
    out_at = next(i for i, line in enumerate(lines) if line.startswith("OUT="))
    print_at = lines.index("PRINT:")
    count_at = max(i for i in range(out_at) if lines[i].endswith(":"))
    base = int(lines[out_at][len("OUT=") : -1]) - _ASCII_ZERO
    by_latch = {}
    for line in lines[count_at + 1 : out_at]:
        match = _WEIGHT.fullmatch(line)
        assert match, f"not a weight line: {line!r}"
        by_latch[match[2]] = int(match[1])
    # A latch's input is the one its window opens on; an ignored one has none.
    inputs = {}
    for i, line in enumerate(lines[:count_at]):
        if " IN>=" in line:
            opens = lines.index(f"{line.split('>=')[1]}=65:") + 1
            tick = re.fullmatch(r"-16 T>=(\d+)", lines[opens])
            assert tick, f"not a window's opening: {lines[opens]!r}"
            inputs[lines[i - 1][:-1]] = int(tick[1]) // 2
    assert set(by_latch) == set(inputs)
    printing = int(lines[print_at + 1].removeprefix("1 T>="))
    weights = [0] * ((printing - 1) // 2)
    for latch, weight in by_latch.items():
        weights[inputs[latch]] = weight
    steps = []
    for line in lines[out_at + 1 : print_at]:
        match = _STEP.fullmatch(line)
        assert match, f"not a step line: {line!r}"
        steps.append((int(match[3]), int(match[1])))
    return base, weights, steps


def row_of(index: int, weights: list[int], n: int) -> int:
    """The counter value the table's row ``index`` drives the program to."""
    bits = format(index, f"0{n}b")
    return sum(w for w, b in zip(weights, bits, strict=True) if b == "1")


def tables(n: int, count: int, seed: int) -> list[str]:
    """Structured corners plus random dense tables of arity ``n``."""
    size = 1 << n
    rng = random.Random(seed)
    out = ["0" * size, "1" * size, "1" + "0" * (size - 1), "0" * (size - 1) + "1"]
    out.append("01" * (size // 2))  # every row a step under the plain order
    while len(out) < count:
        out.append("".join(rng.choice("01") for _ in range(size)))
    return out


def check_l1(max_n: int = 12, per_arity: int = 40) -> list[str]:
    """L1: the prefix sum of the emitted steps is the table, at every row."""
    lines = []
    for n in range(1, max_n + 1):
        checked = 0
        for table in tables(n, per_arity, seed=11 + n):
            base, weights, steps = parse(container_threshold(table))
            assert base in (0, 1), f"n={n}: base {base} is not a bit"
            # The prefix sum is accumulated once over the counter's range,
            # not re-summed per row: the per-row form is quadratic in the
            # table and pushed this lemma past ten minutes at n=12.
            summed = [0] * (1 << n)
            summed[0] = base
            for step_row, delta in steps:
                summed[step_row] += delta
            for value in range(1, 1 << n):
                summed[value] += summed[value - 1]
            for index, bit in enumerate(table):
                value = summed[row_of(index, weights, n)]
                assert value == int(bit), (
                    f"n={n} row {index}: prefix sum {value} but table says {bit}"
                )
            checked += len(steps)
        lines.append(
            f"  n={n:2d}: {per_arity:3d} tables, every one of {1 << n:5d} rows "
            f"summed; {checked} step lines total"
        )
    return lines


def check_l2(max_n: int = 12) -> list[str]:
    """L2: essential weights are bijective; ignored bits repeat rows evenly."""
    lines = []
    for n in range(1, max_n + 1):
        seen = set()
        for table in tables(n, 6, seed=3 + n):
            _base, weights, _steps = parse(container_threshold(table))
            assert len(weights) == n
            active = [weight for weight in weights if weight]
            assert sorted(active) == [1 << k for k in range(len(active))], (
                f"n={n}: active weights {active} are not the powers of two"
            )
            counters = Counter(row_of(index, weights, n) for index in range(1 << n))
            assert set(counters) == set(range(1 << len(active)))
            assert set(counters.values()) == {1 << (n - len(active))}
            seen.add(tuple(weights))
        lines.append(f"  n={n:2d}: all {1 << n:5d} rows mapped, {len(seen)} order(s)")
    return lines


def check_l3(max_n: int = 12) -> list[str]:
    """L3: the scaling families have the shape L1 and L2 assume."""
    lines = []
    for n in range(1, max_n + 1):
        table = tables(n, 6, seed=4 + n)[-1]
        emitted = container_threshold(table).splitlines()
        _base, weights, steps = parse("\n".join(emitted))
        windows = sum(1 for line in emitted if line.endswith("=65:"))
        latches = sum(1 for line in emitted if " IN>=" in line)
        active = sum(map(bool, weights))
        assert windows == active, f"n={n}: {windows} windows for {active} inputs"
        assert latches == active, f"n={n}: {latches} latches for {active} inputs"
        assert len(weights) == n, f"n={n}: {len(weights)} weight lines"
        assert f"-1 T>={2 * n - 1}" in emitted, f"n={n}: the gate never dips"
        # The reader's rules sum to +1 after the last read, so it stays on.
        reader = emitted[emitted.index(":") + 1 : emitted.index("IN=50:")]
        ticks = [rule.split(" T>=") for rule in reader]
        assert sum(int(delta) for delta, _ in ticks) == 1, f"n={n}: reader ends off"
        assert int(ticks[-1][1] or 0) == 2 * n - 2, f"n={n}: an n+1th read"
        assert f"1 T>={2 * n + 1}" in emitted, f"n={n}: PRINT fires at the wrong tick"
        assert len(steps) <= 1 << n, f"n={n}: more steps than rows"
        lines.append(
            f"  n={n:2d}: {windows} windows, {latches} latches, {len(weights)} "
            f"weights, gate dips at {2 * n}, {len(steps)} steps"
        )
    return lines


def check_l4(arities: tuple[int, ...] = (7, 8, 9)) -> list[str]:
    """L4: every row of a dense wide table runs, under a hard tick budget."""
    lines = []
    for n in arities:
        budget = 2 * n + 2
        for table in tables(n, 6, seed=7 + n)[-2:]:
            program = container_threshold(table)
            worst = 0
            for index in range(1 << n):
                bits = format(index, f"0{n}b")
                stream = ScriptedIO(
                    encode_inputs(
                        "Container", [int(bit) for bit in bits], truth_table=table
                    )
                )
                machine = _Machine(program.splitlines(), stream)
                ticks = 0
                while not machine.halted:
                    assert ticks < budget, f"n={n}: still running after {budget} ticks"
                    machine.step()
                    ticks += 1
                assert stream.reads == n
                worst = max(worst, ticks)
                assert stream.getvalue() == table[index], (
                    f"n={n} row {index}: printed {stream.getvalue()!r}"
                )
            lines.append(
                f"  n={n:2d}: all {1 << n:5d} rows executed, {worst} ticks each, "
                f"{len(program)} characters"
            )
    return lines


def main() -> int:
    """Run every lemma and report."""
    print("L1  the prefix sum of the emitted steps is the table (all n, all rows)")
    print("\n".join(check_l1()))
    print("\nL2  essential weights are bijective; ignored inputs repeat rows evenly")
    print("\n".join(check_l2()))
    print("\nL3  the scaling families have the shape L1 and L2 assume")
    print("\n".join(check_l3()))
    print("\nL4  every row of a dense wide table executes inside 2n+2 ticks")
    print("\n".join(check_l4()))
    print("\nall lemma checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
