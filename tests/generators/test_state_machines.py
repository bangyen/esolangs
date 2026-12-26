"""State machines found in tables, and the generators that walk them."""

from itertools import combinations
from math import gcd

from esolangs.generation.machine import Machine, machine, paired
from esolangs.generation.projection import named_orders, read_at
from esolangs.generation.remainder import codes, residues


def _table(rule, n: int) -> str:
    return "".join(str(int(rule(row))) for row in range(1 << n))


def _less(row: int) -> bool:
    """Whether the first three inputs' number is under the last three's."""
    return row >> 3 < row & 7


def _answer(found: Machine, bits: list[int]) -> bool | None:
    state: int | None = found.start
    for bit in bits:
        assert state is not None
        state = found.moves[bit][state]
    assert state is not None
    return found.answers[state]


def test_a_machine_answers_its_table_with_few_states() -> None:
    for rule, n, states in (
        (lambda row: row.bit_count() % 2, 8, 2),
        (lambda row: row.bit_count() % 3 == 0, 8, 3),
        (lambda row: row % 5 == 0, 8, 5),
        (lambda row: 2 * row.bit_count() > 8, 8, 5),
        (lambda row: row & row >> 1 > 0, 8, 3),
        # First fit alone passes fifteen states here at n=10.
        (lambda row: "0110" in f"{row:010b}", 10, 5),
    ):
        table = _table(rule, n)
        found = machine(table)
        assert found is not None
        assert len(found.answers) == states
        for row in range(1 << n):
            bits = [row >> (n - 1 - i) & 1 for i in range(n)]
            assert _answer(found, bits) == (table[row] == "1")
    # In step, two numbers compare with as many states at any width.
    in_step = machine(read_at(_table(_less, 6), [0, 3, 1, 4, 2, 5], 6))
    assert in_step is not None
    assert len(in_step.answers) == 5
    table = read_at(_table(_less, 6), [0, 3, 1, 4, 2, 5], 6)
    for row in range(64):
        bits = [row >> (5 - i) & 1 for i in range(6)]
        assert _answer(in_step, bits) == (table[row] == "1")


def test_a_table_past_the_states_has_no_machine() -> None:
    """Four inputs choose one of sixteen futures."""
    distinct = "".join(f"{value:04b}" for value in range(16))
    assert machine(distinct, 15) is None
    assert machine(distinct) is not None


def test_a_sum_carries_one_bit_from_the_last_input() -> None:
    """Four states add at any width, where from the first input it takes five."""
    for half in (4, 5):
        size = 1 << half
        table = _table(lambda row, s=size: row // s + row % s >= s, 2 * half)
        orders = [*named_orders(range(2 * half))]
        found = [machine(read_at(table, order, 2 * half), 15) for order in orders]
        walks = [pair for pair in zip(orders, found, strict=True) if pair[1]]
        assert [len(walk.answers) for _, walk in walks] == [5, 4]
        order, walk = walks[1]
        assert order[:2] == [2 * half - 1, half - 1]
        for row in range(1 << 2 * half):
            bits = [row >> (2 * half - 1 - i) & 1 for i in order]
            assert _answer(walk, bits) == (table[row] == "1")


def test_one_number_holds_any_moves() -> None:
    """Moduli share 2 at most, and codes are odd and below them all."""
    for offset, power in ((0, False), (0, True), (48, False)):
        for states in range(2, 16):
            for accepting in range(1, states):
                found = codes(states, accepting, offset, power=power)
                moduli = [2 * code + offset + bit for code in found for bit in (0, 1)]
                assert len(found) == states
                assert all(gcd(a, b) <= 2 for a, b in combinations(moduli, 2))
                assert all(code % 2 for code in found)
                assert found[-1] < min(moduli)
                assert found[-1] < 2 * found[-accepting]
                if power:
                    middle = 1 << found[-1].bit_length() - 1
                    assert found[-accepting - 1] < middle < found[-accepting]
        moves = [found[7 * k % states] for k in range(len(moduli))]
        number = residues(zip(moduli, moves, strict=True))
        assert [number % modulus for modulus in moduli] == moves


def test_paired_steps_a_machine_two_inputs_at_a_time() -> None:
    for rule in (lambda row: row >> 4 < row & 15, lambda row: row >> 4 & row & 15):
        table = _table(lambda row, rule=rule: bool(rule(row)), 8)
        found = paired(table, 8)
        assert found is not None
        for row, bit in enumerate(table):
            state: int | None = found.start
            for at in (3, 2, 1, 0):
                assert state is not None
                state = found.moves[2 * (row >> at + 4 & 1) + (row >> at & 1)][state]
            assert state is not None
            assert found.answers[state] == bool(int(bit))
        # Every state kept is one some pairs reach.
        moved = {to for half in found.moves for to in half} | {found.start}
        assert moved >= {*range(len(found.answers))}
    assert paired("0" * 8, 3) is None
