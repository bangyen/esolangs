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


def _subscript_width(k: int) -> int:
    """Characters in ``_level(k)``: 0 at k = 0, else the digits of k - 1."""
    return 0 if k == 0 else len(str(k - 1))


def size_terms(n: int, _: str) -> dict[str, int]:
    """Price the largest complete source, including subscripts and decoder rules."""
    widths = [0, *(len(str(i)) for i in range(n))]
    sums = [0]
    for width in widths:
        sums.append(sums[-1] + width)
    if 16 <= n <= 31:
        # From sixteen inputs the generator seeds depth three, bypassing
        # the four-row candidate the n <= 15 branch prices: the depth-two
        # layout is never built, so S(16) = 17,089 undercounts the true
        # 19,697+ regime.  At depth three the table is T/8 octet cells
        # over a saturated dictionary: all 240 octets whose even rows
        # differ from their odd rows need fresh names, plus the 12
        # non-plain four-row and 2 non-plain two-row blocks.  Fresh
        # names are one char for the first 48, two chars after, so the
        # string is at most T/4 - 48 (the first 48 distinct octets each
        # occur once, one char each); the decode rules total 4,164 + 204
        # + 28 chars.  The greedy deepen stops at three: going deeper
        # costs two rules per distinct 16-row block, and the skew witness
        # below carries ~4,000 of them.  The skew witness (first 48
        # octets rare, the rest two-char cells over distinct pairs)
        # attains every component maximum at once, so this is exact.
        # A table with m < n essential inputs packs a 2**m-row table, so
        # its string is at most T/8; the m = n case is the maximum.
        w = _subscript_width
        slots = n + sum(w(k) for k in range(n))
        string = (1 << (n - 2)) - 48
        decoders = 62 + 2 * (w(n - 1) + w(n - 2) + w(n - 3) + w(n - 4))
        states = (
            sum(8 + 3 * w(k) for k in range(n - 3))
            + 10
            + sum(2 * (5 + w(k) + w(k - 1)) for k in range(1, n - 3))
        )
        return {"S": slots + string + 4396 + decoders + states + 91 + 3}
    if n >= 32:
        # Depth seeds at four here; 32T stays a loose bound (see the
        # ledger's third case).
        return {"S": 1 << (n + 5)}
    if n >= 10:
        # At m>=10 both packings are reached: the table savings are 2^(m-1)
        # and 2^(m-2), against at most 24 and 192 characters of rules.
        # The compact four-row body costs at most 168 rule chars. Replacing
        # an ignored input by an essential one adds a filter and doubles
        # the cells; its input subscript was already m. For m<10 even the
        # largest such layout fits in 603 + 2(n-9) chars.
        return {"S": 93 + 19 * n + 3 * sums[n] + 5 * sums[n - 2] + (1 << (n - 2)) + 168}
    best = n + 59  # Constant one, including its print.
    for m in range(1, n + 1):
        # With m essential inputs, depth one adds at most two rule pairs
        # of 12 chars each. Depth two adds at most twelve pairs of 14
        # plus the two lower pairs of 12. All fourteen names are one char.
        first = int(m >= 6)
        packed = (1 << (m - first)) + 24 * first
        fixed = 94 + n + 18 * m + 3 * sums[m] + (n - m) * widths[m]
        for depth in range(first, m + 1):
            # Filter and decoder subscripts each start at zero. Every state
            # occurs five times except the initial destination (four).
            top = 1 + widths[(depth or m) - 1]
            scaffold = fixed + 5 * (sums[m - depth] + sums[depth]) - top
            best = max(best, scaffold + packed - (depth - first))
    return {"S": best}
