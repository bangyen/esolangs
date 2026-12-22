"""Peak written workspace of the generated header and its decode levels."""

from esolangs.languages.globe.interpreter import _parse


def _width(symbol: int) -> int:
    return max(1, symbol.bit_length())


def _input_costs(inputs: tuple[int, ...]) -> dict[int, int]:
    """Maximize prefix payload for each possible count of extra symbol IDs."""
    costs = {0: sum(map(_width, inputs))}
    seen: set[int] = set()
    for i, symbol in enumerate(inputs):
        if symbol in seen:
            # Only ignored slots repeat. Introduce their second letter here
            # and reuse its larger ID in every subsequent ignored slot.
            extra = len(seen)
            cost = sum(map(_width, inputs[:i])) + sum(
                _width(extra if x == symbol else x + 1) for x in inputs[i:]
            )
            costs[1] = max(costs.get(1, 0), cost)
        seen.add(symbol)
    return costs


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Maximize the live string over independently selectable decode halves."""
    rules, start, initial, _ = _parse(program.replace("?", "A"))
    if len(rules) == 1:
        return {"W": 2}  # Only the transition to halt writes state.
    costs = _input_costs(initial[:n])
    data = initial[n:]
    # A fold's level L runs after the filters and only maps or deletes the
    # one or two surviving cells, so it is not a decode level.  Exact on
    # every row of constant-quarter folds at n=3..10, 13 and 14.
    fold = any(line.startswith("L") for line in program.split("\n"))
    depth = len(rules) - 2 - (len(data).bit_length() - 1) - fold

    def peak(state: int, cells: tuple[int, ...], remaining: int) -> int:
        # Data names follow all input names. An extra ignored letter shifts
        # every data ID by one, independently of the essential bits.
        best = max(
            prefix + sum(_width(x + extra) for x in cells)
            for extra, prefix in costs.items()
        )
        if remaining:
            replacements, _, moves = rules[state]
            for half in replacements:
                decoded = tuple(half.get(x, (x,))[0] for x in cells)
                best = max(best, peak(moves[0][0], decoded, remaining - 1))
        return best

    # Later filter steps only delete cells. Every state runs and I writes 48.
    string = peak(rules[start][2][0][0], data, depth)
    return {"W": string + max(2, (len(rules) - 1).bit_length()) + 6}
