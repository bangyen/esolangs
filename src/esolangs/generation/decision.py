"""Ordered decision layers and reduced Shannon diagrams."""

from collections.abc import Callable, Mapping, Sequence
from types import MappingProxyType
from typing import NamedTuple

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import (
    _LEAF_BITS,
    _parent_row,
    essential_inputs,
    named_orders,
    read_at,
)


class DecisionLayers(NamedTuple):
    """Immutable child maps in physical input order, including constant layers."""

    root: int
    children: tuple[Mapping[int, tuple[int, int]], ...]


_FOLD_CHUNK = 256


def decision_layers(truth_table: str) -> DecisionLayers:
    """Index subtable children in O(T), ordered by leftmost occurrence.

    Constants retain their layers: deciding which reads to omit or drain
    belongs to the emitter. Only the current occurrence row survives each fold.
    Results are read-only; emitters own labels, reads and layout state.
    """
    n = _validate_truth_table(truth_table)
    ids: Sequence[int] = str.encode(truth_table, "ascii").translate(_LEAF_BITS)
    layers = []
    fresh = 2
    for _ in range(n):
        ids, names, fresh = _parent_row(ids, fresh, keep_constant_ids=True)
        layers.append(MappingProxyType({node: pair for pair, node in names.items()}))
    return DecisionLayers(ids[0], tuple(reversed(layers)))


def fold_subtables[V](
    truth_table: str,
    terminals: Mapping[str, V],
    branch: Callable[[V, V], V],
) -> V:
    """Fold in left-first order with linear analysis and emitter-owned branches."""
    _validate_truth_table(truth_table)
    if "0" not in terminals or "1" not in terminals:
        raise ValueError("subtable folding requires both Boolean leaves")
    text_memo = dict(terminals)
    if len(truth_table) <= _FOLD_CHUNK or truth_table in text_memo:
        return _fold_text(truth_table, text_memo, branch)
    return _fold_indexed(truth_table, text_memo, branch)


def _fold_text[V](table: str, memo: dict[str, V], branch: Callable[[V, V], V]) -> V:
    if table not in memo:
        half = len(table) // 2
        memo[table] = branch(
            _fold_text(table[:half], memo, branch),
            _fold_text(table[half:], memo, branch),
        )
    return memo[table]


def _fold_indexed[V](
    table: str, text_memo: dict[str, V], branch: Callable[[V, V], V]
) -> V:
    """Intern large spans, leaving bounded-size chunks to the text fold."""
    span = _FOLD_CHUNK
    chunks: dict[str, int] = {}
    level = []
    for start in range(0, len(table), span):
        chunk = table[start : start + span]
        level.append(chunks.setdefault(chunk, len(chunks)))
    base = tuple(chunks)
    pairs: dict[tuple[int, int], int] = {}
    children: list[tuple[int, int]] = []
    while len(level) > 1:
        halves = iter(level)
        level = []
        for pair in zip(halves, halves, strict=True):
            node = pairs.get(pair)
            if node is None:
                node = pairs[pair] = len(base) + len(children)
                children.append(pair)
            level.append(node)
    memo: dict[int, V] = {}
    for text, value in text_memo.items():
        size = len(text)
        if size <= span or size & (size - 1):
            continue
        try:
            parts = [
                chunks[text[start : start + span]]
                for start in range(0, len(text), span)
            ]
            while len(parts) > 1:
                halves = iter(parts)
                parts = [pairs[pair] for pair in zip(halves, halves, strict=True)]
        except KeyError:
            continue
        memo[parts[0]] = value
    return _fold_node(level[0], base, children, memo, text_memo, branch)


def _fold_node[V](
    node: int,
    base: tuple[str, ...],
    children: list[tuple[int, int]],
    memo: dict[int, V],
    text_memo: dict[str, V],
    branch: Callable[[V, V], V],
) -> V:
    if node < len(base):
        return _fold_text(base[node], text_memo, branch)
    if node not in memo:
        zero, one = children[node - len(base)]
        memo[node] = branch(
            _fold_node(zero, base, children, memo, text_memo, branch),
            _fold_node(one, base, children, memo, text_memo, branch),
        )
    return memo[node]


class DecisionNode(NamedTuple):
    """A diagram node: a selector level and the ids of its two halves."""

    level: int
    zero: int
    one: int


def reduced_diagram(truth_table: str, n: int) -> tuple[tuple[DecisionNode, ...], int]:
    """Return a reduced Shannon DAG and root for a validated n-input table.

    Constants have ids 0/1; other nodes follow their children, level by level
    and left to right. Equal halves collapse; interning costs O(T).
    """
    nodes = [DecisionNode(n, 0, 0), DecisionNode(n, 1, 1)]
    # Plain tuples key the index: a NamedTuple per row pair was most of the
    # build at 21 inputs, and the two hash and compare alike.
    index: dict[tuple[int, int, int], int] = {}
    ids = [int(bit) for bit in truth_table]
    for level in range(n - 1, -1, -1):
        halves, ids = ids, []
        for zero, one in zip(halves[::2], halves[1::2], strict=True):
            if zero == one:
                ids.append(zero)
                continue
            key = (level, zero, one)
            found = index.get(key)
            if found is None:
                found = index[key] = len(nodes)
                nodes.append(DecisionNode(*key))
            ids.append(found)
    return tuple(nodes), ids[0]


def folding_orders(truth_table: str) -> list[list[int]]:
    """Return the given input order, and the named ones that fold a tenth more.

    For programs that hold their inputs and test them in any order.  Ignored
    inputs go last.  Random tables' diagrams differ by less, and drawing those
    orders moved Fargo's balanced sides by up to 7% either way.
    """
    n = _validate_truth_table(truth_table)
    used = essential_inputs(truth_table, n)
    ignored = [i for i in range(n) if i not in used]
    nodes = len(reduced_diagram(truth_table, n)[0])
    orders = [[*order, *ignored] for order in named_orders(used)][1:]
    return [list(range(n))] + [
        order
        for order in orders
        if 10 * len(reduced_diagram(read_at(truth_table, order, n), n)[0]) <= 9 * nodes
    ]
