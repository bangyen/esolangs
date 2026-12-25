"""Wrap generated programs to a readable width, on token boundaries.

Most generators emit one long line and most languages read a newline as
whitespace. Wrapping is token-aware: slicing every ``width`` can split a
command. It is opt-in because 2D languages read newlines as rows.

Generators declaring a width parameter lay out their own programs.
They preserve structural lines and return a width floor when the requested
width cannot fit whole tokens, statements or routing cells.

``BooleanBackend.wrap_multiline`` marks wrappers that handle structural lines.
Language-owned wrappers preserve their own token and term boundaries;
:func:`wrap_grid` right-aligns instruction cells.
``BooleanBackend.wrap`` names its wrapper; :mod:`esolangs.generation.reflow` selects it.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass
from math import isqrt

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_tokens,
)
from esolangs.generation.token_balance import (
    CELL_ASPECT,
    balanced_token_width,
    rendered_side,
)

# 80: the conventional review/diff width, close to the repo's 88 for Python.
DEFAULT_WIDTH = 80


def wrap_space_delimited(program: str, width: int) -> str:
    """Wrap a whitespace-delimited program, never splitting a token.

    A token longer than ``width`` gets its own line.
    """
    return _join_tokens(program.split(), width, separator=" ")


def wrap_grid(program: str, width: int) -> str:
    """Wrap a whitespace-delimited program into a right-aligned grid.

    Cells of :func:`_cell_width` line the subleq OISCs' columns up so a
    changed operand stays in its column; a wide token spans whole cells
    (:func:`_span`) and never straddles a row.  A row holds whole ``a b c``
    instructions when three cells fit.  Left padding only, and the
    interpreters split on whitespace runs.
    """
    tokens = program.split()
    if not tokens:
        return program
    cell = _cell_width(tokens)
    cells = (width + 1) // (cell + 1)
    if cells >= _INSTRUCTION:
        width = cells // _INSTRUCTION * _INSTRUCTION * (cell + 1) - 1
    return _wrap_grid(tokens, width, cell)


#: Operands per subleq-family instruction; grid rows hold whole instructions.
_INSTRUCTION = 3


def _wrap_grid(
    tokens: list[str], width: int, cell: int, *, left_aligned: bool = False
) -> str:
    """Align ``tokens`` on a lattice whose base cell is ``cell``."""
    # k cells plus k-1 separators.
    per_row = max(1, (width + 1) // (cell + 1))
    lines: list[str] = []
    row: list[str] = []
    used = 0
    padding = {}
    for token in set(tokens):
        span = _span(len(token), cell)
        slot = span * (cell + 1) - 1
        padding[token] = (
            span,
            token.ljust(slot) if left_aligned else token.rjust(slot),
        )
    for token in tokens:
        span, padded = padding[token]
        if row and used + span > per_row:
            lines.append(" ".join(row).rstrip())
            row, used = [], 0
        row.append(padded)
        used += span
    # ``row`` always holds the last row here (empty ``tokens`` returned above).
    if row:  # pragma: no branch - never empty; see above
        lines.append(" ".join(row).rstrip())
    return "\n".join(lines)


def _cell_width(tokens: list[str]) -> int:
    """Return the cell width the bulk of ``tokens`` fits in.

    An outlier at least twice the next distinct width, held by under a tenth
    of the tokens, is dropped and spans cells instead, so a few long literals
    do not pad the whole file.  The share test keeps 2-digit operands in
    their own cells: without it ``{1, 2}`` fired on every subleq-family
    program measured, dropping 31-60% of the tokens and breaking the columns.
    """
    lengths = [len(token) for token in tokens]
    widths = sorted(set(lengths), reverse=True)
    while (
        len(widths) > 1
        and widths[0] >= 2 * widths[1]
        and 10 * sum(length >= widths[0] for length in lengths) < len(lengths)
    ):
        widths.pop(0)
    return widths[0]


def _span(length: int, cell: int) -> int:
    """Return how many whole cells a token of ``length`` characters needs.

    ``k`` cells hold ``k * cell + (k - 1)`` characters.
    """
    cells, remainder = divmod(length + 1, cell + 1)
    if remainder:
        cells += 1
    return max(1, cells)


def _tokens(program: str, pattern: str) -> list[str]:
    """Split ``program`` into the matches of ``pattern``."""
    return re.findall(pattern, program)


def wrap_tokens(program: str, width: int, pattern: str) -> str:
    """Wrap a program whose tokens are the matches of ``pattern``.

    ``pattern`` must tile the program exactly; one that does not is returned
    unwrapped.
    """
    tokens = _tokens(program, pattern)
    if "".join(tokens) != program:
        return program
    return _join_tokens(tokens, width, separator="")


def wrap_chars(program: str, width: int) -> str:
    """Wrap a program whose every character is its own token."""
    return "\n".join(program[i : i + width] for i in range(0, len(program), width))


def _character_slots(layout: TemplateLayout) -> bool:
    """Whether character folding can preserve every input slot."""
    return "\n" not in layout.source and all(
        end == start + 1 for start, end in layout.spans
    )


def can_wrap_template(
    layout: TemplateLayout, wrapper: Callable[[str, int], str] | None
) -> bool:
    """Whether the wrapper can lay out this template's slots."""
    return isinstance(wrapper, TokenWrapper) or (
        wrapper is wrap_chars and _character_slots(layout)
    )


def can_balance_template(
    layout: TemplateLayout, wrapper: Callable[[str, int], str] | None
) -> bool:
    """Whether default balancing can reflow a single line with input slots."""
    return (
        bool(layout.spans)
        and "\n" not in layout.source
        and can_wrap_template(layout, wrapper)
    )


def wrap_character_slots(layout: TemplateLayout, width: int) -> TemplateLayout:
    """Fold a single line with one-character slots and translate their offsets."""
    spans = tuple(
        (offset, offset + 1)
        for start, _ in layout.spans
        for offset in (start + start // width,)
    )
    return TemplateLayout(wrap_chars(layout.source, width), spans, layout.setters)


def balance_character_slots(layout: TemplateLayout) -> TemplateLayout:
    """Balance one-character slots using the same whole-token fit as text."""
    width = balanced_token_width(list(layout.source))
    fitted = wrap_character_slots(layout, width)
    return min(layout, fitted, key=lambda candidate: balance_score(candidate.source))


def _join_tokens(tokens: list[str], width: int, separator: str) -> str:
    """Pack ``tokens`` into lines of at most ``width`` characters."""
    lines: list[str] = []
    current = ""
    for token in tokens:
        candidate = token if not current else current + separator + token
        if current and len(candidate) > width:
            lines.append(current)
            current = token
        else:
            current = candidate
    if current:
        lines.append(current)
    return "\n".join(lines)


# Dimensional's operands, all of which a break would split.  ``_number``
# takes an optional ``~`` and a digit run for ``<``, ``>``, ``$``, ``{``,
# ``?`` and ``!``; ``=`` takes exactly two hex digits and ``:`` exactly one
# character, newline included.  Binding a pair the interpreter would not
# have read -- a ``:`` inside a ``*`` comment -- only costs a break.
_DIMENSIONAL_COMMAND = r"[<>$?!{]~?\d*|=[\s\S]{0,2}|:[\s\S]?|[\s\S]"

# 6-5's ``7``/``8`` take the next character, whatever it is (the
# interpreter's tokenizer merges the pair blind), so this matches any
# character, not ``[0-9A-Z]`` (``_operand("7\n")`` is -45).  ``7n`` skips the
# next *token*, a newline included (``706A`` leaves cell 0, ``70\n6A`` cell
# 6), so it swallows the instruction it guards, operand included; ``8n``
# counts ``4`` markers and needs no pairing.
_SIX_FIVE_COMMAND = r"7[\s\S](?:[78][\s\S]|[\s\S])|8[\s\S]|[\s\S]"


# A newline inside a bracketed literal prints.  Eval keeps each ``?x``
# conditional whole; its generator only runs its strings, where a newline is
# no command.
_BRACKET_LITERAL = r"\[[^\]]*\]|."
_EVAL_UNIT = r"\?.|."

# FALSE ``'`` pushes the *next* character, so ``'0`` is one token and a
# newline between the two pushes 10 instead of 48. Decimal integers must
# also stay whole. Generated programs have no comments or strings.
_FALSE_COMMAND = r"'[\s\S]|[0-9]+|[\s\S]"

# Unlambda ``.x`` and ``?x`` take the next character too: a break inside
# ``.0`` prints a newline, and one inside ``?0`` asks about one.
_UNLAMBDA_COMMAND = r"[.?][\s\S]|[\s\S]"


@dataclass(frozen=True)
class TokenWrapper:
    """A wrapper that breaks only between matches of ``pattern``.

    :func:`balance_program` fits the same tokens, reading ``pattern`` off it.
    """

    pattern: str

    def __call__(self, program: str, width: int) -> str:
        """Wrap ``program`` to ``width`` between tokens."""
        return wrap_tokens(program, width, self.pattern)

    def _template_tokens(self, layout: TemplateLayout) -> list[TemplateToken] | None:
        tokens: list[TemplateToken] = []
        for fragment in layout.fragments():
            if isinstance(fragment, InputSlot):
                tokens.append(fragment)
                continue
            literal = re.findall(self.pattern, fragment)
            if "".join(literal) != fragment:
                return None
            tokens.extend(literal)
        return tokens

    def wrap_template(
        self, layout: TemplateLayout, width: int, *, char: str = TEMPLATE_CHAR
    ) -> TemplateLayout:
        """Fold between complete tokens, including the template's slots."""
        tokens = self._template_tokens(layout)
        return (
            layout
            if tokens is None
            else layout_tokens(tokens, width, char=char, separator="")
        )

    def fit_template(
        self,
        layout: TemplateLayout,
        *,
        minimum: int = 1,
        maximum: int | None = None,
        char: str = TEMPLATE_CHAR,
    ) -> TemplateLayout:
        """Choose a token fit while preserving each input slot."""
        tokens = self._template_tokens(layout)
        if tokens is None:
            return layout
        width = balanced_token_width(
            [
                "x" * len(token) if isinstance(token, InputSlot) else token
                for token in tokens
            ],
            minimum=minimum,
            maximum=maximum,
        )
        return layout_tokens(tokens, width, char=char, separator="")

    def balance_template(
        self, layout: TemplateLayout, *, char: str = TEMPLATE_CHAR
    ) -> TemplateLayout:
        """Compare the original and the fitted layout."""
        fitted = self.fit_template(layout, char=char)
        return min(
            layout, fitted, key=lambda candidate: balance_score(candidate.source)
        )


_dimensional = TokenWrapper(_DIMENSIONAL_COMMAND)
_six_five = TokenWrapper(_SIX_FIVE_COMMAND)
_false = TokenWrapper(_FALSE_COMMAND)
_unlambda = TokenWrapper(_UNLAMBDA_COMMAND)
_bracket_literal = TokenWrapper(_BRACKET_LITERAL)
_eval = TokenWrapper(_EVAL_UNIT)


def balance_width(program: str) -> int:
    """Return the best character-fold width for the default rendered area.

    The least side S with CELL_ASPECT * ceil(area/S) <= S, then the fewest
    columns keeping its ceil(area/S) rows: exact for a pure character fold.
    """
    return _balance_area_width(sum(map(len, program.split("\n"))))


def _balance_area_width(area: int) -> int:
    area = max(1, area)
    side = isqrt(CELL_ASPECT * area - 1) + 1
    while CELL_ASPECT * -(-area // side) > side:
        side += 1
    return -(-area // -(-area // side))


def _balance_candidates(width: int) -> range:
    """Try the nearest widths in the same order for text and gzip."""
    return range(max(1, width - 1), width + 2)


def _balance_character_width(size: int) -> int:
    """Score a single-line character fold without allocating any candidates."""

    def score(width: int) -> tuple[int, int, int]:
        height = max(1, -(-size // width))
        columns = min(size, width)
        return rendered_side(columns, height), size + height - 1, columns

    widths: tuple[int, ...] = (
        max(1, size),
        *_balance_candidates(_balance_area_width(size)),
    )
    return min(widths, key=score)


def _token_fit(program: str, tokens: list[str], separator: str = "") -> str:
    """Return ``program`` or its tokens at their balanced width, the squarer."""
    width = balanced_token_width(tokens, separator)
    return min(program, _join_tokens(tokens, width, separator), key=balance_score)


def balance_score(program: str) -> tuple[int, int, int]:
    """Rank rendered shapes by the side of their least square, length, then width."""
    rows = program.split("\n")
    width = max(map(len, rows), default=0)
    return rendered_side(width, len(rows)), len(program), width


def align_fields(program: str, fields: int) -> str:
    """Pad each line's first ``fields`` space-separated fields into columns.

    A column of integers is right-aligned, any other left-aligned; a line's
    last field is never padded.  Only the leading fields, since padding
    every field costs 19-425% at n=2..8 where these cost under 9%
    (notes/field-columns/).
    """
    rows = [line.split(" ") for line in program.split("\n")]
    width = [
        max((len(row[k]) for row in rows if len(row) > k + 1), default=0)
        for k in range(fields)
    ]
    numeric = [
        all(row[k].lstrip("-").isdigit() for row in rows if len(row) > k + 1)
        for k in range(fields)
    ]
    lines = []
    for row in rows:
        head = [
            row[k].rjust(width[k]) if numeric[k] else row[k].ljust(width[k])
            for k in range(min(fields, len(row) - 1))
        ]
        lines.append(" ".join(head + row[len(head) :]))
    return "\n".join(lines)
