"""Two-counter machines in SLOW ACV MAMMALIAN: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import random
from collections import defaultdict
from collections.abc import Callable

import pytest

from esolangs.languages.slow_acv_mammalian.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import run_program
from tests.support import middle_queues
from tests.support.counter_machine import Machine, check_endless, check_short

_ARRAYS = 23
#: The home array of counters a and b and of t, the blocks to skip.  A home is
#: followed by its counter, and that array plus 2 takes what must be forgotten.
#: The last two are for the lists, which have a home as well.
_HOMES = (0, 4, 8, 12, 16)
_TIME, _LISTS = 2, 3
#: The array that takes a 3 from a list, as counter a's takes a 2.  The pointer goes on
#: to the same array from both.
_THREES, _NEXT = 14, 4
#: The array whose cells after the first add up to an address.
_WHERE = 2
_USED = {_WHERE, 15, _THREES, *(home + k for home in _HOMES for k in (0, 1, 3))}


type Lists = tuple[list[int], list[int]]


class _Writer:
    """Emit commands while tracking the pointer and how often SEED has run.

    Every method starts and ends with x = 0 unless it says otherwise.
    """

    def __init__(self, sizes: dict[object, int], labels: dict[object, int]) -> None:
        self.out: list[str] = []
        self.seeds = self.at = 0
        #: First cells when the SEED count is a multiple of 256.
        self.first: dict[int, int] = defaultdict(int)
        self.total = self.count = 0  # of the address array, past its first cell
        self.sizes, self.labels = sizes, dict(labels)
        self.grew = False
        self.slot = 0

    def cell(self, array: int, seeds: int) -> int:
        return (self.first[array] + seeds * (array + 1)) % 256

    def seed_until(self, wanted: Callable[[int], bool]) -> None:
        extra = next(k for k in range(256) if wanted(self.seeds + k))
        self.out += ["SEED"] * extra
        self.seeds = (self.seeds + extra) % 256

    def set_first(self, array: int, value: int) -> None:
        self.seed_until(lambda k: self.cell(array, k) == value)

    def settle(self) -> None:
        self.seed_until(lambda k: k % 256 == 0)

    def go(self, target: int) -> None:
        here = self.at
        if here != target:
            away = (target - here) % _ARRAYS
            self.seed_until(lambda k: self.cell(here, k) % _ARRAYS == away)
            self.out.append("SPRINT")
            self.at = target

    def load(self, counter: int, value: int) -> None:
        """Arrive at a counter's array with x = 2 or 3, from its home's sum."""
        home = _HOMES[counter]
        self.go(home)
        self.set_first(home, value - 2)
        self.out += ["DIGEST", "SPRINT"]
        self.at = home + 1

    def add(self, counter: int, times: int = 1) -> None:
        for _ in range(times):
            self.load(counter, 2)
            self.out.append("EXCRETE")

    def take(self, counter: int) -> None:
        self.go(_HOMES[counter] + 1)
        self.out += ["CONSUME", "SPRINT", "EXCRETE"]
        self.at = _HOMES[counter] + 3

    def branch(self, counter: int) -> None:
        """Jump to the address if the counter is 0, else go on."""
        self.load(counter, 3)
        array, beyond = self.at, self.at + 2
        self.out += ["SPRINT", "EXCRETE"]

        def lands(k: int) -> int:
            return (beyond + self.cell(beyond, k)) % _ARRAYS

        away = (_WHERE - array) % _ARRAYS
        self.seed_until(
            lambda k: self.cell(array, k) % _ARRAYS == away and lands(k) not in _USED
        )
        other = lands(self.seeds)
        self.out.append("SPRINT")
        self.settle()
        self.out += ["DIGEST", "LEAPFROG"]
        self.at = other

    def mend(self, counter: int) -> None:
        """Undo what a branch on 0 pushed onto the counter's array."""
        self.go(_HOMES[counter] + 1)
        self.settle()
        self.out += ["CONSUME"] * 4 + ["EXCRETE"]
        self.add(counter, 2)

    def put(self, which: int, bit: int) -> None:
        """Add a bit to a list, as a 2 for a 1 and a 3 for a 0."""
        self.load(_LISTS + which, 3 - bit)
        self.out.append("EXCRETE")

    def get(self, which: int) -> None:
        """Take a list's middle item, and add 1 to counter a if it is a 2."""
        self.go(_HOMES[_LISTS + which] + 1)
        self.out += ["CONSUME", "SPRINT", "EXCRETE"]
        self.settle()
        self.out.append("SPRINT")
        self.at = _NEXT

    def lay(self, which: int, items: list[int]) -> None:
        """Make a list, whose items 2 and 3 say where to go with a 2 and a 3."""
        # A 3, as the array's first cell is always even.
        self.put(which, 0)
        self.go(array := _HOMES[_LISTS + which] + 1)
        total = 3
        for target in (_HOMES[0] + 1, _THREES):
            away = (target - array) % _ARRAYS
            self.seed_until(
                lambda k: (self.cell(array, k) + total) % 255 == away  # noqa: B023
            )
            self.out += ["DIGEST", "EXCRETE"]
            total += away
        for bit in items[4:]:
            self.put(which, bit)

    def _push(self, value: int) -> None:
        """Push ``value`` onto the address array, by its own sum."""
        self.seed_until(lambda k: (self.cell(_WHERE, k) + self.total) % 255 == value)
        self.out += ["DIGEST", "EXCRETE"]
        self.total += value
        self.count += 1

    def aim(self, label: object, *, level: bool = False) -> None:
        """Raise the address to ``label``'s, in a length that ignores its value.

        ``level`` also makes the number of cells the same on every way there.
        """
        self.go(_WHERE)
        self.slot += 1
        size = self.sizes.setdefault(self.slot, 0)
        begin, seeds = len(self.out), self.seeds
        need = self.labels.get(label, 0) - self.total - 1
        self.seed_until(lambda k: (self.cell(_WHERE, k) + self.total) % 255 == 254)
        orbit: list[int] = []
        value, best, gain = 254, 0, 0
        for pushed in range(size + 1):
            if pushed % 2 == size % 2 and sum(orbit) <= max(need, 0):
                best, gain = pushed, sum(orbit)
            orbit.append(value)
            value = value * 2 % 255
        if need - gain > 3 * 254:
            self.sizes[self.slot] = size + 2
            self.grew = True
        self.out += ["DIGEST", "EXCRETE"] * best
        self.out += ["EXCRETE"] * (size - best)
        self.out += ["DIGEST", "DIGEST"] * ((size - best) // 2)
        self.total += gain
        self.count += size
        if level:
            short = self.sizes.setdefault(label, 0) - self.count - 4
            if short < 0:
                self.sizes[label] -= short
                self.grew = True
            self.out += ["EXCRETE"] * short
            self.count += max(short, 0)
        rest = max(min(need - gain, 3 * 254), 0)
        for left in (2, 1, 0):
            value = min(254, max(rest - 254 * left, 0))
            self._push(value)
            rest -= value
        self._push(1)
        self.settle()
        spent = self.out[begin:].count("SEED")
        self.out += ["SEED"] * (6 * 256 - seeds - spent)

    def jump(self) -> None:
        self.out += ["DIGEST", "LEAPFROG"]

    def name(self, label: object) -> int:
        """Put ``label`` here; another layout follows if it moved."""
        address = len(self.out)
        if self.labels.get(label) != address:
            self.labels[label] = address
            self.grew = True
        return address

    def land(self, label: object, count: int) -> None:
        """Begin a target: whether or not its first command runs, x becomes 0."""
        self.out.append("SPRINT")
        address = self.name(label)
        self.out.append("DIGEST")
        self.at, self.seeds, self.total, self.count = _WHERE, 0, address, count

    def clear(self) -> None:
        """Empty the address array down to a 1, its last cell."""
        self.out += ["CONSUME"] * (self.count + 1) + ["EXCRETE"]
        self.total = self.count = 0


def _write(
    machine: Machine, start: tuple[int, int], lists: Lists | None, w: _Writer
) -> None:
    blocks = len(machine) + 1
    for counter, home in enumerate(_HOMES if lists else _HOMES[:_LISTS]):
        w.go(home)
        w.out.append("EXCRETE")
        for first in (1, 0):
            w.set_first(home, first)
            w.out += ["DIGEST", "EXCRETE"]
        if counter >= _LISTS and lists:
            w.lay(counter - _LISTS, lists[counter - _LISTS])
            continue
        w.load(counter, 3)
        w.out.append("EXCRETE")
        w.settle()
        w.out.append("CONSUME")
        w.first[home + 1] = 3
        w.add(counter, 2 + (*start, 0)[counter])
    for array, value in ((_THREES, _NEXT - _THREES + _ARRAYS), (_WHERE, 1)):
        w.go(array)
        w.set_first(array, value)
        w.out += ["DIGEST", "EXCRETE"]
        w.settle()
        w.out.append("CONSUME")
        w.first[array] = value

    w.aim("loop", level=True)
    w.jump()
    w.land("loop", w.sizes["loop"])
    w.clear()
    for state in range(blocks):
        end = ("end", state)

        def leave(target: int, here: int = state, end: object = end) -> None:
            w.add(_TIME, (target - here - 1) % blocks)
            w.aim(end, level=True)
            w.jump()

        w.aim(("run", state))
        count = w.count
        w.branch(_TIME)
        w.take(_TIME)
        w.aim(end, level=True)
        w.jump()
        if state == len(machine):
            break
        w.land(("run", state), count)
        w.mend(_TIME)
        op, arg, *to = machine[state]
        if op == "inc":
            w.add(arg)
        elif op == "put":
            w.put(arg, to[1])
        elif op == "out":
            w.go(_WHERE)
            w.seed_until(
                lambda k: (w.cell(_WHERE, k) + w.total) % 255 == 48 + arg  # noqa: B023
            )
            w.out += ["DIGEST", "PRONOUNCE", "DIGEST"]
        else:
            if op == "get":
                w.get(arg)
                arg = 0
            w.aim(("zero", state))
            count = w.count
            w.branch(arg)
            w.take(arg)
            leave(to[0])
            w.land(("zero", state), count)
            w.mend(arg)
            to = to[1:]
        leave(to[0])
        w.land(end, w.sizes[end])
    # An address only rises, so the halt goes between its test and the way back.
    last = len(machine)
    w.land(("run", last), count)
    w.aim("halt")
    w.jump()
    w.land(("end", last), w.sizes[("end", last)])
    w.clear()
    w.aim("loop", level=True)
    w.jump()
    w.out.append("SPRINT")
    w.name("halt")


def compile_machine(
    machine: Machine, start: tuple[int, int], lists: Lists | None = None
) -> str:
    """Return the program, laid out again until its addresses hold still.

    With ``lists`` the machine is one of :mod:`tests.support.middle_queues`.  They have
    five items or more, and the first four count as padding.
    """
    sizes: dict[object, int] = {}
    labels: dict[object, int] = {}
    while True:
        w = _Writer(sizes, labels)
        _write(machine, start, lists, w)
        labels = w.labels
        if not w.grew:
            return " ".join(w.out)


@pytest.mark.medium
@pytest.mark.parametrize("resume", ["after", "at"])
def test_compiled_two_counter_machines_agree_with_a_simulator(resume: str) -> None:
    """A target's first command may run or not, so one program does for both."""
    check_short(
        compile_machine,
        lambda code: run_program(run, code, resume_after=resume == "after"),
        count=5,
    )


def _arrays(code: str) -> Lists:
    """Return the lists at the halt, past their first four items."""
    machine = _Machine(code, ScriptedIO(""))
    while not machine.halted:
        machine.step()
    first, second = (
        [3 - item for item in machine.lst[home + 1][4:]] for home in _HOMES[_LISTS:]
    )
    return first, second


@pytest.mark.medium
def test_compiled_machines_on_lists_agree_with_a_simulator() -> None:
    """The control exchanges the two kinds of bit that are put."""
    rng = random.Random(0)
    checked = caught = 0
    while checked < 5:
        size = rng.randint(3, 5)
        go = [(rng.randint(0, size), rng.randint(0, size)) for _ in range(size)]
        machine: Machine = [
            ("get", rng.randrange(2), *to)
            if rng.random() < 0.5
            else ("put", rng.randrange(2), to[0], rng.randrange(2))
            for to in go
        ]
        swapped: Machine = [
            ("put", arg, to[0], 1 - to[1]) if op == "put" else (op, arg, *to)
            for op, arg, *to in machine
        ]
        start = [[0] * 4 + rng.choices((0, 1), k=12) for _ in range(2)]
        lists, other = ((start[0][:], start[1][:]) for _ in range(2))
        steps = middle_queues.simulate(machine, lists, 12)
        if steps is None or steps < 5 or {op for op, *_ in machine} != {"get", "put"}:
            continue
        code = compile_machine(machine, (0, 0), (start[0], start[1]))
        assert _arrays(code) == (lists[0][4:], lists[1][4:]), machine
        ended = middle_queues.simulate(swapped, other, 12)
        caught += ended is None or other != lists
        checked += 1
    assert caught > checked // 2


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("SLOW ACV MAMMALIAN", compile_machine)
