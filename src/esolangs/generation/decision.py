"""Ordered decision layers and reduced Shannon diagrams."""

from collections.abc import Mapping, Sequence
from types import MappingProxyType
from typing import NamedTuple

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import (
    _LEAF_BITS,
    _parent_row,
)


class DecisionLayers(NamedTuple):
    """Immutable child maps in physical input order, including constant layers."""

    root: int
    children: tuple[Mapping[int, tuple[int, int]], ...]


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
