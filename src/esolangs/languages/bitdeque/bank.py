"""Bitdeque lookup: a run of jumps, a word of rows each, that land in the run itself.

A count of zeros over a 1 passes a jump a zero: each ``POP`` takes one, and the 1
makes its ``GOTO`` jump back into the run.  On from there every ``POP`` takes a zero
of the many below, so the place it landed on is how many are left, a number whose
binary digits are the word.  Ones after them count the row in the word: a round
halves the zeros, once a row.
"""

from collections.abc import Callable

from esolangs.generation.projection import read_at
from esolangs.generation.template import TemplateToken
from esolangs.languages.bitdeque.frame import aimed, dropped, loaded, taken

#: The first jump of the run, counted from 1.
_ENTRY = 3


class _Code:
    """Commands with named places, and what the rows are at the end.

    Each of ``reads`` is an exclusive or of the row's choices, a bit each from 2
    up, and of 1: the input a load stores, which a pop gives back.
    """

    def __init__(self) -> None:
        self.out: list[TemplateToken] = []
        self.marks: dict[str, int] = {}
        self.reads: list[int] = []

    def add(self, commands: str) -> None:
        """Append commands, a place's name after a ``>``."""
        self.out += [
            f"GOTO {word}" if word[0] == ">" else word for word in commands.split()
        ]

    def mark(self, name: str) -> None:
        """Name the next command's place."""
        self.marks[name] = 1 + len(self.out)

    def load(self, choice: int, *, restore: bool = True) -> None:
        """Store an input at the head; ``restore`` sets the register back to 1."""
        self.out += loaded(1 + len(self.out), restore=restore)
        self.reads.append(choice)

    def drop(self) -> None:
        """Read an input the table ignores, leaving the deque and the register 1."""
        self.out += dropped()

    def take(self, choice: int, zero: str) -> None:
        """Run ``zero`` where the input is 0, the register 1 after either bit."""
        self.out += taken(1 + len(self.out), zero.split())
        self.reads.append(choice)

    def root(
        self, choice: int, one: Callable[[], None], zero: Callable[[], None]
    ) -> None:
        """Make the last input's setter the tree's root.

        Its jump lands on a ``GOTO`` to the zero's subtree, which ``zero`` places
        after the one's, or on the one's, which ``one`` places next to it.
        """
        setter, _ = aimed(1 + len(self.out))
        self.out += [*setter, "GOTO >root"]
        self.reads.append(choice)
        one()
        self.mark(">root")
        zero()

    def placed(self) -> list[TemplateToken]:
        """Return the commands with every place's number."""
        return [
            f"GOTO {self.marks[token[5:]]}"
            if isinstance(token, str) and token.startswith("GOTO >")
            else token
            for token in self.out
        ]


def bank(table: str, kept: list[int], word: int) -> list[TemplateToken] | None:
    """Return the bank of ``2 ** word`` rows a jump, or None where inputs are too few.

    ``kept`` are the inputs the table is read at.  The first ``word`` of them count
    rows and some more the zeros; a tree over the last picks where the run starts.
    """
    n, picks = len(table).bit_length() - 1, len(kept) - word
    # The tree's last pop clears the register, so it needs an input.
    if picks < 3:
        return None
    # A bit of the count takes twice as many zeros as the next; a level of the tree
    # doubles its jumps.
    low = picks // 2 + 1
    high = picks - low
    code = _Code()
    code.add("INVERT >load")
    jumps = 1 << picks
    # Ending in every number a word can be takes as many places to land.
    spare = max((1 << (1 << word)) - jumps, 0)
    code.out += [""] * (2 * jumps) + ["POP"] * spare
    _halve(code)
    code.mark(">load")
    doublings = max(1 << word, picks)
    _zeros(code, doublings)
    code.add("INVERT")
    if (root := _load(code, kept, n, word, low, rooted=high > 1)) is None:
        _tree(code, high, 0, low)
    else:
        code.root(
            root,
            lambda: _tree(code, high - 1, 1 << high - 1, low),
            lambda: _tree(code, high - 1, 0, low),
        )
    _end_at_last_invert(code)

    index = _rows(code.reads, len(kept))
    rows = read_at(table, kept, n)
    # The zeros left after landing on each jump or spare, by their last digits.
    ends: dict[int, int] = {}
    for at in range(jumps + spare):
        left = (1 << doublings) + 1 - (jumps + spare - at)
        place = _ENTRY + min(at, jumps) + at
        ends.setdefault(left % (1 << (1 << word)), place)
    for jump in range(jumps):
        first = jump << word
        value = sum(
            (rows[index[first + row]] == "1") << row for row in range(1 << word)
        )
        at = _ENTRY - 1 + 2 * jump
        code.out[at : at + 2] = ["POP", f"GOTO {ends[value]}"]
    return code.placed()


def _end_at_last_invert(code: _Code) -> None:
    """Name the tree's last ``INVERT`` the end: the drain jumps there with a 1.

    The register is then 0, so the last ``GOTO`` is not taken and the program runs
    off its end, the halt the page states; no ``GOTO`` names a place past it.
    """
    assert code.out[-2] == "INVERT"
    code.marks[">end"] = len(code.out) - 1


def _halve(code: _Code) -> None:
    """Halve the zeros once a row, then leave only the last digit.

    A round takes them in twos from one end of the deque and puts one back at the
    other.  It ends at a 1, and the next cell is a 1 too until the rows are counted:
    then it is a zero just put back, or none.
    """
    for here, there, pop, push in (
        ("tail", "head", "POP", "INJECT"),
        ("head", "tail", "EJECT", "PUSH"),
    ):
        code.mark(f">{here}")
        code.add(f"{pop} >{here}0 {pop} >{here}1 {push} INVERT >{here}")
        for digit in "01":
            code.mark(f">{here}{digit}")
            code.add(f"{pop} >{there}")
            if here == "tail":
                # Only zeros are left, so taking one more changes nothing.
                code.add(f"INVERT >head{digit}")
            elif digit == "0":
                code.add("INVERT PUSH INVERT PUSH INVERT >drain")
            else:
                code.add("INVERT PUSH PUSH")
    # The digit is behind a 1, and every zero before it.
    code.mark(">drain")
    code.add("EJECT >end INVERT >drain")


def _zeros(code: _Code, doublings: int) -> None:
    """Leave ``2 ** doublings + 1`` zeros and the register 0; it starts at 1.

    A round doubles the zeros on the way to the head, takes one of the ones after
    them, moves the other ones and takes a zero.  With no one left it ends.
    """
    code.add("PUSH " * doublings + "INVERT PUSH PUSH INVERT >double")
    code.mark(">one")
    code.add("INJECT POP >one")
    code.mark(">double")
    code.add("POP >less INJECT INJECT INVERT >double")
    code.mark(">less")
    code.add("POP >one")


def _load(
    code: _Code, kept: list[int], n: int, word: int, low: int, *, rooted: bool
) -> int | None:
    """Read the inputs: ones at the head, zeros over a 1 at the tail, then the rest.

    Where ``rooted`` and the last input is the tree's, its setter is the tree's
    root: return its choice, unread.
    """
    done = 0
    for position in range(n):
        if rooted and position == n - 1 and position in kept:
            return 2 << done
        if position not in kept:
            code.drop()
            continue
        picked = done - word
        if done < word:
            # A choice of 1 counts, on a bit read as 0.
            ones = " INJECT" * (2 << word - 1 - done)
            code.take(2 << word - 1 - done | 1, "INVERT" + ones)
        elif picked < low:
            bit = low - 1 - picked
            code.take(2 << word + bit | 1, "PUSH " * (1 << bit) + "INVERT")
        else:
            # The tree pops the last one first, so it needs no 1 after it.
            code.load(2 << word + picked, restore=position < n - 1)
        done += 1
        if done == word:
            code.add("INJECT PUSH")
    return None


def _tree(code: _Code, height: int, at: int, low: int) -> None:
    """Pop the last ``height`` inputs and jump into the run ``2 ** low`` jumps apart."""
    if not height:
        code.out += ["INVERT", f"GOTO {_ENTRY + (at << low + 1)}"]
        return
    # The tree inputs are the last at the head.
    code.out.append("EJECT")
    if height == 1:
        code.out.append(f"GOTO {_ENTRY + (at + 1 << low + 1)}")
        _tree(code, 0, at, low)
        return
    one = f">tree{height}_{at}"
    code.add(one)
    _tree(code, height - 1, at, low)
    code.mark(one)
    _tree(code, height - 1, at + (1 << height - 1), low)


def _rows(reads: list[int], n: int) -> list[int]:
    """Return the row the inputs spell for every number the choices do."""
    rows = [0]
    for choice in range(n + 1):
        flips = sum((read >> choice & 1) << n - 1 - at for at, read in enumerate(reads))
        rows = (
            [row ^ flips for row in rows]
            if not choice
            else rows + [row ^ flips for row in rows]
        )
    return rows
