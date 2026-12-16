"""REFRACTRAN Boolean generator: three fractions per decision node.

The integer carries one counter, and an odd marker per visited node whose
child had an earlier parent.  Reverse search tests the selected input and
releases the child counter.  Labels are the smallest primes past the
inputs, in reading order.
Constants omit fractions. Parity exchanges pairs of factors of two for
threes, leaving the result in the low bit. Inputs are ordered exponents.

Size:
    O(T) characters; n=10 random 1847: 5,286 chars. Constants: 4n + 1 chars.
"""

from esolangs.generation.algebraic import parity_bias
from esolangs.generation.decision import DecisionNode, reduced_diagram
from esolangs.generation.fraction_templates import fraction_template, wrap_fractions
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import TemplateLayout
from esolangs.generation.token_balance import balanced_token_width
from esolangs.generation.wrap import balance_score


def _primes_through(bound: int) -> list[int]:
    """Sieve each composite once, at its least prime factor."""
    composite = bytearray(bound + 1)
    primes: list[int] = []
    for value in range(2, bound + 1):
        if not composite[value]:
            primes.append(value)
        for prime in primes:
            multiple = prime * value
            if multiple > bound:
                break
            composite[multiple] = 1
            if value % prime == 0:
                break
    return primes


def input_primes(n: int) -> list[int]:
    """Reserve 2 and 3 for the terminal counters."""
    rank = n + 2
    return _primes_through(2 * rank * (rank.bit_length() + 1))[2:rank]


def label_primes(inputs: list[int], count: int) -> list[int]:
    """Return the ``count`` smallest primes past the input primes."""
    rank = len(inputs) + 2 + count
    return _primes_through(2 * rank * (rank.bit_length() + 1))[len(inputs) + 2 : rank]


def edge_marks(
    diagram: tuple[DecisionNode, ...], nodes: range
) -> list[tuple[bool, bool]]:
    """Whether each node's zero and one edges carry the node's marker.

    A released child passes the fractions of its later parents; their
    markers keep those from firing.  The first parent has no earlier one
    to guard against, so its edge goes bare.
    """
    referenced: set[int] = set()
    marks = []
    for node in nodes:
        _, zero, one = diagram[node]
        marks.append((zero in referenced, one in referenced))
        referenced.update((zero, one))
    return marks


def _layout(table: str) -> TemplateLayout:
    n = _validate_truth_table(table)
    if (bias := parity_bias(table)) is not None:
        # The first forward 1/3 misses. Each subsequent reflection at 1/4
        # consumes two powers of two and returns through 1/3, adding a three.
        return fraction_template([2] * n, ["1/3", "1/4"], root=str(2 - bias))
    diagram, root = reduced_diagram(table, n)
    if root < 2:
        return fraction_template([3] * n, [], root="1" if root else "2")

    # Every created node is reachable: folding equal children retains their
    # common reference. The indices already put children before parents.
    nodes = range(len(diagram) - 1, 1, -1)
    marks = edge_marks(diagram, nodes)
    # Node ``v``'s marker is keyed ``-v``; terminals keep 2 and 3.
    order = [root]
    for node, (zero_marked, one_marked) in zip(nodes, marks, strict=True):
        _, zero, one = diagram[node]
        order += [zero, -node] if zero_marked else [zero]
        order += [one, -node] if one_marked else [one]
        order.append(node)
    keys = [key for key in dict.fromkeys(order) if key not in (0, 1)]
    inputs = input_primes(n)
    label = dict(zip(keys, label_primes(inputs, len(keys)), strict=True))
    label |= {0: 2, 1: 3}
    fractions: list[str] = []
    for node, (zero_marked, one_marked) in zip(nodes, marks, strict=True):
        depth, zero, one = diagram[node]
        marker = label.get(-node, 1)
        zero_label = label[zero] * marker if zero_marked else label[zero]
        one_label = label[one] * marker if one_marked else label[one]
        # Release the selected child on reflection; 1/counter reflects.
        fractions += [
            f"1/{zero_label}",
            f"{inputs[depth]}/{one_label}",
            f"1/{label[node]}",
        ]
    return fraction_template(inputs, fractions, root=str(label[root]))


def refractran(truth_table: str, width: int | None = None) -> str:
    """Return a template whose final integer is odd exactly for answer one."""
    return wrap_fractions(_layout(truth_table), width).source


def refractran_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    layout = _layout(request.table)
    if request.balance:
        tokens = layout.source.split()
        width = balanced_token_width(tokens, " ", minimum=max(map(len, tokens)))
        fitted = wrap_fractions(layout, width)
        return min(layout, fitted, key=lambda item: balance_score(item.source))
    return wrap_fractions(layout, request.width)
