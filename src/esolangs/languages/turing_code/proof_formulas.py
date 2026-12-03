"""Sweep lengths and peak live tape payload for the generated layouts."""

from esolangs.languages.turing_code.interpreter import _parse


def _width(x: int) -> int:
    return max(1, x.bit_length())


def execution_terms(n: int, program: str) -> dict[str, int]:
    """Count both trips over the remaining input and table at each live read."""
    prefix = program.split("[", 1)[1].split("]", 1)[0].split(",")
    if '""' not in prefix:
        return {"E": n + 1 + int("0,1,Z,H" in program)}
    marker = prefix.index('""')
    cells = len(prefix) - marker - 2
    essential = [
        i
        for i in range(marker)
        if prefix[i] == "?" and (i == 0 or prefix[i - 1] != "3")
    ]
    steps = sum(2 * cells + 2 * (marker - i - 1) + 5 for i in essential)
    return {"E": steps + 2 * (n - len(essential)) + cells + 3}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Maximize a partial decode sweep over reachable prefixes and head positions."""
    rules, tape, initial = _parse(program.replace("?", "2"))
    if initial == "C":
        return {
            "W": sum(_width(i) + 2 for i in range(n)) + _width(n) + 8 * ("H" in program)
        }
    marker = next(i for i, value in tape.items() if value == "")
    end = max(tape)
    cells = [int(tape[i]) for i in range(marker + 1, end)]
    # All unread slots attain width two. A skip marker also costs two bits.
    suffix = [0] * (marker + 1)
    for i in reversed(range(marker)):
        suffix[i] = suffix[i + 1] + _width(i) + 2
    reads = [i for i in range(marker) if tape[i] != 3 and (i == 0 or tape[i - 1] != 3)]
    depth = len(reads) - (len(cells).bit_length() - 1)
    best = suffix[0] + sum(map(_width, cells))

    def decode(level: int, values: list[int]) -> None:
        nonlocal best
        if level == depth:
            return
        start = suffix[reads[level] + 1] + sum(map(_width, values))
        for state in ("K", "D"):
            live = start
            children = []
            for value in values:
                child = int(rules[state][value][0])
                live += _width(child) - _width(value)
                best = max(best, live)
                children.append(child)
            decode(level + 1, children)

    decode(0, cells)
    # All address bits, marker and end survive decoding. Filtering only erases
    # cells. Every run reaches the end address and writes a one-character state.
    fixed = sum(_width(i) for i in range(marker, end + 1)) + 8
    return {"W": fixed + best + _width(end) + 8}


def _digits_through(last: int) -> int:
    total = last + 1
    power = 10
    while power <= last:
        total += last - power + 1
        power *= 10
    return total


def _packed_cost(m: int, depth: int) -> int:
    """Price full dictionaries and first-appearance tape codes at this depth."""
    if not depth:
        return 265 + (2 << m)
    counts = [1 << (1 << level) for level in range(depth + 1)]
    # True is code 1. The top alphabet starts at 2, then its children,
    # with false last. A full level contains every ordered child pair.
    end = 2 + sum(counts[1:])
    widths = [1 + len(str(end))]
    for count in counts[1:]:
        widths.append(_digits_through(end - 1) - _digits_through(end - count - 1))
        end -= count
    rules = 265 + 6 * (widths[0] - 2)
    for level in range(1, depth + 1):
        count, width = counts[level], widths[level]
        rules += 12 * count + 2 * width + 2 * counts[level - 1] * widths[level - 1]
        if level < depth:
            rules += 6 * count + 2 * width  # B crosses every lower code.
    cells = 1 << (m - depth)
    # Tape codes follow first appearance: each code once, then every other
    # cell on the widest, 2 + counts[depth] - 1.
    widest = len(str(1 + counts[depth]))
    return rules + cells + widths[depth] + (cells - counts[depth]) * widest


def full_depth(m: int) -> int:
    """Largest depth whose complete alphabet fits at least once."""
    depth = 0
    while 1 << (depth + 1) <= m - depth - 1:
        depth += 1
    return depth


def _pair_ceiling(m: int) -> int:
    """Price depths two and three jointly by the distinct eight-row blocks."""
    base = _packed_cost(m, 2)
    cells = 1 << (m - 3)

    def prices(pairs: int) -> tuple[int, int]:
        # The first four pairs use only narrow masks. After all 64
        # wide-wide pairs, each extra pair needs another narrow occurrence.
        shallow = base - max(0, pairs - 68)
        digits = len(str(pairs + 22))  # 16 masks, 4 lower blocks, 2 bits
        fixed = 265 + 6 * (digits - 1)
        lower = 20 * (18 + 4 * digits) + 4 * (1 + digits) + 32 * digits
        widths = _digits_through(pairs + 1) - 2
        top = pairs * (12 + 2 * digits) + 2 * widths
        tape = cells + widths + (cells - pairs) * len(str(pairs + 1))
        return shallow, fixed + lower + top + tape

    # The shallow price decreases and the deep price increases. Their
    # minimum peaks on one side of the first crossing or at an endpoint.
    low, high = 1, min(256, cells)
    while low < high:
        mid = (low + high) // 2
        shallow, deep = prices(mid)
        if deep < shallow:
            low = mid + 1
        else:
            high = mid
    return max(min(prices(low)), min(prices(max(1, low - 1))))


def size_and_inputs(n: int) -> tuple[int, int]:
    """Maximum size and the projected input count that attains it."""
    return max(
        (
            36
            + 2 * n
            + 2 * (n - m)
            + 51 * (m < n)
            + min(
                _pair_ceiling(m) if d == 2 else _packed_cost(m, d)
                for d in range(full_depth(m) + 1)
            ),
            m,
        )
        for m in range(1, n + 1)
    )


def size_terms(n: int, _: str) -> dict[str, int]:
    """Return the attained upper envelope across input projections."""
    return {"S": size_and_inputs(n)[0]}
