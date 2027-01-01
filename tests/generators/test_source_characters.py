"""Generated source holds no control code but newline and tab (docs/limitations.md)."""

import itertools
import random
import re
import unicodedata

import pytest

import esolangs
from esolangs.registry import LANGUAGES
from tests.support.generator_support import assert_cap_allowed

GENERATORS = sorted(
    name for name, lang in LANGUAGES.items() if lang.backend is not None
)

_N3 = ["".join(bits) for bits in itertools.product("01", repeat=8)]
#: Every table through n=2 and 16 of n=3: FALSE's and Taglate's control codes
#: came from n=2 and 3 (2027-01-01).  All 256 of n=3 take a minute at width 1
#: (B-tapemark 36 s), so they are slow.
SMALL = [
    "".join(bits) for n in (1, 2) for bits in itertools.product("01", repeat=1 << n)
] + _N3[::17]
#: The rest of n=3, random 1847 at n=5, and n=8, where Befunge's DEL and NUL
#: came from: random 1847 and a sparse table.
LARGE = [
    *(table for at, table in enumerate(_N3) if at % 17),
    f"{random.Random(1847).getrandbits(32):032b}",
    f"{random.Random(1847).getrandbits(256):0256b}",
    "".join("1" if row % 37 == 5 else "0" for row in range(256)),
]

#: ASCII control codes but tab and newline, and DEL.
_ASCII_CONTROL = re.compile("[\x00-\x08\x0b-\x1f\x7f]")


def _offending(text: str) -> list[str]:
    """The code points of ``text`` the rule bans: C0, C1, DEL and unassigned."""
    if text.isascii():
        return [f"U+{ord(c):04X}" for c in _ASCII_CONTROL.findall(text)]
    return [
        f"U+{ord(c):04X}"
        for c in text
        if c not in "\n\t" and unicodedata.category(c) in ("Cc", "Cn")
    ]


def test_the_check_names_every_banned_code_point() -> None:
    # Positive control: each banned kind, and none of the allowed ones.
    assert _offending("a\0b\x1b\x7f\n\t ") == ["U+0000", "U+001B", "U+007F"]
    assert _offending("\x85\U00015585\U00020000é") == ["U+0085", "U+15585"]
    assert _offending("ab c\n\td~") == []


#: A compressed-source generator's width=1 programs run to 57 million
#: characters on these tables (Unary, 6.7 s each, 19 s in all); CI's slower
#: runner passed the medium band's hard stop (run 53148014097).
@pytest.mark.medium
@pytest.mark.parametrize(
    "language",
    [
        pytest.param(name, marks=pytest.mark.slow)
        if LANGUAGES[name].runtime.compressed_source
        else name
        for name in GENERATORS
    ],
)
def test_small_tables_have_no_control_code(language: str) -> None:
    _check(language, SMALL)


@pytest.mark.slow
@pytest.mark.parametrize("language", GENERATORS)
def test_n3_and_n8_tables_have_no_control_code(language: str) -> None:
    _check(language, LARGE)


def _check(language: str, tables: list[str]) -> None:
    """Fail naming the language, the table, the layout and the code points."""
    bad: dict[tuple[str, int | None], list[str]] = {}
    for table in tables:
        for width in (None, 1):
            try:
                source = esolangs.generate(language, table, width=width).source
            except esolangs.GeneratorCapError:
                assert_cap_allowed(language, len(table).bit_length() - 1)
                continue
            if isinstance(source, esolangs.CompressedText):
                chunks = list(source.chunks())
            elif isinstance(source, str):
                chunks = [source]
            else:
                return  # a raster has no characters
            if found := [c for chunk in chunks for c in _offending(chunk)]:
                bad.setdefault((table[:32], width), sorted(set(found)))
    assert not bad, f"{language}: {len(bad)} programs, first {next(iter(bad.items()))}"
