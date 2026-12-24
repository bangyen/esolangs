"""State machines found in tables, and the generators that walk them."""

from esolangs.generation.machine import Machine, machine, machines
from esolangs.generation.projection import read_at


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
    walks = {tuple(order): walk for order, walk in machines(_table(_less, 6), 6)}
    in_step = walks[0, 3, 1, 4, 2, 5]
    assert len(in_step.answers) == 5
    table = read_at(_table(_less, 6), [0, 3, 1, 4, 2, 5], 6)
    for row in range(64):
        bits = [row >> (5 - i) & 1 for i in range(6)]
        assert _answer(in_step, bits) == (table[row] == "1")


def test_a_table_past_the_states_has_no_machine() -> None:
    """Four inputs choose one of sixteen futures, one more than a digit leaves."""
    distinct = "".join(f"{value:04b}" for value in range(16))
    assert machine(distinct) is None


def test_a_sum_carries_one_bit_from_the_last_input() -> None:
    """Four states add at any width, where from the first input it takes five."""
    for half in (4, 5):
        size = 1 << half
        table = _table(lambda row, s=size: row // s + row % s >= s, 2 * half)
        walks = list(machines(table, 2 * half))
        assert [len(walk.answers) for _, walk in walks] == [5, 4]
        order, walk = walks[1]
        assert order[:2] == [2 * half - 1, half - 1]
        for row in range(1 << 2 * half):
            bits = [row >> (2 * half - 1 - i) & 1 for i in order]
            assert _answer(walk, bits) == (table[row] == "1")
