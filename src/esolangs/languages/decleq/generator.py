"""Decleq Boolean programs from shared decision trees or packed word pages.

Branches on each essential input (48/49 made 1/2 by 47 passes of a loop that
decrements every essential cell once per pass; zero decrements to 0 and jumps,
one falls through) down to single
entries. A zero edge to a constant goes straight to its print gadget; a one
edge falls into a jump. Equal subtrees are emitted once, which collapses
the low levels (only 4 distinct 2-row subtrees exist, 16 at the next level).
All n inputs are read; only essential ones are normalized. Strict majority
and fixed thresholds 3..6 give each shared node a fall-through parent
([ablations.fallthrough_owner_families_20261102]); other tables keep DFS order.
A table symmetric in its essential inputs also races a count: every set
input decrements one cell, which picks the output (:class:`_CountedBuilder`).
Inputs the table cannot tell apart otherwise decrement a cell a class, tested
in turn (:class:`_ClassedBuilder`).  Or they weigh a signed sum, counted down
in one cell (:class:`_SignedBuilder`).  Where few states read the inputs one
at a time, one loop walks them (:class:`_WalkBuilder`).

Size:
    O(T) characters and O(n) steps. A packed lookup of four-row words races
    the tree from three essential inputs, eight-row words from eight inputs
    ([ablations.packed_words_20261203]); n=10 random 1847: 1,597 chars.
    Constants: n+3 commands; n=8: 102 chars.  n=12 middle band: 631 chars.
    A random table by count over two interleaved classes of six:
    2,397 -> 1,041 chars.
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
    counted_outputs,
    symmetric_outputs,
)
from esolangs.generation.machine import Machine, machine, ranked
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_lookups,
    split_tables,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.decleq.lookup import Lookup, word_bits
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
    tree = _CodeBuilder(reduced, n, essential).build()
    # Symmetric on the essential inputs alone qualifies too; the chains race.
    if _owner_family(reduced, len(essential)):
        owned = _OwnerBuilder(reduced, n, essential).build()
        tree = min(owned, tree, key=len)
    if outputs := counted_outputs(reduced, len(essential)):
        counted = _CountedBuilder(reduced, n, essential, outputs).build()
        tree = min(tree, counted, key=len)
    elif (classed := counted_lookup(input_weights(truth_table, n))) is not None:
        counted = _ClassedBuilder(reduced, n, essential, classed).build()
        tree = min(tree, counted, key=len)
    for signed in signed_lookups(input_weights(truth_table, n)):
        tree = min(tree, _SignedBuilder(reduced, n, essential, signed).build(), key=len)
    for m, first, rest in split_tables(truth_table, n):
        tree = min(tree, _ChainedBuilder(n, essential, m, first, rest).build(), key=len)
    # Four-row words race from three essential inputs: their 19-cell cycle,
    # tiled to reach cell 49, costs 90 chars against 530 for eight-row words.
    widths = [4] if len(essential) >= 3 else []
    if n >= 8 and len(tree) > 2 * (1 << word_bits(n)):
        widths.append(word_bits(n))
    lookups = (Lookup(n, essential, width).emit(reduced) for width in widths)
    best = min((tree, *lookups), key=len)
    if walked := _walked(truth_table, n, essential):
        best = min(best, walked, key=len)
    return best


def _walked(truth_table: str, n: int, essential: list[int]) -> str | None:
    """Return a walk of a state machine over the inputs, or None past 64 states.

    Leading ignored inputs are read first, unused.
    """
    skip = essential[0]
    found = machine(read_at(truth_table, list(range(skip, n)), n), states=64)
    if found is None:
        return None
    return _WalkBuilder(n, skip, found).build()


def _finish(cells: list[int], digit: int) -> str:
    """Make the END target a positive decrement that falls off the image."""
    cells.extend((digit, digit, len(cells)))
    return " ".join(map(str, cells))


def _owner_family(table: str, n: int) -> bool:
    """Recognize strict majority and fixed thresholds 3..6, or their negations."""
    profile = symmetric_outputs(table, n)
    if profile is None:
        return False
    threshold = next((i for i, bit in enumerate(profile) if bit != profile[0]), n + 1)
    return (
        threshold <= n
        and (3 <= threshold <= 6 or threshold == n // 2 + 1)
        and all(bit == profile[-1] for bit in profile[threshold:])
    )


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
        # the operand columns; at most two pad cells.
        self.counter = _READ_BASE + n  # the pass counter, after the read cells
        self.code = -(-(self.counter + 1) // 3) * 3
        self.mem: list[int] = []
        self.ends = [_HALT + 2, _HALT + 8]  # the two END operands, patched last
        # A zero-selector builder has one literal leaf; the helper needs n>=1.
        self.ids = subtree_ids(truth_table) if self.m else [[int(truth_table[0])]]
        self.done: dict[tuple[int, int], int] = {}

    def build(self) -> str:
        """Emit the full program and return it as a space-separated string."""
        self.mem = [0, 0, self.code, -2, _K48, 6, 0, 0, 0, -2, _K49, 12, 0, 0, 0]
        pad = self.code - self.counter - 1
        self.mem += [_ASCII_ZERO, _ASCII_ONE] + [0] * (self.counter - _READ_BASE)
        self.mem += [47] + [0] * pad
        self._emit_preamble()
        self.node(0, 0)
        for addr in self.ends:
            self.mem[addr] = self.pc()
        # ASCII zero is positive on both routes and no longer needed once
        # either print gadget has executed.
        return _finish(self.mem, _K48)

    def emit(self, a: int, b: int, c: int) -> None:
        """Append one ``a b c`` instruction to the cell list."""
        self.mem.extend([a, b, c])

    def pc(self) -> int:
        """Return the address of the next emitted instruction."""
        return len(self.mem)

    def _emit_preamble(self) -> None:
        # Read every input first. I/O targets the next instruction, so
        # SUBBIG's jump-to-c reading runs the same program.
        for rc in self.read_cells:
            self.emit(-1, rc, self.pc() + 3)
        if not self.routes:
            return
        # 47 passes over the essential cells (48/49 -> 1/2), counted down in a
        # cell of 47 that exits the loop on reaching 0.
        top = self.pc()
        for i in self.routes:
            self.emit(self.read_cells[i], self.read_cells[i], 0)
        self.emit(self.counter, self.counter, self.pc() + 6)
        self.emit(0, 0, top)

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


type _Node = tuple[int, int]
type _Target = _Node | int


class _OwnerBuilder(_CodeBuilder):
    """Emit chains owned by one-edge parents for the admitted named families."""

    def node(self, level: int, row: int) -> None:
        """Give each nonconstant node one fall-through parent, if it has one."""
        assert (level, row) == (0, 0)
        graph: dict[_Node, tuple[_Target, _Target]] = {}
        order: list[_Node] = []
        one_children: set[_Node] = set()

        def target(level: int, row: int) -> _Target:
            width = 1 << (self.m - level)
            ident = self.ids[level][row >> (self.m - level)]
            if ident < 2:
                return _OUT_ONE if ident == 1 else _OUT_ZERO
            key = (level, ident)
            if key in graph:
                return key
            order.append(key)
            one = target(level + 1, row + width // 2)
            zero = target(level + 1, row)
            graph[key] = zero, one
            if isinstance(one, tuple):
                one_children.add(one)
            return key

        target(0, 0)
        addresses: dict[_Node, int] = {}
        fixups: list[tuple[int, _Node]] = []
        # Decrementing the required count is injective: each nonconstant
        # one-child has one parent, so these chains are disjoint.
        for chain_start in (key for key in order if key not in one_children):
            key = chain_start
            while True:
                addresses[key] = self.pc()
                zero, one = graph[key]
                rc = self.read_cells[self.routes[key[0]]]
                branch = self.pc()
                self.emit(rc, rc, zero if isinstance(zero, int) else 0)
                if isinstance(zero, tuple):
                    fixups.append((branch + 2, zero))
                if isinstance(one, int):
                    self.emit(0, 0, one)
                    break
                key = one
        for address, key in fixups:
            self.mem[address] = addresses[key]


class _CountedBuilder(_CodeBuilder):
    """Count the set inputs down in one cell and branch on what is left.

    ``x x skip`` passes a 0; ``K K top`` then decrements the counter.  ``K``
    starts at ``h``, the lowest count of the top run of equal outputs, so
    that decrement jumps to the run's gadget once the count reaches ``h``.
    Past the inputs ``K = h - count >= 1``: ``h - 1`` more decrements jump
    in turn for counts ``h - 1`` down to 1, and count 0 is a plain jump.
    Two instructions an input more than a chain of tests, one a low count.
    """

    def __init__(self, truth_table: str, n: int, routes: list[int], outputs: str):
        super().__init__(truth_table, n, routes)
        self.outputs = [_OUT_ONE if bit == "1" else _OUT_ZERO for bit in outputs]

    def node(self, level: int, row: int) -> None:
        """Emit the counting tests, the countdown and the counter cell."""
        assert (level, row) == (0, 0)
        low = self.m
        while low and self.outputs[low - 1] == self.outputs[self.m]:
            low -= 1
        decrements: list[int] = []
        for i in self.routes:
            rc = self.read_cells[i]
            self.emit(rc, rc, self.pc() + 6)
            decrements.append(self.pc())
            self.emit(0, 0, self.outputs[self.m])
        for count in range(low - 1, 0, -1):
            decrements.append(self.pc())
            self.emit(0, 0, self.outputs[count])
        self.emit(0, 0, self.outputs[0])
        counter = self.pc()
        for at in decrements:
            self.mem[at] = self.mem[at + 1] = counter
        self.mem.append(low)  # never run: every path above jumps away


class _SignedBuilder(_CodeBuilder):
    """:class:`_CountedBuilder` over a sum of signed weights.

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


class _ClassedBuilder(_CodeBuilder):
    """Count each class of interchangeable inputs in a cell, then chain tests.

    A class's cell starts one past its size, so counting never empties it.
    Then ``K K next`` jumps for its counts from the highest down, to a chain
    over the next class or a gadget, and the counts left with one answer
    share a plain jump.  Equal subtables are one chain.
    """

    def __init__(
        self, truth_table: str, n: int, routes: list[int], classed: WeightedLookup
    ):
        super().__init__(truth_table, n, routes)
        self.classed = classed

    def node(self, level: int, row: int) -> None:
        """Emit the counting, the chains and the counter cells."""
        assert (level, row) == (0, 0)
        weights, table = self.classed
        spans = sorted({*weights} - {0}, reverse=True)
        uses: dict[int, list[int]] = {span: [] for span in spans}
        for i in self.routes:
            rc = self.read_cells[i]
            self.emit(rc, rc, self.pc() + 6)
            uses[weights[i]].append(self.pc())
            self.emit(0, 0, 0)
        chains: dict[str, int] = {}
        waiting: list[tuple[int, str]] = []

        def aim(at: int, sub: str) -> None:
            """Point the jump at ``at`` to ``sub``'s chain, or its gadget."""
            if len({*sub}) == 1:
                self.mem[at + 2] = _OUT_ONE if sub[0] == "1" else _OUT_ZERO
            else:
                waiting.append((at, sub))

        def split(sub: str) -> tuple[int, list[str]]:
            """Return the heaviest span below ``sub`` and its slices by it."""
            span = next(span for span in spans if span < len(sub))
            return span, [sub[i : i + span] for i in range(0, len(sub), span)]

        def reduced(sub: str) -> str:
            """Drop the classes ``sub`` ignores from its front."""
            while len({*sub}) > 1 and len({*(parts := split(sub)[1])}) == 1:
                sub = parts[0]
            return sub

        todo = [reduced(table)]
        while todo:
            sub = todo.pop()
            if sub in chains:
                continue
            chains[sub] = self.pc()
            span, slices = split(sub)
            parts = [reduced(part) for part in slices]
            low = next(i for i, part in enumerate(parts) if part != parts[0]) - 1
            for part in reversed(parts[low + 1 :]):
                uses[span].append(self.pc())
                self.emit(0, 0, 0)
                aim(self.pc() - 3, part)
            if len({*parts[0]}) > 1 and parts[0] not in chains:
                # Emitted next, so it falls through.
                todo += [*(part for part in parts[1:] if len({*part}) > 1), parts[0]]
                continue
            self.emit(0, 0, 0)
            aim(self.pc() - 3, parts[0])
            todo += [part for part in parts[1:] if len({*part}) > 1]
        for at, sub in waiting:
            self.mem[at + 2] = chains[sub]
        for span in spans:
            counter = self.pc()
            for at in uses[span]:
                self.mem[at] = self.mem[at + 1] = counter
            self.mem.append(weights.count(span) + 1)  # never run


#: Stands for the second tree's address until it is known.
_SECOND = -3


class _ChainedBuilder(_CodeBuilder):
    """A tree leaves the first inputs' bit in a cell; a second tests it last.

    ``rest``'s input 0 is the bit.  The cell starts at 2, a set bit.  A leaf
    answering 1 jumps to the second tree; one answering 0 decrements cell 0,
    not positive by then, into the cell, which jumps there too.
    """

    def __init__(
        self, n: int, essential: list[int], m: int, first: str, rest: str
    ) -> None:
        low = essential_inputs(first, m)
        kept = essential_inputs(rest, n - m + 1)[1:]
        half = len(rest) // 2
        # The bit moves from the rest table's first input to its last.
        swapped = "".join(
            rest[bit * half + row] for row in range(half) for bit in (0, 1)
        )
        order = [*(i - 1 for i in kept), n - m]
        self.trees = (
            (low, read_at(first, low, m)),
            ([*(m + i - 1 for i in kept), n], read_at(swapped, order, n - m + 1)),
        )
        super().__init__(self.trees[0][1], n, essential)
        self.flag = self.counter + 1
        self.code = -(-(self.flag + 1) // 3) * 3
        self.started = False
        #: The first tree's pass instructions by answer, while it is laid out.
        self.passes: dict[int, int] | None = None

    def earlier(self, level: int, row: int) -> int | None:
        """In the first tree a constant's copy is its pass instruction."""
        ident = self.ids[level][row >> (self.m - level)]
        if ident < 2 and self.passes is not None:
            return self.passes.get(ident)
        return super().earlier(level, row)

    def node(self, level: int, row: int) -> None:
        """Lay out the first tree, then the second."""
        if not self.started:
            self.started = True
            self.mem[self.flag] = 2
            self.read_cells.append(self.flag)
            self.passes = {}
            self._tree(*self.trees[0])
            second = self.pc()
            for at in range(self.code, second, 3):
                if self.mem[at + 2] == _SECOND:
                    self.mem[at + 2] = second
            self.passes = None
            self._tree(*self.trees[1])
            return
        ident = self.ids[level][row >> (self.m - level)]
        if ident < 2 and self.passes is not None and ident not in self.passes:
            self.passes[ident] = self.pc()
            self.emit(0, 0 if ident else self.flag, _SECOND)
            return
        super().node(level, row)

    def _tree(self, routes: list[int], table: str) -> None:
        """Lay out one tree testing the cells of ``routes``."""
        self.routes, self.m = routes, len(routes)
        self.ids, self.done = subtree_ids(table), {}
        self.node(0, 0)


class _WalkBuilder:
    """One loop reads the inputs, and a block a state sets the next state.

    The state is the address the dispatch jumps to; a move copies the target's
    into it.  A block writes its move on 0, leaves if the bit is 0, else
    writes its move on 1.  The instruction before each block prints its
    answer, and the walk ends by jumping there: three below the state.  Two
    adjacent ones at n=12: 583 -> 238 chars, 141 more steps an input.
    """

    def __init__(self, n: int, skip: int, found: Machine) -> None:
        self.n, self.skip = n, skip
        moves, self.answers, self.start = ranked(found, lambda state: state)
        self.moves = list(zip(*moves, strict=True))

    def build(self) -> str:
        """Lay out the reads, the loop, the state blocks and their cells."""
        read, count, passes = _READ_BASE, _READ_BASE + 1, _READ_BASE + 2
        code = -(-(passes + 1) // 3) * 3
        mem = [0, 0, code, -2, _K48, 6, 0, 0, 0, -2, _K49, 12, 0, 0, 0]
        mem += [_ASCII_ZERO, _ASCII_ONE, 0, self.n - self.skip + 1, 0]
        mem += [0] * (code - len(mem))
        #: The operands naming each state's address, or a cell holding one more.
        entries: dict[int, list[int]] = {}
        cells: dict[int, list[int]] = {}

        def emit(a: int, b: int, c: int) -> int:
            mem.extend([a, b, c])
            return len(mem) - 3

        def move(to: int) -> None:
            cells.setdefault(to, []).append(emit(0, state, 0))

        for _ in range(self.skip):
            emit(-1, read, len(mem) + 3)
        top = emit(count, count, 0)
        emit(-1, read, len(mem) + 3)
        emit(_K48, passes, 0)  # 47 passes: 48/49 -> 1/2
        shift = emit(read, read, 0)
        emit(passes, passes, len(mem) + 6)
        emit(0, 0, shift)
        state = emit(0, 0, 0) + 2
        entries[self.start] = [state]
        # Past the last input: jump three below the state's block.
        mem[top + 2] = len(mem)
        exit_ = len(mem) + 11
        emit(state, exit_, 0)
        emit(exit_, exit_, 0)
        emit(exit_, exit_, 0)
        emit(0, 0, 0)
        blocks: dict[int, int] = {}
        for at, (zero, one) in enumerate(self.moves):
            emit(0, 0, _OUT_ONE if self.answers[at] else _OUT_ZERO)
            blocks[at] = len(mem)
            if zero == one:
                if zero != at:
                    move(zero)
            elif one == at:
                skip_to = emit(read, read, 0)
                emit(0, 0, top)
                mem[skip_to + 2] = len(mem)
                move(zero)
            else:
                if zero != at:
                    move(zero)
                emit(read, read, top)
                move(one)
            emit(0, 0, top)
        for to, operands in entries.items():
            for operand in operands:
                mem[operand] = blocks[to]
        for to, uses in cells.items():
            for use in uses:
                mem[use] = len(mem)
            mem.append(blocks[to] + 1)
        mem[_HALT + 2] = mem[_HALT + 8] = len(mem)
        return _finish(mem, _K48)


def decleq_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return decleq(request.table)
