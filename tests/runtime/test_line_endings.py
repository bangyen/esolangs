r"""The one line-ending rule for line-structured source (docs/limitations.md).

LF, CRLF and a lone CR end a line and nothing else does; one final
terminator ends the last line.  Every interpreter splits through
``runtime/_lines.py``, so the scan below refuses a splitter of its own.
"""

import re
from pathlib import Path

import pytest

import esolangs
from esolangs.runtime._lines import line_end, normalize_line_endings, source_lines

_LANGUAGES = Path(esolangs.__file__).parent / "languages"

#: Line splits that disagree with the rule: ``str.splitlines`` (VT, FF, NEL,
#: U+2028 and more), an LF-only split or search, and an LF-only regex class.
_OWN_SPLIT = re.compile(
    r"""\.splitlines\(
      | (?<!normalize_line_endings\(code\))\.split\(\s*"\\n"\s*\)
      | \.(?:find|index|partition)\(\s*"\\n"
      | \[\^(?![^\]]*\\r)[^\]]*\\n[^\]]*\]""",
    re.VERBOSE,
)


@pytest.mark.parametrize(
    ("text", "lines"),
    [
        ("", []),
        ("a", ["a"]),
        ("a\n", ["a"]),
        ("a\r\n", ["a"]),
        ("a\r", ["a"]),
        ("a\n\n", ["a", ""]),
        ("a\r\nb\rc\nd", ["a", "b", "c", "d"]),
        ("\n", [""]),
        ("a\x0bb\x0cc\x85d\u2028e\x1cf", ["a\x0bb\x0cc\x85d\u2028e\x1cf"]),
    ],
)
def test_source_lines_split_at_lf_crlf_and_cr_only(text, lines) -> None:
    """Each case is one reading of the rule, the other controls included."""
    assert source_lines(text) == lines
    kept = source_lines(text, keepends=True)
    assert "".join(kept) == normalize_line_endings(text)
    assert [line.removesuffix("\n") for line in kept] == lines


def test_line_end_stops_where_a_split_would() -> None:
    """A comment "to the end of the line" ends at the split's place."""
    assert line_end("#c\rx", 0) == 2
    assert line_end("#c\r\nx", 0) == 2
    assert line_end("#c\nx", 0) == 2
    assert line_end("#c\x0cx\u2028", 0) == -1


def _interpreter_modules() -> list[Path]:
    paths = [
        path
        for path in _LANGUAGES.rglob("*.py")
        if "tests" not in path.parts
        and (
            path.name in {"interpreter.py", "_parse.py"}
            or "interpreter" in path.parent.name
        )
    ]
    assert len(paths) > 100, paths
    return sorted(paths)


def test_no_interpreter_splits_lines_its_own_way() -> None:
    """Every source split, line search or line-comment class obeys the rule."""
    found = [
        f"{path.relative_to(_LANGUAGES)}:{text[: hit.start()].count(chr(10)) + 1}"
        f": {hit.group()}"
        for path in _interpreter_modules()
        for text in [path.read_text(encoding="utf-8")]
        for hit in _OWN_SPLIT.finditer(text)
    ]
    assert not found, found


@pytest.mark.parametrize(
    "line",
    [
        "lines = code.splitlines()",
        'rows = code.split("\\n")',
        'end = code.find("\\n", i)',
        'first, _, rest = code.partition("\\n")',
        '_COMMENT = re.compile(r"#[^\\n]*")',
    ],
)
def test_the_scan_sees_each_own_split(line) -> None:
    """Positive controls: each splitter the rule forbids is caught."""
    assert _OWN_SPLIT.search(line)


@pytest.mark.parametrize(
    "line",
    [
        "lines = source_lines(code)",
        'lines = normalize_line_endings(code).split("\\n")',
        '_COMMENT = re.compile(r"#[^\\r\\n]*")',
        "words = line.split()",
    ],
)
def test_the_scan_passes_the_rule_s_own_split(line) -> None:
    """Negative controls: the rule's own forms pass."""
    assert not _OWN_SPLIT.search(line)
