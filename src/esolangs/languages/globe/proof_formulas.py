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
    depth = len(rules) - 2 - (len(data).bit_length() - 1)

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


def size_terms(n: int, _: str) -> dict[str, int]:
    """Bound the header, transition rules and strictly shrinking packed table."""
    widths = [0, *(len(str(i)) for i in range(n))]
    sums = [0]
    for width in widths:
        sums.append(sums[-1] + width)
    best = n + 59  # Constant one, including its print.
    for m in range(1, n + 1):
        # With m essential inputs, depth one adds at most two rule pairs
        # of 12 chars each. Depth two adds at most twelve pairs of 14
        # plus the two lower pairs of 12. All fourteen names are one char.
        first = 2 if m >= 10 else int(m >= 6)
        packed = (1 << (m - first)) + (0, 24, 192)[first]
        fixed = 94 + n + 18 * m + 3 * sums[m] + (n - m) * widths[m]
        for depth in range(first, m + 1):
            # Filter and decoder subscripts each start at zero. Every state
            # occurs five times except the initial destination (four).
            top = 1 + widths[(depth or m) - 1]
            scaffold = fixed + 5 * (sums[m - depth] + sums[depth]) - top
            best = max(best, scaffold + packed - (depth - first))
    return {"S": best}
