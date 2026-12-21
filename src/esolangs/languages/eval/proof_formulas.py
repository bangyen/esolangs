"""Terms of the strings that drop a full table's halves."""

from esolangs.languages.eval.generator import DropPlan, drop_plan


def _plans(n: int) -> list[DropPlan]:
    return [drop_plan(1 << k) for k in reversed(range(n))]


def _commands(plan: DropPlan) -> int:
    """Return the commands a drop runs; each string run ends in one more."""
    size, inner, outer = plan
    if outer == 0:
        return size
    runs = 2 * inner + inner * (size + 3)
    if outer > 1:
        runs = 2 * outer + outer * (runs + 1)
    return runs + 2


def _merged(plans: list[DropPlan]) -> int:
    """Count the ``~~`` pairs cancelled after each string drop."""
    return 2 * sum(plan.outer > 0 for plan in plans)


def _paired(n: int) -> bool:
    """Whether the worst table holds two rows an entry: from four inputs."""
    return n >= 4


def _pushes(n: int) -> int:
    """Return the characters, and stack bits, of the worst table's entries.

    A pair's value costs one character in one of two complementary codings,
    or in both if it repeats the value above, and two otherwise.  The shorter
    coding so takes at most three a two entries, when half the values are
    dear in each; the dear ones are also the two-bit ones.
    """
    return 3 * (1 << n) // 4 if _paired(n) else 1 << n


def drop_terms(n: int, _source: str) -> dict[str, int]:
    """Return D, the characters of every drop."""
    plans = _plans(n - _paired(n))
    return {"D": sum(len(plan.text) for plan in plans) - _merged(plans)}


def command_terms(n: int, _source: str) -> dict[str, int]:
    """Return R, the commands every drop runs."""
    plans = _plans(n - _paired(n))
    return {"R": sum(map(_commands, plans)) - _merged(plans)}


def _strings(plan: DropPlan) -> tuple[list[str], int]:
    """Return the strings a drop nests, outermost first, and their peak on a stack."""
    if plan.outer == 0:
        return [], 0
    literal = plan.text[2 : plan.text.rindex('"')]
    if plan.outer == 1:
        return [literal], 2 * len(literal)
    body = literal[1 : literal.rindex("`")]
    return [literal, body], len(literal) + max(len(literal), 2 * len(body))


def workspace_terms(n: int, _source: str) -> dict[str, int]:
    """Return W: both stacks' peak, the call frames' peak and the active-stack bit."""
    paired, pushes = _paired(n), _pushes(n)
    plans = _plans(n - paired)
    length = pushes + 7 * n + 1 + 11 * paired + drop_terms(n, "")["D"]
    stacks = [pushes + n]
    frames = [8 * length + length.bit_length()]
    cursor = 2 * n + pushes
    for level, plan in enumerate(plans):
        strings, held = _strings(plan)
        # A halving after a string drop starts on the read stack.
        cursor += 5 - (level > 0 and plans[level - 1].outer > 0)
        cursor += len(plan.text) - (plan.outer > 0)
        # Past the first halving every entry left may take two bits.
        entries = (1 << n - level) if level else pushes
        stacks.append(entries + n - level - 1 + 8 * held)
        frames.append(
            8 * length
            + cursor.bit_length()
            + sum(8 * len(text) + len(text).bit_length() for text in strings)
        )
    return {"W": max(stacks) + max(frames) + 1}
