"""IEBEL Boolean generator: a shared decision diagram of jumps.

Registers 1 and 3 hold '1' and '0' (49 and 48), and each input is read into a
register of its own.  A node then jumps past its 1 side unless its input is
'1' (``2 1 Z``), and each distinct subtable is laid once: ``1 3 c`` compares 49
with 48, so it always jumps to where one already stands.  A leaf prints
register 1 or 3 and halts.  With all inputs held, the diagram may test them in
another order: two numbers' bits in step, n=12 a < b 1,941 -> 294 chars
(2026-12-26).

A table with few equal subtables is stored twelve rows a register load instead,
eight in its value and four in its jump (:func:`_marked`): n=12 random tables
8,475 -> 4,991 chars (mean of three, 2026-12-26).  To ten inputs eight rows a load
and a shorter decoder take less (:func:`_run_on`): n=8 random 839 -> 714 chars
(2026-12-26); words loaded as differences from the first, registers by use and a
halving where two counts meet then 714 -> 628 (2026-12-28).

Where few states read the inputs one at a time, a block of lines a state
walks them (:func:`_walked`): n=12 two adjacent ones 415 -> 156 chars
(2026-12-26).

Size:
    O(T) characters: O(T/n) nodes, each jump naming a line in O(n) characters.
    n=4 parity: 113 chars; n=10 random 1847: 1,671 chars.  Constants: 8n+6
    through n=7, then 7n+13.
"""

from collections.abc import Callable, Sequence
from itertools import count

from esolangs.generation.helpers import SubtreeDiagram, _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine, ranked
from esolangs.generation.projection import (
    named_orders,
    read_at,
    readings,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: Register 1 holds '1' (49), register 3 holds '0' (48).
_SETUP = ["1 49 0", "3 48 0"]
_LEAVES = [["3 1 -2", "0 0 -1"], ["1 3 -2", "0 0 -1"]]

#: A node's test, the registers it compares, and its sides where they differ or not.
type _Branch[Key] = tuple[str, Key, Key]

#: A part of a banked program and where in it: a node, or the rows below.
type _Key = tuple[str, int | str]


def iebel(truth_table: str) -> str:
    """Build an IEBEL program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        digit = 48 + int(bit)
        # Up to seven reads load the digit first, each into the register it is in.
        loaded = [*[f"0 {digit} -3"] * n, "0 1 -2"]
        last = [*["0 0 -3"] * n, f"1 {digit} 0", "1 2 -2"]
        return min("\n".join(loaded), "\n".join(last), key=len)
    programs: list[str | None] = []
    for inputs in readings(truth_table, n):
        programs += [
            _branched(SubtreeDiagram(read_at(truth_table, order, n)), order, n)
            for order in named_orders(inputs)
        ]
        programs += _marked(truth_table, inputs, n), _run_on(truth_table, inputs, n)
        programs.append(_walked(truth_table, inputs[0], n))
    return min(filter(None, programs), key=len)


def _branched(diagram: SubtreeDiagram, order: Sequence[int], n: int) -> str:
    """Read every input into its own register, then branch on them in ``order``."""
    registers = [0, 2, *range(4, n + 2)][:n]
    lines = [*_SETUP, *(f"{register} {register} -3" for register in registers)]

    def enter(key: int) -> _Branch[int] | None:
        if key not in diagram.halves:
            lines.extend(_LEAVES[key % 2])
            return None
        return f"{registers[order[diagram.level[key]]]} 1", *diagram.halves[key]

    return _laid(lines, diagram.root, enter)


def _marked(truth_table: str, inputs: list[int], n: int) -> str | None:
    """Load twelve rows a line, or None where the inputs are too few."""
    picks = min(len(inputs) // 3, 5)
    return _banked(truth_table, inputs, n, picks) if picks > 1 else None


def _run_on(truth_table: str, inputs: list[int], n: int) -> str | None:
    """Load eight rows a line, or None where the inputs are too few.

    The last three inputs pick a bit of the row's word, the ``picks`` before
    them the word, and the rest its bank.  Word 0 loads straight into
    ``word`` and the others as their difference from it (mod 256), so the
    pick adds one to ``word`` and word 0 needs no move.  A bank runs on into
    a later one, whose first load finds ``word`` full and jumps to line 0,
    and line 0, ``1 49 P``, loads register 1 the first time and then jumps
    on to the pick.  A value whose register is taken loads the nearest free
    one below or above and counts the rest.  The differences and the halving
    rest on the interpreter's stated wrap mod 256 and its 256 registers
    (interpreter.py, Decisions).
    """
    picks = min((len(inputs) - 5) // 2, 2)
    if picks <= 0:
        return None
    words, below = 1 << picks, len(inputs) - 3 - picks
    word, zero, shift, spare = 2, 4, 6, 8
    # Registers by the lines that name them, odd ones from 5, 49 kept 0 for
    # line 0: an input tested at depth d 2**d times and read once, a low one
    # twice, an ignored one once; a bank register 2**below loads and a move.
    uses = dict.fromkeys(range(n), 1)
    for depth, at in [*enumerate(inputs[:below]), *enumerate(inputs[below:-3])]:
        uses[at] = (1 << depth) + 1
    uses |= dict.fromkeys(inputs[-3:], 2)
    roles = [*(("bank", at) for at in range(1, words)), *(("in", at) for at in uses)]
    roles.sort(
        key=lambda role: -((1 << below) + 3 if role[0] == "bank" else uses[role[1]])
    )
    named = dict(zip(roles, (r for r in range(5, 256, 2) if r != 49), strict=False))
    bank = [word, *(named["bank", at] for at in range(1, words))]
    held = [named["in", at] for at in range(n)]
    # What is not 0 while a bank loads.
    taken = {1, 3, *bank, *held}
    tested = [held[at] for at in inputs]
    banks, pick, (upper, *low) = tested[:below], tested[below:-3], tested[-3:]
    table = read_at(truth_table, inputs, n)
    lines: list[str] = []

    def on(key: _Key) -> _Branch[_Key]:
        return "", key, key

    def shifted(register: int, by: int) -> None:
        lines.append(f"{register} 1 {len(lines) + 1 + by}")
        lines.extend([f"{spare} {shift} -5"] * by)

    def enter(key: _Key) -> _Branch[_Key] | None:
        match key:
            case "start", _:
                # Register 1 equals register 49 only before anything is read.
                return "1 49", ("pick", 1), ("read", 0)
            case "read", _:
                lines.append("3 48 0")
                lines.extend(
                    f"{at} {at} -3" if at < 10 else f"1 {at} -3" for at in held
                )
                return on(("load", table))
            case "load", str(rows) if len(rows) > 8 << picks:
                middle = len(rows) // 2
                register = banks[len(inputs) - len(rows).bit_length() + 1]
                return f"{register} 1", ("load", rows[:middle]), ("load", rows[middle:])
            case "load", str(rows):
                first, *rest = (int(rows[8 * at :][:8][::-1], 2) for at in range(words))
                values = [first, *((value - first) % 256 for value in rest)]
                for register, value in zip(bank, values, strict=True):
                    up = next(d for d in count() if value + d not in taken)
                    down = next(
                        (
                            d
                            for d in range(1, min(up, value + 1))
                            if value - d not in taken
                        ),
                        None,
                    )
                    if down is not None and (value - down or value <= 49):
                        # From 0 the count compares with 49, which it never reaches.
                        lines.append(f"{register} {value - down} 0")
                        counter = 0 if value - down else 1
                        lines.extend([f"{counter} {register} -5"] * down)
                    else:
                        lines.append(f"{register} {value + up} 0")
                        lines.extend([f"0 {register} -4"] * up)
                if not first:
                    # The next bank would load over this 0.
                    lines.append("1 3 0")
                return None
            case "pick", int(node) if node < words:
                # Word 0 is in ``word`` already.
                zero_side = ("upper", 0) if 2 * node == words else ("pick", 2 * node)
                return (
                    f"{pick[node.bit_length() - 1]} 1",
                    zero_side,
                    ("pick", 2 * node + 1),
                )
            case "pick", int(node):
                lines.extend(_moved(bank[node - words], word, spare, len(lines)))
                return on(("upper", 0))
            case "upper", _:
                # Registers 6 and 4 are both 0, so this loads 4.
                lines.extend([f"{upper} 1 {len(lines) + 2}", f"{shift} {zero} 0"])
                return on(("low", 0))
        for by, register in zip((2, 1), low, strict=True):
            shifted(register, by)
        lines.append(f"{spare} {shift} -5")
        lines.extend(_halved(word, zero, shift, spare, len(lines)))
        return None

    start: _Key = ("start", 0)
    return _laid(lines, start, enter)


def _banked(truth_table: str, inputs: list[int], n: int, picks: int) -> str:
    """Load the row's bank, a word a line and half of one in the line's jump.

    The last three inputs pick a word's row, the ``picks`` before them the word,
    and the rest its bank.  ``a v c`` loads ``v`` where registers ``a`` and ``v``
    are both 0, and jumps to ``c`` where ``a`` was marked first: the first 15
    lines, ``adds``, add 1 to ``word``, so ``c`` says how many run.  The marked half
    words are the bank's last third; a word before them is copied from its register.
    """
    adds, words = 15, -(-(2 << picks) // 3)
    word, half, shift, spare = 2, 4, 6, 8
    # What is not 0 while a bank loads is odd, but for ``word``.
    odd = [register for register in range(5, 256, 2) if register != 49]
    bank, held = odd[:words], odd[words : words + n]
    taken = {1, word, 3, 49, *bank, *held}
    tested = [held[at] for at in inputs]
    banks, pick, (upper, *low) = (
        tested[: -3 - picks],
        tested[-3 - picks : -3],
        tested[-3:],
    )
    table = read_at(truth_table, inputs, n)
    lines = ["1 49 0", *[f"1 {word} -5"] * adds]

    def on(key: _Key) -> _Branch[_Key]:
        return "", key, key

    def marks(node: int) -> _Key:
        """Node ``k`` has the children ``2k`` and ``2k + 1``; one marks nothing."""
        last = node
        while last < 2 << picks:
            last = 2 * last + 1
        return ("mark", node) if last - (2 << picks) >= 2 * words else ("load", table)

    def shifted(register: int, by: int) -> None:
        lines.append(f"{register} 1 {len(lines) + 1 + by}")
        lines.extend([f"{spare} {shift} -5"] * by)

    def enter(key: _Key) -> _Branch[_Key] | None:
        match key:
            case "start", _:
                # Nothing is read yet the first time, so this goes on.
                return f"{held[0]} 0", ("low", 0), ("read", 0)
            case "read", _:
                lines.extend(["3 48 0", "49 49 0"])
                lines.extend(f"{at} {at} -3" for at in held)
                return on(marks(1))
            case "mark", int(node):
                if node < 2 << picks:
                    # An input equal to register 1 would turn 1, and is tested again.
                    register = [*pick, upper][node.bit_length() - 1]
                    return f"{register} 49", marks(2 * node), marks(2 * node + 1)
                lines.append(f"1 {bank[node - (2 << picks) - 2 * words]} -5")
                return on(("load", table))
            case "load", str(rows) if len(rows) > 8 << picks:
                middle = len(rows) // 2
                register = banks[len(inputs) - len(rows).bit_length() + 1]
                return f"{register} 1", ("load", rows[:middle]), ("load", rows[middle:])
            case "load", str(rows):
                for at, register in enumerate(bank):
                    # ``word`` holds ``adds`` already.
                    value = (int(rows[8 * at :][:8][::-1], 2) - adds) % 256
                    more = next(d for d in count() if value + d not in taken)
                    bits = rows[8 * words + 4 * at :][:4]
                    line = 16 - (int(bits[::-1], 2) + 1) % 16 if bits else 0
                    lines.append(f"{register} {value + more} {line}")
                    lines.extend([f"0 {register} -4"] * more)
                return on(("pick", 1))
            case "pick", int(node) if node < 1 << picks:
                zero, one = ("pick", 2 * node), ("pick", 2 * node + 1)
                first = (2 * node + 1) << picks - node.bit_length()
                if first - (1 << picks) >= words:
                    return on(zero)
                return f"{pick[node.bit_length() - 1]} 1", zero, one
            case "pick", int(node):
                source = bank[node - (1 << picks)]
                lines.extend(_moved(source, word, spare, len(lines)))
                return on(("upper", 0))
            case "upper", _:
                shifted(upper, 4)
                return on(("low", 0))
        for by, register in zip((2, 1), low, strict=True):
            shifted(register, by)
        lines.extend(_low_bit(word, half, shift, spare, len(lines)))
        return None

    start: _Key = ("start", 0)
    return _laid(lines, start, enter)


def _low_bit(word: int, half: int, shift: int, spare: int, at: int) -> list[str]:
    """Halve ``word`` once per unit of ``shift`` and print whether it is odd."""
    lines: list[str] = []
    for leaf in _LEAVES:
        lines.append(f"{word} 0 {at + len(lines) + 4}")
        lines.extend([f"{shift} 0 {at + 12}", *leaf, f"{spare} {word} -4"])
    lines.extend([f"{spare} {half} -5", f"1 3 {at}", f"{spare} {shift} -4"])
    # Zero wraps round 256 steps to zero, here and in a copy.
    lines.extend(_moved(half, word, spare, at + len(lines)))
    return [*lines, f"1 3 {at}"]


def _halved(word: int, zero: int, shift: int, spare: int, at: int) -> list[str]:
    """Print bit ``shift - 1`` of ``word``, entered at line ``at``.

    A round moves register 0 into ``word``, then counts ``word`` down and
    register 0 up until they meet: met before the count down even, after it
    odd, and register 0 holds the half while the meeting's load clears
    ``word``.  The first round moves a 0, which wraps 256 times to nothing.
    Register ``zero`` stays 0.
    """
    met, half = at + 4, at + 13
    return [
        f"{spare} {shift} -4",
        f"{spare} 0 -4",
        f"{spare} {word} -5",
        f"{zero} 0 {at + 1}",
        f"{word} 0 {at + 8}",
        f"{shift} {zero} {at}",
        *_LEAVES[0],
        f"{spare} {word} -4",
        f"{word} 0 {half}",
        f"{shift} {zero} {at}",
        *_LEAVES[1],
        f"{spare} 0 -5",
        f"1 3 {met}",
    ]


def _moved(source: int, target: int, spare: int, at: int) -> list[str]:
    """Add register ``source`` to ``target``, from line ``at``."""
    return [f"{spare} {source} -4", f"{spare} {target} -5", f"{source} 0 {at}"]


def _walked(truth_table: str, skip: int, n: int) -> str | None:
    """Run a state machine over the inputs, a block of lines a state, or None.

    The state is the block that runs, so only the count of inputs left is
    held: in register ``left``, down to register 4's 4.  A block prints its
    answer at that value and else reads, counts and branches on the bit.
    The first ``skip`` inputs, all ignored, are read first.
    """
    found = machine(read_at(truth_table, list(range(skip, n)), n), states=64)
    if found is None:
        return None
    moves, answers, start = ranked(found, lambda state: state)
    # A register loads its own number; registers 0 to 4 are taken.
    left = n - skip + 4
    lines = [*["0 0 -3"] * skip, *_SETUP, f"{left} {left} 0", "4 4 0"]

    def enter(state: int) -> _Branch[int]:
        lines.append(f"{left} 4 {len(lines) + 3}")
        lines.extend([*_LEAVES[answers[state]], "2 2 -3", f"1 {left} -4"])
        return "2 1", moves[0][state], moves[1][state]

    return _laid(lines, start, enter)


def _laid[Key](
    lines: list[str], start: Key, enter: Callable[[Key], _Branch[Key] | None]
) -> str:
    """Lay each node below ``start`` once, its 1 side straight after it.

    ``enter`` appends a node's own lines and returns its test and its two sides,
    the same one twice for no test, or None where it halts.
    """
    jumps: list[tuple[int, Key]] = []  # line, node
    at: dict[Key, int] = {}
    todo = [start]
    while todo:
        key = todo.pop()
        while key not in at:
            at[key] = len(lines)
            if (branch := enter(key)) is None:
                break
            test, zero, key = branch
            if zero != key:
                jumps.append((len(lines), zero))
                lines.append(test)
                todo.append(zero)
            if key in at:
                jumps.append((len(lines), key))
                lines.append("1 3")
    for line, node in jumps:
        lines[line] += f" {at[node]}"
    return "\n".join(lines)


def _aligned(program: str) -> str:
    """Right-align the three fields of every line."""
    rows = [line.split() for line in program.split("\n")]
    widths = [max(map(len, column)) for column in zip(*rows, strict=True)]
    return "\n".join(
        " ".join(field.rjust(width) for field, width in zip(row, widths, strict=True))
        for row in rows
    )


def iebel_request(request: GenerationRequest) -> Program:
    """Emit source; balanced output lines its fields up in columns."""
    text = iebel(request.table)
    return _aligned(text) if request.balance else text
