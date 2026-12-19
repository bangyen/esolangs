"""Two-counter machines in Markont: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.markont.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from esolangs.runtime.persistent import flatten
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: the price of ``S`` is the state, and orders count.

    A counter is how many orders buy its symbol at 2; one more buys it at 1.  So
    a sale at 1 or more goes at 2 if the counter is positive, and else at 1.  The
    price is 4 between tests.
    """
    machine = machine[:-REPORTING]
    halt = len(machine)
    highs = halt + 1

    def low(state: int) -> int:
        """Return a price for the state; ``low + highs`` is another."""
        return 1 if state == halt else state + 2

    def trade(symbol: str, price: int) -> str:
        """Set the price."""
        return f"SELL 1 {symbol} LIMIT {price} BUY 1 {symbol} LIMIT {price}"

    setup = [
        f"BUY {value} {symbol} LIMIT 2"
        for symbol, value in zip("AB", start, strict=True)
    ]
    setup += [f"BUY 1 {symbol} LIMIT 1 {trade(symbol, 4)}" for symbol in "AB"]
    blocks = [("S < 1", [*setup, trade("S", low(0))])]
    # A test leaves an order for each way on: to buy at one state's lower
    # price and to sell at the other's higher.
    sell, buy = "SELL 1 S MARKET", "BUY 1 S MARKET"
    for symbol in "AB":
        back = trade(symbol, 4)
        blocks.append((f"{symbol} < 2", [f"BUY 1 {symbol} LIMIT 1", back, sell, buy]))
        blocks.append((f"{symbol} < 3", [back, buy, sell]))
    codes = {highs + 1: [trade("S", 1)]}
    for state, (op, arg, *to) in enumerate(machine):
        symbol = "AB"[arg]
        if op == "inc":
            code = [f"BUY 1 {symbol} LIMIT 2", trade("S", low(to[0]))]
        else:
            code = [f"SELL 1 {symbol} LIMIT 1", f"BUY 1 S LIMIT {low(to[0])}"]
            code.append(f"SELL 1 S LIMIT {low(to[1]) + highs}")
        codes[low(state)] = codes[low(state) + highs] = code
    blocks += [(f"S > {at - 1}", codes[at]) for at in sorted(codes, reverse=True)]
    return "\n".join(f"when ({test}) {{ {' '.join(b)} }}" for test, b in blocks)


def _run(code: str) -> str:
    """Return the orders left to buy at 2 as the simulator prints the counters."""
    machine = _Machine(code, ScriptedIO())
    while not machine.halted:
        machine.step()
    books = dict(zip(machine.image.symbols, flatten(machine.state[1]), strict=True))
    first, second = (dict(books[symbol][0]).get(2, 0) for symbol in "AB")
    return "1" * first + "0" + "1" * second


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Markont", compile_machine)
