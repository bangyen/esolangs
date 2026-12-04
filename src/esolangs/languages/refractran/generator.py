"""REFRACTRAN Boolean generator: three fractions per decision node.

The integer carries one counter and one odd marker per visited node.
Reverse search tests the selected input and releases the child counter.
Constants omit fractions. Parity exchanges pairs of factors of two for
threes, leaving the result in the low bit. Inputs are ordered exponents.

Size:
    O(T) characters; n=10 random 1847: 7,409 chars. Constants: 4n + 1 chars.
"""

from bisect import bisect_left

from esolangs.generation.algebraic import parity_bias
from esolangs.generation.decision import reduced_diagram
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


def label_exponent(inputs: list[int], nodes: int) -> int:
    """Return k such that [10**k, 3*10**k) has room for two primes per node."""
    base, exponent = 10, 1
    while True:
        # Direct counts for the first two bands, then the prime-count bound
        # proved in refractran-size.md. The price uses only n and node count.
        capacity = base // (2 * exponent)
        if exponent <= 2:
            capacity = 6 if exponent == 1 else 37
        reserved = bisect_left(inputs, 3 * base) - bisect_left(inputs, base)
        if capacity - reserved >= 2 * nodes:
            return exponent
        base *= 10
        exponent += 1


def _branch(
    counter: int, zero: int, one: int, selector: int, marker: int
) -> tuple[str, str, str]:
    """Release the selected child on reflection and mark the visited node."""
    return f"1/{zero * marker}", f"{selector}/{one * marker}", f"1/{counter}"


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
    count = len(diagram) - 2
    inputs = input_primes(n)
    base = 10 ** label_exponent(inputs, count)
    primes = _primes_through(3 * base - 1)
    first = bisect_left(primes, max(base, inputs[-1] + 1))
    labels = primes[first : first + 2 * count]
    counters = [2, 3, *reversed(labels[::2])]
    fractions: list[str] = []
    for node, marker in zip(range(count + 1, 1, -1), labels[1::2], strict=True):
        depth, zero, one = diagram[node]
        fractions.extend(
            _branch(
                counters[node], counters[zero], counters[one], inputs[depth], marker
            )
        )
    return fraction_template(inputs, fractions, root=str(counters[root]))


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
