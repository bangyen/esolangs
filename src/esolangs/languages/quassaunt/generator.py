"""Quassaunt Boolean generator: shared residuals and one definition-store loop.

Every input depth reads once. Node bodies either read and choose a child
or supply both child IDs to a shared dispatcher. Globals use frequency-ranked
base-89 names; ``[]`` holds ``{1}``. The generator uses the shorter spelling.

A helper stores the queued name/body/key triples, then an empty dummy key
selects the root. Constants read and print directly. The packed route also runs
on the essential inputs alone, reading each ignored one into a dead local: 28
chars at n=8 against 198 for a real one. A projection is its one read left on
the stack, every later read a dead local. Ignored reads that open any program
stay on the stack instead: nothing pops below them. A table of few rows by
weight is its answers as one string: each set input drops its weight in
characters and ``%%Head`` answers. Inputs the table cannot tell apart share a
weight, so a symmetric table is n + 1 answers. Where the leading inputs leave
only two tables, one such string finds which and a second is dropped on that
bit (:func:`_split`), and so on down a chain (three random 5-input tables
xored: 3,153 -> 1,888 chars).  A table that at most 127 states answer also runs
them as records (:func:`_walked`; two adjacent ones at n=12: 2,005 -> 1,401
chars).

Size:
    O(T) size and construction: base-16 chunks from n=4, each a global
    named by its high input bits, and base-256 ones from n=12. n=10 random
    1847: 1,926 chars, n=10 parity: 346 chars. n=12 random 1847: 3,127
    chars, n=14: 5,147 chars.
    Constants use 12n + 20 chars and n + 2 commands; n=8 zero: 116 chars.

Decisions:
    The store loop trades more executed words and workspace for source size
    ([ablations.word_economy]). One record stores both child IDs
    ([ablations.transition_records]). Weighted tails beat every tree and
    chunk route below seven random inputs ([ablations.weighted_tails]).
"""

from collections import Counter
from collections.abc import Sequence
from math import isqrt
from typing import NamedTuple

from esolangs.generation.helpers import _validate_truth_table, short_name, subtree_ids
from esolangs.generation.lookup import de_bruijn
from esolangs.generation.machine import Machine
from esolangs.generation.projection import (
    SignedSum,
    SplitLookup,
    chained_lookups,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.tape_walk import walks
from esolangs.generation.token_balance import CELL_ASPECT, balanced_token_width
from esolangs.generation.wrap import wrap_space_delimited
from esolangs.runtime._program import Program


class _Node(NamedTuple):
    kind: str
    bit: int
    children: tuple[str, ...]


# Exclude code separators/brackets, helper-name '_' and reserved [Whitespace].
_ALPHABET = "".join(chr(i) for i in range(33, 127) if chr(i) not in "?[]_W")


def _graph(table: str, n: int) -> dict[str, _Node]:
    """Reachable residuals, retaining one read for every input depth."""
    ids = subtree_ids(table)

    def key(depth: int, slot: int) -> str:
        sub = ids[depth][slot]
        return "zo"[sub] + str(depth) if sub < 2 else str(sub)

    nodes: dict[str, _Node] = {}
    frontier = {0}
    for depth in range(n + 1):
        below: set[int] = set()
        for slot in sorted(frontier):
            here = key(depth, slot)
            if here in nodes:
                continue
            sub = ids[depth][slot]
            zero, one = 2 * slot, 2 * slot + 1
            if depth == n:
                node = _Node("leaf", sub, ())
            elif sub < 2 or ids[depth + 1][zero] == ids[depth + 1][one]:
                node = _Node("chain", sub, (key(depth + 1, zero),))
                below.add(zero)
            else:
                node = _Node("branch", sub, (key(depth + 1, zero), key(depth + 1, one)))
                below.update((zero, one))
            nodes[here] = node
        frontier = below
    return nodes


def _dense_names(nodes: dict[str, _Node], *, records: bool = False) -> dict[str, str]:
    """Assign the shortest names to the most frequent references; ties stay stable."""
    counts = Counter(
        {key: 1 for key, node in nodes.items() if not records or node.kind != "leaf"}
    )
    counts[next(iter(nodes))] += 1
    for node in nodes.values():
        children = (
            node.children * 2 if records and node.kind == "chain" else node.children
        )
        counts.update(child for child in children if child in counts)
    return {
        key: short_name(rank, _ALPHABET)
        for rank, key in enumerate(sorted(counts, key=lambda key: -counts[key]))
    }


def _code(name: str, *, fillers: bool = False) -> str:
    """Obtain singleton code, using two explicit fillers only at startup."""
    return ("@@?@@?" if fillers else "") + f"@@[{name}]?%%Obtain?@@?%%Concatenateall"


def _node_body(node: _Node, names: dict[str, str]) -> str:
    """Read once and tail-call the selected child, or print at a leaf."""
    if node.kind == "leaf":
        return f"@@{node.bit}?%%Printtoconsole"
    if node.kind == "chain":
        return "%%Inputchar?" + _code(names[node.children[0]]) + "?%%Evaluatereplace"
    zero, one = (names[child] for child in node.children)
    return (
        f"@@@@[{zero}]?%%Inputchar?%%Empty?%%Makecontain?@@@@[{one}]?"
        "@@[]?%%Obtain?%%Ifdisjoint?%%Obtain?@@?%%Concatenateall?%%Evaluatereplace"
    )


def _store_loop(root: str) -> str:
    """Store a triple; its empty dummy key selects the root after the last triple."""
    return (
        "@@d?%%Swap?%%Empty?%%Makecontain?%%Store?%%Empty?%%Makecontain?%%Store?"
        "@@?@@?@@@@[_s]?@@d?%%Obtain?@@@@[" + root + "]?@@?%%Empty?%%Makecontain?"
        "%%Ifdisjoint?%%Obtain?@@?%%Concatenateall?%%Evaluatereplace"
    )


def _call_words(name: str) -> str:
    return _code(name, fillers=True).replace("?", " ") + " %%Evaluate"


def _stored(root: str, definitions: list[tuple[str, str]], *, fillers: int = 0) -> str:
    """Store all definitions and evaluate the root body.

    A triple is name, body, marker; the loop only tests the marker against
    the empty dummy, so one character serves every definition.
    """
    return " ".join(
        (
            "@@[_s] @@" + _store_loop(root) + " %%Empty %%Makecontain %%Store",
            "@@ " * fillers + "@@[_x] @@ @@",
            *(f"@@{key} @@{body} @@!" for key, body in definitions),
            _call_words("_s"),
        )
    )


# Evaluate the record to push the children, then swap them on zero. The final
# singleton concatenation takes the selected name and discards its sibling.
_RECORD_STEP = (
    "@@?%%Swap?@@?%%Swap?@@?%%Swap?%%Obtain?@@?%%Concatenateall?%%Evaluate?"
    "@@%%Swap?%%Inputchar?%%Empty?%%Makecontain?@@?@@[]?%%Obtain?%%Ifdisjoint?"
    "%%Empty?%%Makecontain?@@?%%Concatenateall"
)


def _record_program(nodes: dict[str, _Node], n: int) -> str:
    """Store one record per internal state and run the shared dispatcher n times."""
    names = _dense_names(nodes, records=True)
    root = names[next(iter(nodes))]
    definitions = []
    for key, node in nodes.items():
        if node.kind == "leaf":
            continue
        children = node.children * 2 if node.kind == "chain" else node.children
        body = "?".join(
            f"@@{nodes[child].bit}"
            if nodes[child].kind == "leaf"
            else f"@@[{names[child]}]"
            for child in children
        )
        definitions.append((f"[{names[key]}]", body))
    definitions.extend(
        (("[]", "1"), ("[_root]", f"@@[{root}]"), ("[_step]", _RECORD_STEP))
    )
    return (
        _stored("_root", definitions)
        + (" " + _call_words("_step")) * n
        + " %%Printtoconsole"
    )


def _walked(found: Machine, used: set[int], n: int) -> str:
    """Run a state machine on the record dispatcher, then look up the answer.

    A state is a record of its two moves; its answer is the global named
    ``[a`` then the state's name, joined under it once the inputs are read.
    """
    names = [f"[{short_name(at, _ALPHABET)}]" for at in range(len(found.answers))]
    definitions = []
    for name, zero, one, answer in zip(names, *found.moves, found.answers, strict=True):
        moves = [name if to is None else names[to] for to in (zero, one)]
        definitions.append((name, "?".join(f"@@{move}" for move in moves)))
        definitions.append((f"[a{name}", str(int(bool(answer)))))
    definitions.extend(
        (("[]", "1"), ("[_root]", f"@@{names[found.start]}"), ("[_step]", _RECORD_STEP))
    )
    return (
        "@@ @@? @@[a "
        + _stored("_root", definitions)
        + "".join(
            " " + (_call_words("_step") if at in used else _DISCARD) for at in range(n)
        )
        + " %%Concatenate %%Obtain @@? %%Concatenateall %%Printtoconsole"
    )


def _hex_chunk(bits: str) -> str:
    """Encode a 4k-bit string as k lowercase hex characters."""
    return "".join(
        "0123456789abcdef"[int(bits[i : i + 4], 2)] for i in range(0, len(bits), 4)
    )


#: One symbol per byte, the characters just past Latin-1.
_BYTE_BASE = 0x100


def _value(name: str) -> str:
    """Code pushing the string stored in ``name``."""
    return f"@@?@@?@@{name}?%%Obtain?@@?%%Concatenateall"


def _bind(name: str) -> str:
    """Code storing the string on the stack as the local ``name``."""
    return f"@@{name}?%%Swap?%%Empty?%%Makecontain?%%Store"


#: A root body binding the global ``[c]`` of each symbol ``c`` in the string
#: on the stack to what is left of the string below, both losing a character
#: a round; after the last symbol it opens a chunk's name.
_BIND_BYTES = "?".join(
    (
        _bind("a"),
        _bind("p"),
        f"@@[?{_value('a')}?%%Head?%%Concatenate?@@]?%%Concatenate",
        "@@p?%%Obtain?%%Store",
        f"{_value('p')}?%%Tail?{_value('a')}?%%Tail",
        _value("[_root]"),
        f"@@{chr(_BYTE_BASE + 255)}?%%Empty?%%Makecontain",
        "@@@@[?@@a?%%Obtain?%%Ifdisjoint",
    )
)


def _byte_chunk(bits: str, places: dict[str, int]) -> str:
    """Encode an 8k-bit string as the k symbols whose strings open with its bytes."""
    return "".join(
        chr(_BYTE_BASE + places[bits[i : i + 8]]) for i in range(0, len(bits), 8)
    )


_INLINE = 3


def _tails(k: int) -> str:
    """Code dropping ``2^k`` characters.

    Inline through 2^3 tails (55 chars against a 50-char call), a stored
    ``_t{k}`` above.
    """
    if k <= _INLINE:
        return "?".join(["%%Tail"] * (1 << k))
    return _code(f"_t{k}", fillers=True) + "?%%Evaluate"


def _packed_hex(
    truth_table: str,
    n: int,
    essential: Sequence[int] = (),
    width: int = 0,
    *,
    named: bool = False,
    octets: bool = False,
) -> str:
    """Pack 2^b-bit chunks as hex strings and index with doubling %%Tail steps.

    ``named`` selects a chunk by the global named for its high input bits,
    read straight into the name; otherwise a tree of stored records reads
    them and shares equal subtrees.  ``truth_table`` indexes the
    ``essential`` inputs of a ``width``-input row, if given; each other
    input is read and stored as a dead local, leaving the stack as it was.
    ``octets`` packs eight bits a symbol: a loop binds each symbol to the rest
    of a de Bruijn string from its byte's place on.
    """
    if named:
        # Each high bit read into the name saves a ~110-char tail read and
        # doubles the 2^h globals; h is the size optimum at n=4..20 on
        # random tables, every table agreeing (hex is T/4 at any split).
        high = min(4, (n - 1) // 3 + 1)
        b = n - high
    else:
        # Eight chunks through n = 8, then sixteen: on random tables sixteen
        # is 6 chars smaller from n = 9 and larger below.
        b = n - 3 - (n > 8)
        high = n - b
    chunk_size = 1 << b
    blocks = [
        truth_table[i : i + chunk_size] for i in range(0, len(truth_table), chunk_size)
    ]
    digit = 3 if octets else 2
    if octets:
        sequence = de_bruijn(8)
        places = {sequence[i : i + 8]: i for i in range(256)}
        chunks = [_byte_chunk(block, places) for block in blocks]
    else:
        chunks = [_hex_chunk(block) for block in blocks]
    definitions = (
        [(f"[{i:0{high}b}]", chunk) for i, chunk in enumerate(chunks)]
        if named
        else _chunk_tree(truth_table, high, chunks)
    )

    # Hex nibble lookup: [_0]..[_f] -> 4-bit string ('_' is outside _ALPHABET).
    if not octets:
        definitions.extend((f"[_{val:x}]", f"{val:04b}") for val in range(16))
    definitions.extend(
        (f"[_t{k}]", f"{_tails(k - 1)}?{_tails(k - 1)}")
        for k in range(_INLINE + 1, b - digit)
    )

    def cond_tail(k: int) -> str:
        return (
            f"@@ %%Inputchar %%Empty %%Makecontain @@{_tails(k)} @@[] %%Obtain"
            " %%Ifdisjoint"
        )

    decode = (
        f"%%Head @@[{'' if octets else '_'} %%Swap %%Concatenate @@] %%Concatenate "
        "%%Obtain @@? %%Concatenateall"
    )
    if named:
        definitions.extend((("[]", "1"), ("[_root]", _BIND_BYTES if octets else "@@[")))
        reads = ["%%Inputchar %%Concatenate"] * high
        reads[-1] += " @@] %%Concatenate %%Obtain @@? %%Concatenateall"
    else:
        definitions.append(("[_step]", _RECORD_STEP))
        reads = [_call_words("_step")] * high
    reads += [cond_tail(k) for k in range(b - digit - 1, -1, -1)]
    reads[-1] += " " + decode
    reads += [cond_tail(k) for k in range(digit - 1, -1, -1)]
    if essential:
        at = dict(zip(essential, reads, strict=True))
        reads = [at.get(position, _DISCARD) for position in range(width)]
    # Fillers for two %%Concatenateall; the loop leaves its two strings as one.
    start = "@@ @@? " * (named and not octets) + "@@ @@? "
    if octets:
        symbols = "".join(chr(_BYTE_BASE + i) for i in range(256))
        start += f"@@{sequence} @@{symbols} "
    return (
        start
        + _stored("_root", definitions)
        + "".join(" " + read for read in reads)
        + " %%Head %%Printtoconsole"
    )


def _chunk_tree(
    truth_table: str, high: int, chunks: list[str]
) -> list[tuple[str, str]]:
    """Records for the reduced tree over the 2^high chunks, its root in ``[_root]``."""
    ids = subtree_ids(truth_table)[: high + 1]
    dag_nodes: dict[tuple[int, int], tuple[tuple[int, int], tuple[int, int]]] = {}
    dag_frontier: set[tuple[int, int]] = {(0, ids[0][0])}
    slot_for: dict[tuple[int, int], int] = {(0, ids[0][0]): 0}
    for depth in range(high):
        nxt: set[tuple[int, int]] = set()
        for key in sorted(dag_frontier):
            slot = slot_for[key]
            z_key = (depth + 1, ids[depth + 1][2 * slot])
            o_key = (depth + 1, ids[depth + 1][2 * slot + 1])
            dag_nodes[key] = (z_key, o_key)
            slot_for.setdefault(z_key, 2 * slot)
            slot_for.setdefault(o_key, 2 * slot + 1)
            if depth + 1 < high:
                nxt.update((z_key, o_key))
        dag_frontier = nxt

    counts: Counter[tuple[int, int]] = Counter(dict.fromkeys(dag_nodes, 1))
    counts[(0, ids[0][0])] += 1
    for z_key, o_key in dag_nodes.values():
        if z_key in counts:
            counts[z_key] += 1
        if o_key in counts:
            counts[o_key] += 1
    names = {
        key: short_name(rank, _ALPHABET)
        for rank, key in enumerate(sorted(counts, key=lambda k: -counts[k]))
    }
    definitions: list[tuple[str, str]] = []
    for key, (z_key, o_key) in dag_nodes.items():
        if key[0] == high - 1:
            body = f"@@{chunks[slot_for[z_key]]}?@@{chunks[slot_for[o_key]]}"
        else:
            body = f"@@[{names[z_key]}]?@@[{names[o_key]}]"
        definitions.append((f"[{names[key]}]", body))
    definitions.extend((("[]", "1"), ("[_root]", f"@@[{names[(0, ids[0][0])]}]")))
    return definitions


#: Reads an ignored input and stores it as a dead local: the stack is kept.
_DISCARD = "%%Inputchar %%Empty %%Store"
_DISCARD_CODE = _DISCARD.replace(" ", "?")

#: Runs the code of the global named under the answers, in this frame's place.
_NEXT = "%%Swap?@@?%%Swap?@@?%%Swap?%%Obtain?@@?%%Concatenateall?%%Evaluatereplace"
#: Its last name: the error message starts as the empty set, which joins
#: to empty code, so control falls back to the top level.
_LAST = "##Errormessage"


def _step(tail: str | None, bit: str = "1") -> str:
    """Code reading an input, running ``tail`` on the answers if it is ``bit``.

    ``None`` takes the tail from under the answers instead: code run by an
    ``%%If`` splits on ``?``, so a body can spell one word of it and no more.
    """
    reads = (
        "%%Swap?@@?%%Swap?%%Inputchar?%%Empty?%%Makecontain?%%Swap"
        if tail is None
        else f"@@?%%Inputchar?%%Empty?%%Makecontain?@@{tail}"
    )
    return f"{reads}?@@{bit}?%%Empty?%%Makecontain?%%Ifdisjoint?{_NEXT}"


def _tailed(lookup: SignedSum) -> str:
    """Return the program dropping each set input's weight from the answers.

    The answers by index stand on the stack; a stored step reads an input,
    drops its weight in characters on a 1, and runs the step the next name
    on the stack holds, so ``%%Head`` is the index's answer.  Weights of 1
    are a step that spells its ``%%Tail``; any other is code pushed with
    the name.  Ignored inputs before the first weighed one are bare reads, those
    after the last are swapped under the answers.  Majority at n=12: 2,485 -> 358 chars.
    """
    weights, _, answers = lookup
    live = [i for i, weight in enumerate(weights) if weight]
    middle = weights[live[0] : live[-1] + 1]
    if set(middle) <= {0, 1}:
        bodies = {1: ("[]", _step("%%Tail")), 0: ("[0]", f"{_DISCARD_CODE}?{_NEXT}")}
        names = [bodies[weight][0] for weight in middle]
        stores = [bodies[weight] for weight in sorted(set(middle), reverse=True)]
        items = [f"@@{name}" for name in reversed(names[1:])]
    else:
        # A negative weight's step runs its tail on a 0.
        names = ["[]" if weight >= 0 else "[0]" for weight in middle]
        stores = [("[]", _step(None))] * ("[]" in names)
        stores += [("[0]", _step(None, "0"))] * ("[0]" in names)
        # Each step's tail lies on the name of the step after it.
        items = [
            f"@@{name} @@" + "?".join(["%%Tail"] * abs(weight))
            for name, weight in zip(
                [_LAST, *reversed(names[1:])], reversed(middle), strict=True
            )
        ]
        items[0] = items[0].removeprefix(f"@@{_LAST} ")
    return " ".join(
        (
            *["%%Inputchar"] * live[0],
            *(
                f"@@{name} @@{body} %%Empty %%Makecontain %%Store"
                for name, body in stores
            ),
            f"@@{_LAST}",
            *items,
            f"@@{answers}",
            _call_words(names[0][1:-1]),
            # Every input is read before the print: a late one goes under.
            *["%%Inputchar %%Swap"] * (len(weights) - 1 - live[-1]),
            "%%Head %%Printtoconsole",
        )
    )


def _dropping(count: int, stored: set[int]) -> str:
    """Code dropping ``count`` characters, sixteen or more by stored calls."""
    calls = []
    while count >= 16:
        k = count.bit_length() - 1
        stored.update(range(4, k + 1))
        calls.append(_call_words(f"_t{k}").replace(" ", "?"))
        count -= 1 << k
    return "?".join(calls + ["%%Tail"] * count)


def _stage(weights: Sequence[int], answers: str, stored: set[int]) -> tuple[str, str]:
    """Return what to push for :func:`_tailed`'s steps, and the call of the first.

    ``weights`` run from the first weighed input to the last; an unweighed
    one between is a step that drops nothing.
    """
    names = ["[]" if weight >= 0 else "[0]" for weight in weights]
    items = [f"@@{_LAST}"]
    for name, weight in zip(
        [_LAST, *reversed(names[1:])], reversed(weights), strict=True
    ):
        items += [f"@@{name}", f"@@{_dropping(abs(weight), stored)}"]
    del items[1]
    return " ".join([*items, f"@@{answers}"]), _call_words(names[0][1:-1])


def _split(splits: Sequence[SplitLookup]) -> str:
    """Drop to a bit, then drop on it from the next string of answers, in turn.

    Every stage's strings are pushed first, the later ones underneath
    (:func:`~esolangs.generation.projection.chained_lookups`).  An ignored
    input outside a stage is a dead local, leaving the stack as it is.
    """
    lookups = [split.first for split in splits] + [splits[-1].second]
    live = [[i for i, weight in enumerate(each.weights) if weight] for each in lookups]
    stored: set[int] = set()
    pushes, calls = [], []
    for lookup, read in reversed(list(zip(lookups, live, strict=True))):
        weights = lookup.weights[read[0] : read[-1] + 1]
        items, call = _stage(weights, lookup.table, stored)
        pushes.append(items)
        calls.append(call)
    calls.reverse()
    run = [calls[0]]
    for split, before, after, call in zip(
        splits, live[:-1], live[1:], calls[1:], strict=True
    ):
        bit = "1" if split.state > 0 else "0"
        # The set of the bit goes above an empty string, the code it runs else.
        drop = _dropping(abs(split.state), stored)
        test = (
            f"%%Head %%Empty %%Makecontain @@ %%Swap @@{drop}"
            f" @@{bit} %%Empty %%Makecontain %%Ifdisjoint"
        )
        run += [*[_DISCARD] * (after[0] - before[-1] - 1), test, call]
    codes = [("[]", _step(None)), ("[0]", _step(None, "0"))]
    for k in sorted(stored):
        half = _dropping(1 << (k - 1), set())
        codes.append(
            (f"[_t{k}]", "?".join(["%%Tail"] * 16) if k == 4 else f"{half}?{half}")
        )
    stores = [
        f"@@{name} @@{body} %%Empty %%Makecontain %%Store" for name, body in codes
    ]
    return " ".join(
        (
            *[_DISCARD] * live[0][0],
            *stores,
            *pushes,
            *run,
            *[_DISCARD] * (len(lookups[-1].weights) - 1 - live[-1][-1]),
            "%%Head %%Printtoconsole",
        )
    )


def quassaunt(truth_table: str) -> str:
    """Build a Quassaunt program printing ``truth_table[row]`` for the inputs."""
    return _keep_leading_reads(_quassaunt(truth_table))


def _keep_leading_reads(program: str) -> str:
    """Leave the ignored reads that open the program on the stack.

    Nothing pops below the first value the rest of the program pushes, so
    a dead local there only spends ``%%Empty %%Store``; one after a kept
    read would sit on top of it.
    """
    count = 0
    while program.startswith(_DISCARD + " ", count * (len(_DISCARD) + 1)):
        count += 1
    rest = program[count * (len(_DISCARD) + 1) :]
    return "%%Inputchar " * count + rest


def _quassaunt(truth_table: str) -> str:
    """Return the shortest candidate, every ignored read a dead local."""
    n = _validate_truth_table(truth_table)
    if truth_table.count(truth_table[0]) == len(truth_table):
        return "%%Inputchar " * n + f"@@{truth_table[0]} %%Printtoconsole"
    essential = essential_inputs(truth_table, n)
    if read_at(truth_table, essential, n) == "01":
        # A projection leaves its input's character on the stack for the
        # print and stores every other one as a dead local.
        reads = ["%%Inputchar" if i in essential else _DISCARD for i in range(n)]
        return " ".join(reads) + " %%Printtoconsole"
    nodes = _graph(truth_table, n)
    names = _dense_names(nodes)
    root = names[next(iter(nodes))]
    definitions = [
        (f"[{names[key]}]", _node_body(node, names)) for key, node in nodes.items()
    ]
    definitions.append(("[]", "1"))
    inline = _stored(root, definitions, fillers=2 * n)
    candidates = [inline, _record_program(nodes, n)]
    if n >= 7:
        candidates.append(_packed_hex(truth_table, n))
    if n >= 4:
        candidates.append(_packed_hex(truth_table, n, named=True))
    if len(essential) >= 12:
        # The loop and its strings cost 900 characters, and save T/8.
        rows = read_at(truth_table, essential, n)
        u = len(essential)
        candidates.append(_packed_hex(rows, u, essential, n, named=True, octets=True))
    if 4 <= len(essential) < n:
        rows = read_at(truth_table, essential, n)
        u = len(essential)
        if u >= 7:
            candidates.append(_packed_hex(rows, u, essential, n))
        candidates.append(_packed_hex(rows, u, essential, n, named=True))
    lookup = input_weights(truth_table, n, essential=essential)
    plain = SignedSum(lookup.weights, 0, lookup.table)
    for counted in [*signed_sums(lookup), plain]:
        # A weight is seven characters a unit at least.
        if 7 * sum(map(abs, counted.weights)) < min(map(len, candidates)):
            candidates.append(_tailed(counted))
    candidates += map(_split, chained_lookups(lookup, lambda stage: len(stage.table)))
    candidates += [_walked(*walk, n) for walk in walks(truth_table, n)]
    return min(candidates, key=len)


def _cut(word: str, limit: int) -> list[str]:
    """Cut a ``@@`` word at ``?`` into ``%%Concatenate``-joined pieces."""
    if not word.startswith("@@") or len(word) <= limit:
        return [word]
    parts = word[2:].split("?")
    pieces: list[str] = []
    here = ""
    for i, part in enumerate(parts):
        text = part + "?" * (i < len(parts) - 1)
        # A packed chunk has no "?"; its pieces rejoin the same text.
        for piece in (text[j : j + limit] for j in range(0, len(text), limit)):
            if here and len(here) + len(piece) > limit:
                pieces.append(here)
                here = piece
            else:
                here += piece
    pieces.append(here)
    out = ["@@" + pieces[0]]
    for piece in pieces[1:]:
        out += ["@@" + piece, "%%Concatenate"]
    return out


#: Fixed limit for compact programs: an uncut body pins their width.
#: [ablations.balance_cut] records why the race was replaced; the new helper's
#: geometry is measured separately in [ablations.word_economy].
_CUT = 64


def _balance(default: str) -> str:
    """The squarest wrap, cutting words when the program is narrower than one."""
    words = default.split()
    if isqrt(CELL_ASPECT * len(default)) < max(map(len, words)):
        words = [t for w in words for t in _cut(w, _CUT)]
    return wrap_space_delimited(" ".join(words), balanced_token_width(words, " "))


def quassaunt_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return quassaunt(request.table)


def quassaunt_balance_request(request: BalanceRequest) -> Program:
    """Lay out source through the declared balance request interface."""
    return _balance(request.text_source())
