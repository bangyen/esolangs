"""docs/io.md's reason cells stay short: a long reason shows its summary."""

from __future__ import annotations

import pathlib
import re
import tomllib

import esolangs
from esolangs.registry import LANGUAGES
from scripts.docs.io_table import LONG, _page_input, shown

ROOT = pathlib.Path(__file__).resolve().parents[2]
#: A summary plus the "page input:" prefix and the "(full text)" link.
CAP = LONG + 5
_LINK = re.compile(r"\[([^]]*)\]\([^)]*\)")


def _words(entry: str) -> int:
    """Return the words a reader sees in one reason, its key and link URL aside."""
    return len(_LINK.sub(r"\1", re.sub(r"^\*\*\w+:\*\* ", "", entry)).split())


def _overlong(cell: str) -> list[str]:
    """Return the entries of a reason cell over CAP words."""
    return [entry for entry in cell.split("<br>") if _words(entry) > CAP]


def test_no_reason_cell_is_long() -> None:
    text = (ROOT / "docs/io.md").read_text(encoding="utf-8")
    table = text.split("<!-- IO-TABLE:START -->")[1].split("<!-- IO-TABLE:END -->")[0]
    rows = [line for line in table.splitlines() if line.startswith("| ")][2:]
    assert rows
    long = [
        entry
        for row in rows
        for column in (3, 7)
        for entry in _overlong(re.split(r"(?<!\\)\|", row)[column])
    ]
    assert long == []


def test_a_long_reason_without_a_summary_fails() -> None:
    """Positive control: a reason past CAP words with no summary shows whole."""
    reason = " ".join(["word"] * (CAP + 1))
    assert _overlong(shown(reason, None, "package"))
    assert not _overlong(shown(reason, "A summary.", "package"))


def _summaries() -> list[tuple[str, str, str | None]]:
    """Return each recorded summary as (where, summary, the full text it stands for)."""
    found = []
    for name, info in LANGUAGES.items():
        path = ROOT / "src/esolangs/languages" / info.id / "language.toml"
        if not path.exists():
            continue
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        summaries = data.get("summaries", {})
        for key, summary in summaries.items():
            if key == "input":
                found.append(
                    (
                        f"{info.id}: input",
                        summary,
                        _page_input(esolangs.describe(name).spec),
                    )
                )
            else:
                full = data.get(key, {})
                found.extend(
                    (f"{info.id}: {key}.{sub}", text, full.get(sub))
                    for sub, text in summary.items()
                )
    return found


def test_each_summary_is_short_and_stands_for_a_long_reason() -> None:
    summaries = _summaries()
    assert summaries
    bad = [
        where
        for where, summary, full in summaries
        if not isinstance(summary, str)
        or full is None
        or len(full.split()) <= LONG
        or len(summary.split()) > LONG
        or len(summary) >= len(full)
    ]
    assert bad == []
