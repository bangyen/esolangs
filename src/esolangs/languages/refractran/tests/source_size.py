"""Character and fraction bounds for the default template."""

from decimal import Decimal

from esolangs.generation.decision import saturated_residual_levels


def gate_counts(n: int) -> tuple[int, int, int, int]:
    """Return node slots and swaps controlled by child, input-child, or input."""
    height = saturated_residual_levels(n)
    pairs = 1 << (n - height - 1)
    nodes = children = pairs - 1
    mixed = 2 * children
    inputs = 0
    for remaining in range(height + 1, 0, -1):
        alphabet = 1 << (1 << (remaining - 1))
        nonconstant = alphabet - 2
        positions = 1 << (n - remaining)
        # Dearest first. A nonconstant zero arm emits two swaps. A literal
        # one arm emits one swap with just the input as its control.
        for choices, child, both, bit in (
            (nonconstant * (nonconstant - 1), 1, 2, 0),
            (nonconstant, 1, 1, 1),
            (nonconstant, 1, 1, 0),
            (nonconstant, 0, 1, 1),
            (nonconstant, 0, 1, 0),
            (2, 0, 0, 1),
        ):
            count = min(positions, choices)
            nodes += count
            children += count * child
            mixed += count * both
            inputs += count * bit
            positions -= count
    return nodes, children, mixed, inputs


def _digits(value: int) -> int:
    return Decimal(value).adjusted() + 1


def _prime_factor(rank: int) -> int:
    """Ten times an upper bound on p_i/i for 6 ≤ i ≤ rank."""
    width = rank.bit_length()
    return 7 * (width + width.bit_length())


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price the largest denominators allowed by each target's allocation rank."""
    nodes, child, mixed, bit = gate_counts(n)
    base = n + 5
    factor = _prime_factor(base + 2 * nodes)
    rail = (base + 2 * nodes) * factor // 10
    input_prime = base * _prime_factor(base) // 10

    def target_digits(count: int, copies: int, control: int) -> int:
        # At most 'copies' operands per node can cross each decimal threshold.
        # Node i's largest target has prime rank at most base + 2i.
        total = count
        threshold = 10
        while threshold <= rail * control:
            short_rank = (10 * threshold - 1) // (factor * control)
            short_nodes = min(nodes, max(0, (short_rank - base) // 2))
            total += min(count, copies * (nodes - short_nodes))
            threshold *= 10
        return total

    size = 1 + n * (3 + _digits(input_prime)) + nodes + target_digits(nodes, 1, 1)
    for count, copies, control in (
        (child, 1, rail),
        (mixed, 2, input_prime * rail),
        (bit, 1, input_prime),
    ):
        size += count * (20 + 2 * _digits(11 * control))
        size += 2 * target_digits(count, copies, control)
    size += 20 + 2 * _digits(11 * rail) + _digits(2 * rail) + _digits(3 * rail)
    return {"S": size}
