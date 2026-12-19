"""Written string peaks, including expanded sweep macros and row rules.

Run and shared-subtable rules lead the program; once they finish, what is left is
the literal program.  Terms are taken from that literal, plus the rules'
own cost: G characters of growth, E characters of rules, X steps.
"""

from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import input_weights
from esolangs.generation.template import TemplateToken, layout_fragments
from esolangs.languages.slashes.generator import (
    _DECODE,
    _IDEOGRAPHS,
    _IGNORE,
    _INPUT,
    _ROW_RULES_TO,
    _RUNS,
    _SYMBOLS,
    _UNARY,
    _sweep_rules,
    slashes,
)


def _expand(program: str) -> tuple[str, int, int]:
    """The literal program, the rules' total length and their steps.

    Each rule is one parse step, one per rewrite and one failed search.
    A rule's symbol is one character never formed across a boundary, so
    ``str.replace`` rewrites what the leftmost-first loop would.
    """
    rules = steps = 0
    while (
        len(program) > 2
        and program[0] == "/"
        and (program[1] in _SYMBOLS + _RUNS or ord(program[1]) in _IDEOGRAPHS)
        and program[2] == "/"
    ):
        end = program.index("/", 3)
        symbol, spelled = program[1], program[3:end]
        program = program[end + 1 :]
        rules += end + 1
        steps += program.count(symbol) + 2
        program = program.replace(symbol, spelled)
    return program, rules, steps


def execution_terms(n: int, program: str) -> dict[str, int]:
    """X: the run and shared-subtable rules' steps before the literal program runs.

    D, S, K and P are that program's decoder, entries, sweeps and preamble.
    """
    literal, _, steps = _expand(program)
    terms = _literal_terms(n, literal)
    return {**{name: terms[name] for name in "DSKP"}, "X": steps}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Measure the literal program, plus the rules' growth G and length E.

    While rules run, the unread source never exceeds the literal plus the
    rules not yet run, and the current rule is the rest of E.
    """
    literal, rules, _ = _expand(program)
    grown = {"G": len(literal) - len(program), "E": rules}
    return {**_literal_terms(n, literal), **grown}


def _literal_terms(_: int, program: str) -> dict[str, int]:
    """Measure the decoder, ignored input preamble and sweep layout."""
    from esolangs.languages.slashes.generator import (
        _COUNT,
        _DECODE,
        _DROP_INPUTS,
        _IGNORE,
        _SWEEP,
        _SWEEP_DEF,
        _UNARY,
    )

    prefix, delimiter, data = program.partition(_DECODE)
    if not delimiter:
        rules, rows, _data = program.partition(_DROP_INPUTS)
        # Q marks the row route; R counts its minority-row rules.
        row = {"Q": int(bool(rows)), "R": rules.count("/") // 3}
        return {"C": 0, "D": 0, "S": 0, "P": 0, "X": 0, "M": 0, "K": 0, **row}
    if prefix.startswith(_COUNT):
        # C marks the counted route: the same sweeps after a shorter count.
        body = prefix[len(_COUNT) :]
        macro = body.startswith(_SWEEP_DEF)
        count = len(body) - len(_SWEEP_DEF) if macro else len(body) // len(_SWEEP)
        zero = {"D": 0, "S": 0, "P": 0, "X": 0, "Q": 0, "R": 0}
        return {"C": 1, "M": int(macro), "K": count, **zero}
    slots, _separator, table = data.partition(">")
    size = len(table) // 2
    ignored = slots.count("X")
    preamble = len(_IGNORE) if ignored else 0
    body = prefix[preamble + len(_UNARY) :]
    macro = body.startswith(_SWEEP_DEF)
    count = len(body) - len(_SWEEP_DEF) if macro else len(body) // len(_SWEEP)
    return {
        "C": 0,
        "D": 1,
        "S": size,
        "P": preamble,
        "X": ignored,
        "M": int(macro),
        "K": count,
        "Q": 0,
        "R": 0,
    }


def route_sizes(table: str) -> dict[str, int]:
    """The literal route's length from n=5 (no shared rules); never below the play.

    A constant table, or one built by row rules, gives the shipped program.
    """
    n = len(table).bit_length() - 1
    if constant_output(table) is not None or n <= _ROW_RULES_TO:
        return {"literal": len(slashes(table))}
    weights, bits = input_weights(table, n)
    rules = ("" if 0 not in weights else _IGNORE) + _UNARY
    parts: list[TemplateToken] = [rules + _sweep_rules(bits) + _DECODE]
    for weight in weights:
        if not weight:
            parts.append("X")
        parts.append(_INPUT)
    parts.append(">" + "".join(("qA", "qB")[int(bit)] for bit in bits))
    return {"literal": len(layout_fragments(parts).source)}
