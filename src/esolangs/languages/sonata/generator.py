"""Sonata Boolean program generator: a unary row index strips the table.

The input is the initial string.  Through four inputs one rule per minority-answer row
rewrites it to its answer and a constant rule answers the rest; from three inputs an
ignored input is an s-var.  Otherwise a rule with one s-var a bit keeps the essential
bits and appends their table.  Each kept bit doubles the unary index between ``@`` and
``#`` in one rewrite (``_U_U``, or ``_U_Uu`` for a 1), each ``u`` strips a table entry,
and ``@#^x_T->=^x`` leaves the answer.  For a AND NOT b the setup rule is
``%^a^b->^a^b@#0010``.  A symmetric table counts its ones instead, one ``u`` a 1, over
m + 1 entries: AND's is ``%^a^b->^a^b@#001`` ([ablations.symmetric_count]).  Inputs the
table cannot tell apart may count the same way over an entry a count a class, the setup
copying each kept bit its class's weight over.  A negative weight's copies
follow a ``c``, whose rules count a 0.  From m = 7
essential bits an asymmetric table stores one char per row pair: ``0``/``1`` for 00/11,
``a`` for 01 (the answer is the last bit), ``b`` for 10 (its negation); the last
essential bit rides after the table and only the other m - 1 double
([ablations.pair_table]).  From 256 rows a symbol may hold 4 or 8 of them: the other
bits' index finds it, its rule ``c_I->_I@#rows`` writes those rows out, and the bits
kept behind ``!`` index them in turn, one rule a distinct block
([ablations.block_table]).  A table with a constant subtree splits under prefixes of
the leading inputs, when that is shorter; a constant subtree is one ``prefix->=b``
rule, every other its own setup rule and table.  Where the leading inputs
leave only two tables, one index strips a table of which, and its entry
becomes the first bit of another, and so on (:func:`_split`): ``f ^ g ^ h``
over thirds is 242 chars at n=12, 305 as two.

A table that few states answer (:mod:`esolangs.generation.machine`) is rules
that eat one bit each, a marker naming the state (:func:`_walk`; n=12 two
adjacent ones: 130 chars against 711).

Size:
    At most (n + 5)T/2 + 2n + 5 chars from n = 3 through 4, (n + 5)k + 2n + 5
    for k minority rows; (n + 5)T - 1 or less at n = 2. Beyond, the projected table plus
    4n + 80 chars (m <= 6); from m = 7 half the table plus 4n + 80 chars
    and at most 35 of final rules; a quarter plus 4n + 321 from n = 10 and an
    eighth plus 4n + 4,705 from n = 16. n=4 parity:
    72 chars, n=10 random 1847: 617 chars; n=16 zero half: 8,610 chars
    against 12,961 random. Constants: 2n+5 chars (16 at n=2),
    two commands and 8max(n,2)+2 written bits below the name limit.
    At 55,041 inputs the setup uses a mask with a fixed set of variable names.
    First half's count above the second's, twelve inputs: 747 -> 186 chars.

Decisions:
    Halving the table pairwise by a walking cursor (T + 101 chars) was not
    shipped: it transfers a collected rewriting generator step for step.
"""

from collections.abc import Sequence
from string import ascii_letters, digits

from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.lookup import constant_output, symmetric_outputs
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    counted_lookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_lookups,
    split_chains,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: The index rules, then the set-up rules around the table.
# After setup, a remaining bit matches the index rules; otherwise a nonempty
# index matches strip, and an empty one matches final. Those precede setup.
# The two-character result could match a two-input setup again; row rules
# take n = 2, so no input marker is needed ([ablations.drop_input_marker]).
_RULES = "{index}@u_U#^x_T->@_U#_T\n@#^x_T->=^x\n{setup}\n"
_MARKER = "0_I->%0_I\n1_I->%1_I\n"
#: Through this many inputs ``row->=answer`` rules for the minority answer,
#: then the constant program for the other, beat every other route in two
#: steps: all 65,788 nonconstant tables at n = 3, 4 and 19 of 200 random
#: tables at n = 5.  At n = 2 its guarded default loses to one rule a row
#: on the six balanced tables.
_ROW_RULES_TO = 4
#: Doubling the index a bit, or counting its ones.
_DOUBLE = "0_R@_U#_T->_R@_U_U#_T\n1_R@_U#_T->_R@_U_Uu#_T\n"
_COUNT = "0_R@_U#_T->_R@_U#_T\n1_R@_U#_T->_R@_Uu#_T\n"
#: Counting a bit behind ``c`` where it is 0.
_COUNT_CLEAR = "c1_R@_U#_T->_R@_U#_T\nc0_R@_U#_T->_R@_Uu#_T\n"
#: Final rules for the pair symbols ``a`` (01) and ``b`` (10); ``z`` is the
#: last essential bit, which follows the table.
_PAIR_A = "@#a_T^z->=^z\n"
_PAIR_B = "@#b_T0->=1\n@#b_T1->=0\n"
#: Essential bits from which pairs beat the plain table (m = 6: never).
_PAIR_FROM = 7
_PAIR = {"00": "0", "11": "1", "01": "a", "10": "b"}
#: Rows a block symbol may hold, as powers of two, past the pairs.
_BLOCK_BITS = (2, 3)
_BLOCK_FROM = 1 << 8
#: One ahead of each later table of a split: no input, name or rule holds one.
_MARKS = "!?*$;:,."
#: A spent index hands the head symbol to its ``c_I->_I@#rows`` rule.
_UNPACK = "@#^x_T!_I->^x_I\n"
#: Names for the projection's s-vars, one an input.
_NAMES = ascii_letters + digits
# _name would first produce a surrogate at input index 0xD800 - 0x100.
_MASK_FROM = 0xD800 - 0x100 + 1
_MASK_SKIP = 512


def _name(k: int) -> str:
    return _NAMES[k] if k < len(_NAMES) else chr(0x100 + k)


def _walk(found: Machine, n: int) -> str:
    """Return the rules of a state machine that eats one bit a rewrite.

    The state is a marker ahead of the bits left; behind the last bit the
    marker alone is the answer, so no state is named a digit.  The last rule
    marks an input of exactly n characters with the start, so another length
    stays unanswered.
    """
    moves = [
        f"{_block_name(state)}{bit}_T->{_block_name(to)}_T\n"
        for state in range(len(found.answers))
        for bit, row in enumerate(found.moves)
        if (to := row[state]) is not None
    ]
    answers = [
        f"{_block_name(state)}->={int(answer)}\n"
        for state, answer in enumerate(found.answers)
        if answer is not None
    ]
    start = _block_name(found.start)
    bits = "".join("^" + _name(k) for k in range(n))
    # Two s-vars would match the two-character answer again.
    guards = [f"0{bits[2:]}", f"1{bits[2:]}"] if n == 2 else [bits]
    read = "".join(f"{guard}->{start}{guard}\n" for guard in guards)
    return "".join(answers + moves) + read


def sonata(truth_table: str) -> str:
    """Build a Sonata program whose final string ends in ``truth_table[row]``."""
    program = _indexed(truth_table)
    if constant_output(truth_table) is None and (found := machine(truth_table)):
        program = min(program, _walk(found, len(truth_table).bit_length() - 1), key=len)
    return program


def _indexed(truth_table: str) -> str:
    """Return the shortest program that does not walk a state machine."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        if n >= _MASK_FROM:
            return _masked_program(n, [], bit)
        return _constant(n, bit)
    if 2 <= n <= _ROW_RULES_TO:
        return _row_rules(truth_table, n)
    essential = essential_inputs(truth_table, n)
    table = read_at(truth_table, essential, n)
    if n >= _MASK_FROM:
        return _masked_program(n, essential, table)
    if (
        len(essential) >= 2
        and (symmetric := symmetric_outputs(table, len(essential))) is not None
    ):
        # A symmetric table counts its ones over m + 1 entries, never longer
        # than the doubling build ([ablations.symmetric_count]).
        return _program(n, essential, symmetric, _COUNT)
    shipped = (
        _pair_program(n, essential, table)
        if len(essential) >= _PAIR_FROM
        else _program(n, essential, table, _DOUBLE)
    )
    if (classed := counted_lookup(input_weights(truth_table, n))) is not None:
        copies = [k for k, weight in enumerate(classed.weights) for _ in range(weight)]
        counted = _program(n, copies, classed.table, _COUNT)
        shipped = min(shipped, counted, key=len)
    for weights, outputs in signed_lookups(input_weights(truth_table, n)):
        shipped = min(shipped, _signed_program(n, weights, outputs), key=len)
    # A distinct block's rule is at least 14 characters, so 128 rows never pay.
    if len(table) >= _BLOCK_FROM:
        leaf = ("", list(range(n)), essential, table)
        shipped = min(shipped, *_blocked([leaf], []), key=len)
    for chain in split_chains(truth_table, n):
        if len(chain) <= len(_MARKS) + 1:
            shipped = min(shipped, _split(chain, n), key=len)
    folded = _folded(truth_table, n)
    return folded if folded is not None and len(folded) < len(shipped) else shipped


def _constant(n: int, bit: str) -> str:
    """Rewrite any n-character input to ``=bit``."""
    # Only n=2 can match the two-character result again: guard its first bit.
    if n == 2:
        return "".join(f"{guard}^a->={bit}\n" for guard in "01")
    bits = "".join("^" + _name(k) for k in range(n))
    return f"{bits}->={bit}\n"


def _row_rules(truth_table: str, n: int) -> str:
    """Rules for the minority answer's rows, then the constant for the rest.

    The first matching rule rewrites, so an unlisted row falls to the
    constant.  A one-character answer cannot match a rule over two or more
    bits, and the constant's guard keeps ``=b`` unmatched at n = 2.  From
    n = 3 an ignored input is an s-var, so rules cover the projected table;
    at n = 2 an s-var could match ``=b`` and rewrite it forever.
    """
    used = essential_inputs(truth_table, n) if n >= 3 else list(range(n))
    table = read_at(truth_table, used, n)
    minority = "1" if 2 * table.count("1") <= len(table) else "0"

    def pattern(row: int) -> str:
        bits = dict(zip(used, f"{row:0{len(used)}b}", strict=True))
        return "".join(bits.get(slot, "^" + _name(slot)) for slot in range(n))

    rules = "".join(
        f"{pattern(row)}->={bit}\n" for row, bit in enumerate(table) if bit == minority
    )
    program = rules + _constant(n, "10"[minority == "1"])
    if n == 2:
        every = "\n".join(f"{row:02b}->={bit}" for row, bit in enumerate(truth_table))
        program = min(program, every, key=len)
    return program


def _masked_program(n: int, essential: list[int], table: str) -> str:
    """Consume a source mask in lockstep with the input, using fixed names."""
    mask = bytearray(b"0") * n
    for bit in essential:
        mask[bit] = ord("1")
    skip = ""
    if n - len(essential) >= _MASK_SKIP:
        # Skip runs of ignored bits with a fixed, UTF-8-safe set of names.
        names = "".join("^" + chr(0x100 + k) for k in range(_MASK_SKIP))
        zeros = "0" * _MASK_SKIP
        skip = f"!{names}_R&{zeros}_M@_U#_T->!_R&_M@_U#_T\n"
    return (
        skip
        + "!^a_R&0_M@_U#_T->!_R&_M@_U#_T\n"
        + "!0_R&1_M@_U#_T->!_R&_M@_U_U#_T\n"
        + "!1_R&1_M@_U#_T->!_R&_M@_U_Uu#_T\n"
        + "!&@u_U#^x_T->!&@_U#_T\n"
        + "!&@#^x_T->=^x\n"
        + f"%_I->!_I&{mask.decode('ascii')}@#{table}\n"
        + _MARKER
    )


def _pair_program(n: int, essential: list[int], table: str) -> str:
    """Return the rules storing ``table`` as one char per row pair."""
    symbols = "".join(_PAIR[table[i : i + 2]] for i in range(0, len(table), 2))
    bits = "".join("^" + _name(k) for k in range(n))
    kept = "".join("^" + _name(k) for k in essential[:-1])
    setup = f"{bits}->{kept}@#{symbols}^{_name(essential[-1])}"
    final = (_PAIR_A if "a" in symbols else "") + (_PAIR_B if "b" in symbols else "")
    return _RULES.format(index=_DOUBLE, setup=setup).replace(
        "@#^x_T->=^x\n", final + "@#^x_T->=^x\n"
    )


#: ``(prefix, positions after it, essential positions, table)`` of one setup.
type _Leaf = tuple[str, list[int], list[int], str]


def _blocked(leaves: list[_Leaf], constants: list[str]) -> list[str]:
    """Return programs storing every leaf at 4 and at 8 rows a symbol.

    The last ``k`` essential bits ride behind ``!``.  Once the other bits'
    index is spent, :data:`_UNPACK` leaves the head symbol before them, and
    its rule turns it into a table of its rows that those bits index as any
    other: one rule a distinct block.
    """
    made = []
    for k in _BLOCK_BITS:
        names: dict[str, str] = {}
        setups = []
        for prefix, after, used, table in leaves:
            stored = table
            kept = [f"^{_name(i)}" for i in used]
            if len(used) > k:
                blocks = [table[i : i + (1 << k)] for i in range(0, len(table), 1 << k)]
                for block in dict.fromkeys(blocks):
                    names.setdefault(block, _block_name(len(names)))
                stored = "".join(map(names.__getitem__, blocks))
                stored += "!" + "".join(kept[-k:])
                kept = kept[:-k]
            bits = prefix + "".join(f"^{_name(i)}" for i in after)
            setups.append(f"{bits}->{''.join(kept)}@#{stored}\n")
        unpack = _UNPACK + "".join(
            f"{name}_I->_I@#{block}\n" for block, name in names.items()
        )
        head = _RULES.format(index=_DOUBLE, setup="").rstrip("\n") + "\n"
        final = "@#^x_T->=^x\n"
        head = head.replace(final, unpack + final)
        made.append(head + "".join(constants) + "".join(setups))
    return made


def _block_name(k: int) -> str:
    """Return a symbol no input bit or rule marker can be."""
    return ascii_letters[k] if k < len(ascii_letters) else chr(0x100 + k)


def _folded(truth_table: str, n: int) -> str | None:
    """Rules for a table split at its constant subtrees, or None.

    A subtree under a prefix of the leading inputs is one rule: a constant
    one rewrites to its answer, any other sets up its own table over its
    essential inputs (pairs from seven).  Prefixes are disjoint, so rule
    order is free; the shared index and final rules come first.  A node
    splits where its halves' estimated rules are shorter than its own.
    """
    constant = constant_span_test(truth_table)

    def dense(span: int, depth: int) -> int:
        rest = n - depth
        stored = span // 2 + 2 if rest >= _PAIR_FROM else span
        return depth + 4 * rest + 5 + stored

    def plan(start: int, depth: int) -> tuple[int, list[tuple[int, int]]]:
        span = len(truth_table) >> depth
        if constant(start, start + span):
            return depth + 2 * (n - depth) + 5, [(start, depth)]
        whole = dense(span, depth)
        if span <= 2:
            return whole, [(start, depth)]
        low, lows = plan(start, depth + 1)
        high, highs = plan(start + span // 2, depth + 1)
        if low + high < whole:
            return low + high, lows + highs
        return whole, [(start, depth)]

    _, nodes = plan(0, 0)
    if len(nodes) == 1:
        return None
    rules = []
    pairs = set()
    leaves: list[_Leaf] = []
    constants = []
    for start, depth in nodes:
        span = len(truth_table) >> depth
        sub = truth_table[start : start + span]
        prefix = f"{start >> (n - depth):0{depth}b}" if depth else ""
        bits = prefix + "".join("^" + _name(k) for k in range(depth, n))
        if constant(start, start + span):
            rules.append(f"{bits}->={sub[0]}\n")
            constants.append(rules[-1])
            continue
        used = [depth + k for k in essential_inputs(sub, n - depth)]
        table = read_at(sub, [k - depth for k in used], n - depth)
        leaves.append((prefix, list(range(depth, n)), used, table))
        if len(used) >= _PAIR_FROM:
            symbols = "".join(_PAIR[table[i : i + 2]] for i in range(0, len(table), 2))
            pairs |= set(symbols)
            kept = "".join("^" + _name(k) for k in used[:-1])
            rules.append(f"{bits}->{kept}@#{symbols}^{_name(used[-1])}\n")
        else:
            kept = "".join("^" + _name(k) for k in used)
            rules.append(f"{bits}->{kept}@#{table}\n")
    final = (_PAIR_A if "a" in pairs else "") + (_PAIR_B if "b" in pairs else "")
    head = _RULES.format(index=_DOUBLE, setup="").replace(
        "@#^x_T->=^x\n", final + "@#^x_T->=^x\n"
    )
    program = head.rstrip("\n") + "\n" + "".join(rules)
    if sum(len(table) for *_, table in leaves) < _BLOCK_FROM:
        return program
    return min(program, *_blocked(leaves, constants), key=len)


def _signed_program(n: int, weights: Sequence[int], outputs: str) -> str:
    """Count each bit its weight over, ``c`` before a negated one."""
    bits = "".join("^" + _name(k) for k in range(n))
    kept = "".join(
        ("c^" if weight < 0 else "^") + _name(k)
        for k, weight in enumerate(weights)
        for _ in range(abs(weight))
    )
    index = _COUNT + (_COUNT_CLEAR if min(weights) < 0 else "")
    return _RULES.format(index=index, setup=f"{bits}->{kept}@#{outputs}")


def _split(chain: tuple[str, ...], n: int) -> str:
    """Return the rules indexing each table, its entry first in the next.

    The inputs of later tables wait after the first, a mark ahead of each
    table's; once an index is spent, the head entry moves before them and the
    next table follows.
    """
    tables, held, done = [], [], 0
    for at, table in enumerate(chain):
        k = len(table).bit_length() - 1
        used = essential_inputs(table, k)
        tables.append(read_at(table, used, k))
        # Past the first table, variable 0 is the bit before it.
        held.append("".join("^" + _name(done + i - bool(at)) for i in used[bool(at) :]))
        done += k - bool(at)
    bits = "".join("^" + _name(k) for k in range(n))
    marks = _MARKS[: len(chain) - 1]
    waiting = "".join(map("".join, zip(marks, held[1:], strict=True)))
    setup = f"{bits}->{held[0]}@#{tables[0]}{waiting}"
    onward = ""
    for at, table in enumerate(tables[1:]):
        keep = f"{marks[at + 1]}_Z" if at + 1 < len(marks) else ""
        onward += f"@#^x_T{marks[at]}_Y{keep}->^x_Y@#{table}{keep}\n"
    final = "@#^x_T->=^x\n"
    return _RULES.format(index=_DOUBLE, setup=setup).replace(final, onward + final)


def _program(n: int, essential: list[int], table: str, index: str) -> str:
    """Return the rules for ``table`` indexed by ``index`` over ``essential``."""
    # One s-var a bit, so input of another length halts unanswered; the
    # right side keeps the essential bits.
    bits = "".join("^" + _name(k) for k in range(n))
    kept = "".join("^" + _name(k) for k in essential)
    setup = f"{bits}->{kept}@#{table}"
    return _RULES.format(index=index, setup=setup)


def sonata_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return sonata(request.table)
