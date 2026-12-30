"""REFRACTRAN Boolean generator: a decision diagram, a packed bank or a sum.

The shortest wins.  In the diagram each input is the exponent of a prime of
its own, and it takes three fractions a node: the integer carries one counter,
and the marker of the node it left, as another parent of the child may stand
earlier.
Reverse search tests the selected input and releases the child counter.
A node divides by its input's prime, so the levels may test the inputs in any
order: as given or with their halves in step, from either end, the one of
fewest nodes (n=12 a < b: 5,034 -> 438 chars, 2026-12-26).

:func:`_bank` holds a chunk of rows a fraction, two or four rows a prime, and
:func:`_counted` spends a fraction a sum of the inputs.
A constant table is one product, with no fraction, ``2^0`` or 2 first.
Every route ends with register 2 at the answer: 1 for one, 0 for zero.

Size:
    O(T) characters: the diagram has O(T/n) nodes of O(n) digits, about 5 an entry
    at n=13 to 18; n=10 random 1847: 1,677 chars.
"""

from collections.abc import Iterator
from itertools import islice
from math import prod

from esolangs.generation.decision import reduced_diagram
from esolangs.generation.fraction_templates import fraction_template, wrap_fractions
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    essential_inputs,
    named_orders,
    read_at,
    signed_sum,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import TemplateLayout
from esolangs.generation.token_balance import balanced_token_width
from esolangs.generation.wrap import balance_score
from esolangs.runtime.memory import format_integer


def _primes(count: int) -> list[int]:
    """Return the first ``count`` primes."""
    bound = 2 * count * (count.bit_length() + 1)
    prime = bytearray([1]) * (bound + 1)
    for value in range(2, int(bound**0.5) + 1):
        if prime[value]:
            prime[value * value :: value] = bytes(len(prime[value * value :: value]))
    return [value for value in range(2, bound + 1) if prime[value]][:count]


def _diagram(table: str, n: int) -> TemplateLayout:
    """Emit three fractions a node, parents first.

    The selected child's fraction reflects the search back to the node's own
    ``marker/counter``, which reflects it forward; the leaves are 3 for zero and
    2 for one, so register 2 ends at the answer.
    """
    drawn = [
        (*reduced_diagram(read_at(table, order, n), n), order)
        for order in named_orders(range(n))
    ]
    diagram, root, order = min(drawn, key=lambda option: len(option[0]))
    primes = _primes(2 + n + 2 * len(diagram))
    inputs, labels = primes[2 : n + 2], iter(primes[n + 2 :])
    # Children precede their parents in the diagram.
    nodes = range(len(diagram) - 1, 1, -1)
    counters, markers = {0: 3, 1: 2}, {}
    for node in nodes:
        counters[node], markers[node] = next(labels), next(labels)
    fractions = []
    for node in nodes:
        depth, zero, one = diagram[node]
        marker = markers[node]
        fractions += [
            f"1/{counters[zero] * marker}",
            f"{inputs[depth]}/{counters[one] * marker}",
            f"{marker}/{counters[node]}",
        ]
    slots = dict(zip(order, inputs, strict=True))
    # A lone 3 names no 2, so ``2^0`` names register 2 for the dump to read.
    first = str(counters[root]) if fractions or root == 1 else "2^0*3"
    return fraction_template([slots[i] for i in range(n)], fractions, root=first)


def _product(primes: list[int], chosen: int) -> int:
    """Multiply the primes at the bits of ``chosen``."""
    return prod(p for k, p in enumerate(primes) if chosen >> k & 1)


#: The inputs that tell a group's rows apart: pairs, or fours from n=13.
_INSIDE = (1, 2)


def _bank(table: str, n: int, inside: int) -> TemplateLayout:
    """Hold a chunk of rows a fraction, picked by the high inputs' primes.

    A group is the rows the last ``inside`` inputs tell apart.  Writing ``s`` for the
    high inputs, ``g`` for the low ones before those and ``E_j`` for the primes of
    row ``j`` of a group, the list is

        decoder   per group ``g``, ascending, ``L_g/(z*k)`` and ``L_g*c/(z*k*a)``
                  for each of its classes ``c``, ``L_g`` the low input primes of
                  ``g``, ``k`` a prime of its own and ``a`` the product of an
                  ``r_j`` a row that answers one
        turn      ``y/(q*z) y/(t*z) v/p``
        answer    per row ``j``, descending, ``2*v^(2j+2)/(z*E_j*r_j)`` and
                  ``v^(2j+1)/(z*E_j)``
        bank      per chunk ``s``, descending, ``N_s/A_s``: ``N_s`` the primes
                  of its groups' classes, ``A_s`` the high input primes of ``s``

    A group that answers 0 throughout has no class, so 32 rows take 12 primes in pairs
    and 7.5 in fours, which are of five times as many.
    The scan meets a set's supersets first, so the first denominator it can
    divide out is ``A_s`` itself.  Going back it meets the decoder the same way
    and takes the group's class.  Forward again, the first answer to divide is the
    row's; the powers of ``v`` fall, so none before it divides on the way to ``v/p``.
    It then leaves forward.  Chunk 0 has no high prime and takes the root's
    ``t``; the turn strips ``t`` from the other runs, which would fire chunk 0 as
    they leave.  A chunk whose classes a later one has too takes a guard above
    every later chunk's, so no fraction just passed fires on the way back.
    """
    used = essential_inputs(table, n)
    table = read_at(table, used, n)
    # Half the inputs is within 1% of the best split of a random table at n=8 to
    # 16; the log bounds a chunk's digits.
    low = max(inside, min((len(used) - 1) // 2, len(used).bit_length() + 1))
    rows, width = 1 << inside, 1 << low
    groups, kinds = width // rows, (1 << rows) - 1
    named = 7 + rows + len(used) + (kinds + 1) * groups
    primes = _primes(named + len(table) // width)
    # A guard shares no factor with a name: the primes after them, in order.
    names, guards = iter(primes[1:named]), iter(primes[named:])
    # The least primes go to what the bank and the decoder repeat most.
    z, *ones, t = islice(names, rows + 2)
    highs = list(islice(names, len(used) - low))
    classes = list(islice(names, kinds * groups))
    lows = list(islice(names, low))
    y, q, v, p = islice(names, 4)
    fractions = []
    for g, tag in enumerate(names):
        taken = _product(lows[inside:], g)
        fractions.append(f"{taken}/{z * tag}")
        for kind, name in enumerate(classes[kinds * g : kinds * (g + 1)], 1):
            fractions.append(f"{taken * name}/{z * tag * _product(ones, kind)}")
    fractions += [f"{y}/{q * z}", f"{y}/{t * z}", f"{v}/{p}"]
    for j in range(rows - 1, -1, -1):
        met = z * _product(lows, j)
        fractions.append(f"{2 * v ** (2 * j + 2)}/{met * ones[j]}")
        fractions.append(f"{v ** (2 * j + 1)}/{met}")
    bank: list[str] = []
    seen: list[int] = []
    for s in range(len(table) // width):
        chunk = table[s * width : (s + 1) * width]
        marks = 0
        for g in range(groups):
            # A class is its rows' answers, the last row's the high bit.
            if kind := int(chunk[rows * g : rows * (g + 1)][::-1], 2):
                marks |= 1 << (kinds * g + kind - 1)
        head = _product(highs, s) if s else t
        value = _product(classes, marks)
        if any(marks & ~other == 0 for other in seen):
            value *= next(guards)
        seen.append(marks)
        bank.append(f"{value}/{head}")
    slots = [1] * n
    for i, prime in zip(reversed(used), [*lows, *highs], strict=True):
        slots[i] = prime
    return fraction_template(slots, fractions + bank[::-1], root=str(t))


def _counted(table: str, n: int, beat: int) -> Iterator[TemplateLayout]:
    """Yield the layout whose inputs share the prime 3 at a weight each.

    The exponent of 3 is the weighted count of ones.  From the top count down,
    the first fraction to divide is the count's own: it leaves a prime of its
    own, doubled where the count answers 1, which no earlier fraction divides on
    the way back.  A count of 0 reaches a closing ``2/1`` where it answers 1.
    An ignored input is on 5.  The count cannot ride 2: a doubled numerator
    would cancel against the denominator (``10/2048`` is ``5/1024``).
    """
    used = essential_inputs(table, n)
    summed = signed_sum(read_at(table, used, n), len(used), negative=False)
    # The k denominators alone are over k**2 / 5 digits.
    if summed is None or len(summed.outputs) ** 2 >= 5 * beat:
        return
    counts = summed.outputs
    odd = iter(_primes(3 + len(counts))[3:])
    fractions = [
        f"{next(odd) * (1 + int(counts[c]))}/{format_integer(3**c)}"
        for c in range(len(counts) - 1, 0, -1)
    ]
    if counts[0] == "1":
        fractions.append("2/1")
    slots = [5] * n
    for i, weight in zip(used, summed.weights, strict=True):
        slots[i] = 3**weight
    yield fraction_template(slots, fractions)


def _layouts(table: str) -> list[TemplateLayout]:
    """The diagram, the bank and the sum, or a constant table's one product."""
    n = _validate_truth_table(table)
    if (bit := constant_output(table)) is not None:
        # No fraction: every input is on 3, so register 2 says the answer:
        # ``2^0`` for zero, which names the register as 0, and 2 for one.
        return [fraction_template([3] * n, [], root="2^0" if bit == "0" else "2")]
    layouts = [_diagram(table, n)]
    kept = len(essential_inputs(table, n))
    layouts += [_bank(table, n, inside) for inside in _INSIDE if inside <= kept]
    layouts += _counted(table, n, min(len(layout.source) for layout in layouts))
    return layouts


def _layout(table: str) -> TemplateLayout:
    """The shortest layout, the diagram on ties."""
    return min(_layouts(table), key=lambda layout: len(layout.source))


def refractran(truth_table: str, width: int | None = None) -> str:
    """Return a template ending with register 2 at 1 for one and 0 for zero."""
    return wrap_fractions(_layout(truth_table), width).source


def _balanced(layout: TemplateLayout) -> TemplateLayout:
    tokens = layout.source.split()
    width = balanced_token_width(tokens, " ", minimum=max(map(len, tokens)))
    return wrap_fractions(layout, width)


def refractran_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    if request.balance:
        layouts = _layouts(request.table)
        return min(
            (*layouts, *map(_balanced, layouts)),
            key=lambda item: balance_score(item.source),
        )
    return wrap_fractions(_layout(request.table), request.width)
