"""Decleq Boolean programs from shared decision trees or packed word pages.

Branches on each essential input (read as the address of a cell it copies,
less 1: 0 or 48 copies -1 or less and jumps, 1 or 49 an address and falls
through, whether "Set b to user input" stores a code or a digit) down to single
entries. A zero edge to a constant goes straight to its print gadget; a one
edge falls into a jump. Equal subtrees are emitted once, which collapses
the low levels (only 4 distinct 2-row subtrees exist, 16 at the next level).
All n inputs are read; only essential ones are normalized.  Inputs may weigh a
signed sum instead, counted down in one cell (:class:`_SignedBuilder`).  Where
few states read the inputs one at a time, one loop walks them
(:class:`_WalkBuilder`).

Sixteen-row words held as plain numbers race from five essential inputs
(:class:`_WordLookup`): a word counts down in chunks of 2**r, and the chunk it
ends in is row r.  Random tables (2026-12-27): 0.835 of the size at n=8 (48),
0.779 at n=10 (12), 0.749 at n=12 (3), 0.772 at n=14 (3); 12 benchmark tables
0.912, 12 of 36 shorter.  One loop may read the word inputs instead
(:func:`_loop_words`): 0.849 at n=8, 0.659 at n=10, 0.791 at n=12, 0.904 at
n=14; 12 benchmark tables 0.903, 15 of 36 shorter.
A read must lie at cell 48, so the reads start late enough, after zeros.
Laying the tree, or the walk's blocks, in those cells instead was 0.972 of
the size on the 12 benchmark tables and 1.000 on random n=8..14, under the
bar (2026-12-31).

Size:
    O(T) characters and O(T) steps (a loop-read word pointer counts down up
    to 3T/16 commands), plus at most 3 * 2**16 commands a row counting a word
    down. n=10 random 1847: 823 chars.
    Constants: n+3 commands; n=8: 102 chars.
"""

from itertools import pairwise

from esolangs.generation.helpers import (
    _ASCII_ONE,
    _ASCII_ZERO,
    _validate_truth_table,
    subtree_ids,
)
from esolangs.generation.lookup import (
    constant_output,
)
from esolangs.generation.machine import Machine, machine, ranked
from esolangs.generation.projection import (
    WeightedLookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_lookups,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

__all__ = ["decleq"]


# Fixed low-memory layout. Cells 0-2 hold the entry instruction ``0 0 code``;
# every unconditional decrement targets cell 0, whose negative value makes
# every such branch unconditional. Cells 3-14 hold two print gadgets, each
# a ``-2 K next`` print
# followed by a ``0 0 END`` terminator; a constant subtree reaches a gadget by
# jumping to its address (11110000 needs one branch).
# Cells 15-16 hold the print constants; cells 17 onward hold the per-input
# read cells.
_OUT_ZERO = 3  # print-"0" gadget: ``-2 k48 6``
_HALT = 6  # halt: ``0 0 END`` of the first gadget, jumping to the final instruction
_OUT_ONE = 9  # print-"1" gadget: ``-2 k49 12``
_K48 = 15  # constant 48 (ASCII "0"), the print-"0" gadget's operand
_K49 = 16  # constant 49 (ASCII "1"), the print-"1" gadget's operand
_READ_BASE = 17  # input i is read at ``_READ_BASE + i``
_GADGETS = [-2, _K48, 6, 0, 0, 0, -2, _K49, 12, 0, 0, 0]

#: An input is read as the address of a cell whose value, less 1, it gets: the
#: character codes 48 and 49 or the digits 0 and 1, the page leaving open
#: which.  Cell 0 is 0 or below and cell 1 an address; a read instruction
#: ``-1 b c`` at cell 48 puts -1 there and an address at 49.  A cell of 1 or
#: less then means an even input, whichever the reading.
_READ_AT = 48

#: Rows of a word held as a plain number, and the inputs that pick its row.
_WORD_ROWS, _ROW_BITS = 16, 4

#: Race number words whose word inputs one loop reads ([ablations.loop_words_20261227]).
LOOP_WORDS = True


def decleq(truth_table: str) -> str:
    """Return a Decleq program for a binary, MSB-first ``2**n`` truth table."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        digit, scratch, zero, end = 3 * n + 6, 3 * n + 7, 3 * n + 8, 3 * n + 9
        cells = [v for i in range(n) for v in (-1, scratch, 3 * i + 3)]
        # Full triples keep I/O fall-through and jump-to-c readings identical.
        cells += [-2, digit, 3 * n + 3, zero, zero, end, 48 + int(bit), 0, 0]
        return _finish(cells, digit)
    essential = essential_inputs(truth_table, n)
    # Routing only essential inputs drops ignored levels. All inputs are read;
    # only essential ones pay normalization. The historical full-routing race
    # remains rejected ([ablations.routing_race_figures]).
    reduced = read_at(truth_table, essential, n)
    programs = [_CodeBuilder(reduced, n, essential).build()]
    if len(reduced) > _WORD_ROWS:
        programs.append(_WordLookup(n, essential).emit(reduced))
    if walked := _walked(truth_table, n, essential):
        programs.append(walked)
    # Raced last, so a tie keeps the routes before it.
    if LOOP_WORDS and (looped := _loop_words(reduced, n, essential)):
        programs.append(looped)
    least = min(map(len, programs))
    # A step between outputs but the first is an instruction, at least six
    # characters: a sum that cannot win is not built, up to four a table.
    signed = [
        _SignedBuilder(reduced, n, essential, found).build()
        for found in signed_lookups(input_weights(truth_table, n))
        if 6 * (found.table.count("01") + found.table.count("10") - 1) <= least
    ]
    return min((programs[0], *signed, *programs[1:]), key=len)


def _walked(truth_table: str, n: int, essential: list[int]) -> str | None:
    """Return a walk of a state machine over the inputs, or None past 64 states.

    Leading ignored inputs are read first, unused.
    """
    skip = essential[0]
    found = machine(read_at(truth_table, list(range(skip, n)), n), states=64)
    if found is None:
        return None
    return _WalkBuilder(n, skip, found).build()


def _check_reads(cells: list[int]) -> None:
    """Fail unless an input of 0 or 48 copies a cell of 1 or less, 1 or 49 not."""
    assert cells[0] <= 0, "an input of 0 copies -1 or less"
    assert cells[_READ_AT] == -1, "an input of 48 copies -2"
    assert min(cells[1], cells[_READ_AT + 1]) >= 3, "odd inputs copy 2 or more"


def _finish(cells: list[int], digit: int) -> str:
    """Make the END target a positive decrement that falls off the image."""
    cells.extend((digit, digit, len(cells)))
    return " ".join(map(str, cells))


class _WordLookup:
    """Words of sixteen rows as plain numbers, found by a pointer.

    The high inputs pick a word through a directory of pointer cells, the next
    up to log2(4n) by unrolled pointer decrements within a page.  A word cell
    holds ``V + 2``, row r bit r of V.  The row's inputs walk a second pointer
    down a table of ``2**r + 1``, which reloads a chunk counter; a loop of two
    states counts V down in chunks of ``2**r`` and the state it ends in is the
    answer.  A read stores its input as a guard's first operand, so the guard
    reads cell 0 or 48 (<= 1) or cell 1 or 49 (>= 2): data after the entry
    puts the eighth read, ``-1 guard next``, at 48, and the entry's second
    operand is the scratch cell.  Replacing four- and
    eight-row words in a de Bruijn cycle: n=12 random 1847 3,280 -> 2,449 chars
    (2026-12-27).
    """

    def __init__(self, n: int, inputs: list[int]) -> None:
        """Lay out the data, reads, word and row selection and the countdown."""
        pointer, scratch, table, counter = 3, 4, 5, 6
        low = len(inputs) - _ROW_BITS
        page_bits = min(low, (4 * n - 1).bit_length())
        self.page = 1 << page_bits
        high = low - page_bits
        self.groups = 1 << high
        gap = 43 - 3 * min(n - 1, 7)
        consts = [(1 << r) + 1 for r in reversed(range(_WORD_ROWS))]
        zero_char, one_char = 7 + _WORD_ROWS, 8 + _WORD_ROWS
        data = [7 + _WORD_ROWS, 0, *consts, _ASCII_ZERO, _ASCII_ONE]
        data += [0] * (gap - len(data))
        start = 5 + gap
        code: list[int] = []

        def pc() -> int:
            return start + len(code)

        def guard(rank: int, skip: int) -> None:
            code[3 * inputs[rank] + 1] = pc()
            code.extend((0, scratch, pc() + 3 * (skip + 1)))

        def select(rank: int, bits: int, cell: int) -> None:
            for j in range(bits):
                steps = 1 << (bits - j - 1)
                guard(rank + j, steps)
                code.extend((cell, cell, 0) * steps)

        for _ in range(n):
            code.extend((-1, scratch, pc() + 3))
        root_operand = len(code)
        for i in range(high):
            dest = pc() + 9 if i + 1 < high else pointer
            code.extend((0, dest, 0))
            guard(i, 1)
            code.extend((dest, dest, 0))
        if high:
            code.extend((pointer, pc() + 3, 0, 0, pointer, 0))
        else:
            code.extend((0, pointer, 0))
        select(high, page_bits, pointer)
        code.extend((pointer, pc() + 3, 0, 0, pointer, 0))  # the pointer is V + 1
        select(low, _ROW_BITS, table)
        even = pc() + 6
        odd, zero = even + 12, even + 24
        code.extend((table, even, 0, table, odd, 0))
        code.extend((0, counter, 0, pointer, pointer, zero))
        code.extend((counter, counter, odd, 0, 0, even + 3))
        code.extend((0, counter, 0, pointer, pointer, zero + 6))
        code.extend((counter, counter, even, 0, 0, odd + 3))
        code.extend((-2, zero_char, zero + 3, 0, 0, 0))
        code.extend((-2, one_char, zero + 9, 0, 0, 0))
        self.halts = (pc() - 7, pc() - 1)  # the jumps after the prints
        self.root = pc()
        self.payload = self.root + 2 * self.groups - 1
        code[root_operand] = self.root
        # Cell 1 holds an address, so a guard on an input of 1 falls through.
        self.cells = [0, scratch, start, 0, 0, *data, *code]

    def emit(self, table: str) -> str:
        """Append the directory and the reversed words; halts jump past them."""
        cells = list(self.cells)
        count = 1
        while count < self.groups:
            first = self.root + 2 * count + 1 + (2 * count == self.groups)
            cells.extend(range(first, first + 2 * count, 2))
            count *= 2
        first = self.payload + self.page + 1
        cells.extend(range(first, first + self.page * self.groups, self.page))
        cells.extend(
            int(table[lo : lo + _WORD_ROWS][::-1], 2) + 2
            for lo in reversed(range(0, len(table), _WORD_ROWS))
        )
        for at in self.halts:
            cells[at] = len(cells)
        return " ".join(map(str, cells))


def _loop_words(table: str, n: int, inputs: list[int]) -> str | None:
    """Return number words whose word inputs one loop reads, or None.

    The word inputs must be inputs s..s+k-1 (k >= 1), s <= 1.  A loop of nine
    instructions reads input j into a guard and, on a 1, counts the word
    pointer down 2**j times; the count is read through a pointer that steps
    down the ``2**r + 1`` constants the row select holds, one a pass, so the
    words lie in bit-reversed order of their index; an ignored input 0 is read
    in the loop and weighs a 0 cell above the constants.  The pointer loop runs up
    to ``3 * (2**k - 1)`` commands, about ``3T/16``.  The remaining inputs and
    the countdown are :class:`_WordLookup`'s.  A pad cell, or that 0 cell, puts
    the loop's jump ``0 0 loop`` across cells 47 to 49, so 48 holds 0 and 49 an
    address, as the guards need, whatever k and n.
    Random tables (2026-12-27): 0.849 of the size at n=8, 0.659 at n=10.
    """
    skip = inputs[0]
    k = len(inputs) - _ROW_BITS
    if k < 1 or skip > 1 or inputs[:k] != list(range(skip, skip + k)):
        return None
    pointer, scratch, table_at, counter = 3, 4, 5, 6
    consts = [(1 << r) + 1 for r in reversed(range(_WORD_ROWS))]
    past = 7 + _WORD_ROWS  # the row select's pointer, past 2**0 + 1
    zero_char, one_char = past + skip, past + skip + 1
    # A leading ignored input weighs the 0 above the constants: nothing.
    data = [past, 0, *consts, *[0] * skip, _ASCII_ZERO, _ASCII_ONE]
    data += [0] * (1 - skip)
    start = 5 + len(data)
    weight = past - 1 + skip
    top, guard, load, loop = (start + i for i in (3, 9, 12, 15))
    count, advance = loop + 2, start + 24
    exit_ = advance + 6
    code = [start + 2, pointer, 0]  # the pointer = its own c - 1, patched last
    code += [count, count, exit_]  # k passes, counted down in ``count``
    code += [-1, guard, guard]
    code += [0, scratch, advance]  # a 0 skips the weight
    code += [weight, counter, advance]  # 2**j
    code += [pointer, pointer, skip + k + 1]  # ``count``: c, never taken
    code += [counter, counter, advance]
    code += [0, 0, loop]
    code += [load, load, 0, 0, 0, top]  # the next constant, the next pass
    assert len(code) == exit_ - start
    reads = {}
    for i in range(skip + k, n):
        reads[i] = len(code)
        code += [-1, scratch, start + len(code) + 3]
    code += [pointer, start + len(code) + 3, 0, 0, pointer, 0]  # V + 1
    for j in range(_ROW_BITS):
        steps = 1 << (_ROW_BITS - j - 1)
        code[reads[inputs[k + j]] + 1] = start + len(code)
        code += [0, scratch, start + len(code) + 3 * (steps + 1)]
        code += [table_at, table_at, 0] * steps
    even = start + len(code) + 6
    odd, zero = even + 12, even + 24
    code += [table_at, even, 0, table_at, odd, 0]
    code += [0, counter, 0, pointer, pointer, zero]
    code += [counter, counter, odd, 0, 0, even + 3]
    code += [0, counter, 0, pointer, pointer, zero + 6]
    code += [counter, counter, even, 0, 0, odd + 3]
    code += [-2, zero_char, zero + 3, 0, 0, 0]
    code += [-2, one_char, zero + 9, 0, 0, 0]
    cells = [0, scratch, start, 0, 0, *data, *code]
    halts = len(cells) - 7, len(cells) - 1  # the jumps after the prints
    words = 1 << k
    cells[start + 2] = len(cells) + words + 1
    # The pointer from the end subtracts 2**j for each set input j, so the
    # word for inputs with value ``x`` (input 0 the most significant) sits
    # at ``words - 1 - reversed(x)`` from the first word.
    for at in range(words):
        x = int(f"{words - 1 - at:0{k}b}"[::-1], 2)
        cells.append(int(table[x * _WORD_ROWS : (x + 1) * _WORD_ROWS][::-1], 2) + 2)
    for at in halts:
        cells[at] = len(cells)
    assert cells[0] <= 1 < cells[1], "the guards read cells 0 and 1"
    assert cells[48] <= 1 < cells[49], "the guards read cells 48 and 49"
    return " ".join(map(str, cells))


class _CodeBuilder:
    """Emits a decleq program into a cell list for one truth table.

    Owns the cell list and every piece of state the recursive tree emission
    mutates: the routing plan, the dedup map for repeated subtrees, and the
    END operands backpatched once emission finishes.  A subtree repeating an
    earlier one at its level is not emitted again: a zero side branches to
    the copy, a one side jumps to it in one instruction, so the program is
    never longer than the plain tree.
    """

    def __init__(self, truth_table: str, n: int, routes: list[int]) -> None:
        self.routes = routes
        self.m = len(routes)
        self.read_cells = list(range(_READ_BASE, _READ_BASE + n))
        # The code starts on a multiple of three so wrap_grid's columns are
        # the operand columns, and late enough for the reads to reach cell 48.
        self.code = max(-(-(_READ_BASE + n) // 3) * 3, _READ_AT - 3 * (n - 1))
        self.mem: list[int] = []
        self.ends = [_HALT + 2, _HALT + 8]  # the two END operands, patched last
        # A zero-selector builder has one literal leaf; the helper needs n>=1.
        self.ids = subtree_ids(truth_table) if self.m else [[int(truth_table[0])]]
        self.done: dict[tuple[int, int], int] = {}

    def build(self) -> str:
        """Emit the full program and return it as a space-separated string."""
        self.mem = [0, _READ_BASE, self.code, *_GADGETS]
        self.mem += [_ASCII_ZERO, _ASCII_ONE] + [0] * (self.code - _READ_BASE)
        self.mem += self._preamble(self.pc())
        self.node(0, 0)
        for addr in self.ends:
            self.mem[addr] = self.pc()
        _check_reads(self.mem)
        # ASCII zero is positive on both routes and no longer needed once
        # either print gadget has executed.
        return _finish(self.mem, _K48)

    def emit(self, a: int, b: int, c: int) -> None:
        """Append one ``a b c`` instruction to the cell list."""
        self.mem.extend([a, b, c])

    def pc(self) -> int:
        """Return the address of the next emitted instruction."""
        return len(self.mem)

    def _preamble(self, at: int) -> list[int]:
        """Return the reads and copies, laid out from cell ``at``.

        Read every input first. I/O targets the next instruction, so
        SUBBIG's jump-to-c reading runs the same program.  An essential
        input is read into the first operand of a copy after the reads,
        ``v rc next``, which sets its cell from cell v (:data:`_READ_AT`).
        """
        cells: list[int] = []
        copies = at + 3 * len(self.read_cells)
        for i, rc in enumerate(self.read_cells):
            into = copies + 3 * self.routes.index(i) if i in self.routes else rc
            cells += [-1, into, at + len(cells) + 3]
        for i in self.routes:
            cells += [0, self.read_cells[i], at + len(cells) + 3]
        return cells

    def earlier(self, level: int, row: int) -> int | None:
        """Return a constant gadget or an equal subtree already emitted, if any."""
        ident = self.ids[level][row >> (self.m - level)]
        if ident < 2:
            # [ablations.constant_zero_side_target_20261102]: the skipped
            # jump only decremented negative cell0. Gadgets need that sign,
            # fixed ASCII constants and all reads done.
            return _OUT_ONE if ident == 1 else _OUT_ZERO
        return self.done.get((level, ident))

    def node(self, level: int, row: int) -> None:
        """Emit the decision tree at ``level`` covering ``row``'s span."""
        width = 2 ** (self.m - level)
        if (copy := self.earlier(level, row)) is not None:
            self.emit(0, 0, copy)
            return
        self.done[level, self.ids[level][row >> (self.m - level)]] = self.pc()
        rc = self.read_cells[self.routes[level]]
        self.emit(rc, rc, 0)
        branch = self.pc() - 3
        self.node(level + 1, row + width // 2)
        target = self.earlier(level + 1, row)
        if target is None:
            target = self.pc()
            self.node(level + 1, row)
        self.mem[branch + 2] = target


class _SignedBuilder(_CodeBuilder):
    """Count a sum of signed weights down in one cell and branch on what is left.

    A weight, and a run of equal outputs, is counted down in its own cell:
    three instructions whatever its size, unrolled where that is no longer.
    """

    def __init__(
        self, truth_table: str, n: int, routes: list[int], signed: WeightedLookup
    ):
        super().__init__(truth_table, n, routes)
        self.signed = signed
        self.cells: list[tuple[list[int], int]] = []
        self.sums: list[int] = []

    def lower(self, times: int, hit: int) -> None:
        """Decrement the sum ``times`` times, jumping to ``hit`` at zero."""
        if times <= 3:
            for _ in range(times):
                self.sums.append(self.pc())
                self.emit(0, 0, hit)
            return
        top = self.pc()
        self.sums.append(top)
        self.emit(0, 0, hit)
        self.cells.append(([self.pc()], times))
        self.emit(0, 0, top + 9)
        self.emit(0, 0, top)

    def node(self, level: int, row: int) -> None:
        """Emit the sum, the countdown and the counter cells."""
        assert (level, row) == (0, 0)
        weights, table = self.signed
        starts = [k for k, bit in enumerate(table) if not k or bit != table[k - 1]]
        gadgets = [_OUT_ONE if table[k] == "1" else _OUT_ZERO for k in starts]
        for i in self.routes:
            rc, weight = self.read_cells[i], weights[i]
            test = self.pc()
            self.emit(rc, rc, 0)
            if weight < 0:
                self.mem[test + 2] = self.pc() + 3
                self.emit(0, 0, 0)
            self.lower(abs(weight), gadgets[-1])
            # Past the decrements: a clear bit, or a set one of a negative weight.
            self.mem[test + (5 if weight < 0 else 2)] = self.pc()
        for (low, high), gadget in reversed(
            [*zip(pairwise(starts), gadgets, strict=False)][1:]
        ):
            self.lower(high - low, gadget)
        self.emit(0, 0, gadgets[0])
        for uses, start in [*self.cells, (self.sums, starts[-1])]:
            for at in uses:
                self.mem[at] = self.mem[at + 1] = self.pc()
            self.mem.append(start)  # never run: every path above jumps away


class _WalkBuilder:
    """One loop reads the inputs, and a block a state sets the next state.

    The state is the address the dispatch jumps to; a move copies the target's
    into it.  A block writes its move on 0, leaves if the bit is 0, else
    writes its move on 1.  The instruction before each block prints its
    answer, and the walk ends by jumping there: three below the state.  Ones
    at rows 0 and 1 of n=12: 452 chars as a tree, 243 walked (2026-12-31).
    """

    def __init__(self, n: int, skip: int, found: Machine) -> None:
        self.n, self.skip = n, skip
        moves, self.answers, self.start = ranked(found, lambda state: state)
        self.moves = list(zip(*moves, strict=True))
        self.mem: list[int] = []
        #: The operands naming each state's address, or a cell holding one more.
        self.entries: dict[int, list[int]] = {}
        self.cells: dict[int, list[int]] = {}
        self.blocks: dict[int, int] = {}
        self.jumps: list[int] = []  # the blocks' jumps to the head's top
        self.top = self.state = -1  # set by the head

    def build(self) -> str:
        """Lay out the reads, the loop, the state blocks and their cells.

        The loop's head must put a read at cell 48 (:data:`_READ_AT`), so
        it starts late enough; the blocks follow it.
        """
        read, count = _READ_BASE, _READ_BASE + 1
        head = -(-(count + 1) // 3) * 3
        while not (
            head <= _READ_AT < head + 3 * self.skip
            or head + 3 * self.skip + 3 == _READ_AT
        ):
            head += 3
        mem = self.mem = [0, read, head, *_GADGETS]
        mem += [_ASCII_ZERO, _ASCII_ONE, 0, self.n - self.skip + 1]
        self._loop(head)
        for at, (zero, one) in enumerate(self.moves):
            self._block(at, zero, one)
        for at in self.jumps:
            mem[at + 2] = self.top
        entries, cells, blocks = self.entries, self.cells, self.blocks
        for uses in cells.values():
            for use in uses:
                mem[use + 1] = self.state
        for to, operands in entries.items():
            for operand in operands:
                mem[operand] = blocks[to]
        for to, uses in cells.items():
            for use in uses:
                mem[use] = len(mem)
            mem.append(blocks[to] + 1)
        mem[_HALT + 2] = mem[_HALT + 8] = len(mem)
        _check_reads(mem)
        return _finish(mem, _K48)

    def _emit(self, a: int, b: int, c: int) -> int:
        """Append one instruction and return its address."""
        self.mem.extend([a, b, c])
        return len(self.mem) - 3

    def _move(self, to: int) -> None:
        """Copy state ``to``'s address into the state, both patched later."""
        self.cells.setdefault(to, []).append(self._emit(0, 0, 0))

    def _block(self, at: int, zero: int, one: int) -> None:
        """Emit the print before state ``at``'s block and the block."""
        read = _READ_BASE
        self._emit(0, 0, _OUT_ONE if self.answers[at] else _OUT_ZERO)
        self.blocks[at] = len(self.mem)
        if zero == one:
            if zero != at:
                self._move(zero)
        elif one == at:
            skip_to = self._emit(read, read, 0)
            self.jumps.append(self._emit(0, 0, 0))
            self.mem[skip_to + 2] = len(self.mem)
            self._move(zero)
        else:
            if zero != at:
                self._move(zero)
            self.jumps.append(self._emit(read, read, 0))
            self._move(one)
        self.jumps.append(self._emit(0, 0, 0))

    def _loop(self, head: int) -> None:
        """Emit the loop's head at ``head``: reads, the dispatch and the exit."""
        read, count, emit, mem = _READ_BASE, _READ_BASE + 1, self._emit, self.mem
        mem.extend([0] * (head - len(mem)))
        for _ in range(self.skip):
            emit(-1, read, len(mem) + 3)
        self.top = top = emit(count, count, 0)
        emit(-1, len(mem) + 3, len(mem) + 3)  # into the copy's first operand
        emit(0, read, len(mem) + 3)
        self.state = state = emit(0, 0, 0) + 2
        self.entries[self.start] = [state]
        # Past the last input: jump three below the state's block.
        mem[top + 2] = len(mem)
        exit_ = len(mem) + 11
        emit(state, exit_, 0)
        emit(exit_, exit_, 0)
        emit(exit_, exit_, 0)
        emit(0, 0, 0)


def decleq_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return decleq(request.table)
