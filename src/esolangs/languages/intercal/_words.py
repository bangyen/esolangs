"""Pack sixteen truth-table rows per INTERCAL onespot literal."""

from collections.abc import Sequence

from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.template import TemplateLayout, TemplateToken
from esolangs.languages.intercal.generator import _INPUT, _polite, _Statement


def _expression(table: str, start: int, low: int, high: int) -> str:
    parts: list[str] = []
    span = 1 << low

    count = 1 << high
    for k in range(count):
        # Descending leaves put each one-child on the left of its mingle.
        # The binary carry closes exactly the completed ancestor subtrees.
        opening = high if k == 0 else (k & -k).bit_length() - 1
        at = start + (count - 1 - k) * span
        parts.append("'\"" * opening)
        parts.append(f"#{int(table[at : at + span], 2)}")
        done = k + 1
        parts.extend(f"\"~:{level}'" for level in range(1, (done & -done).bit_length()))
        if done < count:
            parts.append("$")
    return '"' + "".join(parts) + '~.1"'


def _fold_stashes(statements: list[_Statement], extra: int) -> None:
    """Reduce saved Boolean blocks with the prefix selectors in reverse order."""
    src, dst = ".3", ".4"
    for level in range(extra):
        statements.extend(("RETRIEVE .2", """.2 <- '#2~"?#1$.2"'"""))
        # Each pass reverses the order of the blocks on the other stash.
        left, right = (src, ".5") if level % 2 == 0 else (".5", src)
        pairs = 1 << (extra - level - 1)
        for _ in range(pairs):
            statements.extend(
                (
                    f"RETRIEVE {src}",
                    f".5 <- {src}",
                    f"RETRIEVE {src}",
                    f"""{dst} <- '"{left}${right}"~.2'""",
                )
            )
            if pairs > 1:
                statements.append(f"STASH {dst}")
        src, dst = dst, src
    statements.append(f"READ OUT {src}")


def _bindings(n: int, kept: Sequence[int], extra: int, high: int) -> list[_Statement]:
    """Bind each physical slot and split the low mask only at an ignored slot."""
    statements: list[_Statement] = []
    address: tuple[TemplateToken, ...] = ("#1",)
    active = 0
    for slot in range(n):
        if active == len(kept) or slot != kept[active]:
            if len(address) > 1:
                statements.append((".1 <- ", *address))
                address = (".1",)
            statements.append((".6 <- ", _INPUT))
            continue
        if active < extra:
            statements.extend(((".2 <- ", _INPUT), "STASH .2"))
        elif active < extra + high:
            j = extra + high - active
            statements.append(
                (f""":{j} <- '"#65535$#0"~"V#65534$'#1$""", _INPUT, """'"'""")
            )
        else:
            level = active - extra - high
            stripes = (1 << (1 << level)) - 1
            address = ("'\"", *address, f'$#0"~"?#{stripes}$', _INPUT, "\"'")
        active += 1
    if len(address) > 1:
        statements.append((".1 <- ", *address))
    return statements


def packed_words(
    table: str, n: int, limit: int, kept: Sequence[int] | None = None
) -> TemplateLayout:
    """Select a word with checkerboard masks, then extract its addressed bit."""
    if kept is None:
        kept = range(n)
    low = min(len(kept), 4)
    high = min(len(kept) - low, limit)
    extra = len(kept) - low - high
    statements = _bindings(n, kept, extra, high)
    if extra:
        for at in range(0, len(table), 1 << (high + low)):
            statements.extend(
                (".3 <- " + _expression(table, at, low, high), "STASH .3")
            )
        _fold_stashes(statements, extra)
    else:
        statements.append("READ OUT " + _expression(table, 0, low, high))
    statements.append("GIVE UP")
    return _polite(statements)


def shortest_words(table: str, n: int, limit: int) -> TemplateLayout:
    """Fold ignored selectors when their dummy bindings cost less."""
    full = packed_words(table, n, limit)
    if n > 4:
        kept = essential_inputs(table, n)
        if len(kept) < n:
            projected = packed_words(read_at(table, kept, n), n, limit, kept)
            if len(projected.source) < len(full.source):
                return projected
    return full
