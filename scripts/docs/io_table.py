"""Render docs/io.md: how each generated program takes its inputs and answers."""

from __future__ import annotations

import pathlib
import re
import tomllib
from typing import Any

import esolangs
from esolangs.registry import LANGUAGES

from .proof_status import splice
from .writing import write_if_changed

ROOT = pathlib.Path(__file__).resolve().parents[2]
PACKAGES = ROOT / "src/esolangs/languages"

#: The stdin cells show these inputs, as docs/usage.md's table does.
_SAMPLE_BITS = [1, 0, 1]
#: A dump whose pattern starts at a labelled line (``Tape:``) reads this
#: package's whole-state print; any other reads the page's own halt output
#: (Caballo's stack, FRACTRAN's n).  The pattern states the whole dump, so
#: the labels shown are those at or above each of the answer's groups.
_LABEL = re.compile(r"(?:\\A)?([A-Z][^:]*):")
_GROUP = re.compile(r"(?<!\\)\((?!\?)")
PAGE_OUTPUT = "page output at halt"
_MODES = {"output": "printed", "termination": "halt/diverge"}
#: A reason over this many words shows its ``[summaries]`` sentence instead.
LONG = 25
_ANSWER_KEYS = (
    "answer_pair",
    "answer_width",
    "final_dumps",
    "dumps_vary_with_n",
    "dumps_extent",
    "dumps_vary_within_n",
)


#: An extent's any-count field, ``{*:text}`` (tests/api/test_answer_shape.py).
_ANY_COUNT = re.compile(r"(?<!\{)\{\s*\*\s*:")


def _shape_cell(key: str, value: str) -> str:
    """Return an ``[answer_shape]`` record, an extent marked when it fixes no count."""
    if key == "dumps_extent" and _ANY_COUNT.search(value.replace("{{", "")):
        return f"{value} (stated up to the count of blank repeats)"
    return value


def _code(text: str) -> str:
    """Return ``text`` as a Markdown code span."""
    fence = "``" if "`" in text else "`"
    pad = " " if text.startswith("`") or text.endswith("`") else ""
    return f"{fence}{pad}{text}{pad}{fence}"


def _cell(text: str) -> str:
    """Return ``text`` safe inside a table cell."""
    return " ".join(text.split()).replace("|", "\\|")


def _toml(name: str) -> dict[str, dict[str, Any]]:
    path = PACKAGES / LANGUAGES[name].id / "language.toml"
    return tomllib.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _page_input(spec: str) -> str:
    """Return the spec's first Input/output sentence, or nothing."""
    match = re.search(r"^Input/output:\n((?:    .*\n?|\n)+)", spec, re.MULTILINE)
    if match is None:
        return ""
    body = " ".join(match.group(1).split())
    sentence = re.match(r".+?\.(?=\s|$)", body)
    return (sentence.group(0) if sentence else body).replace("``", "`")


def shown(text: str, summary: str | None, package: str) -> str:
    """Return ``text``, or past LONG words its summary and a link to the whole.

    A long reason with no summary shows whole, for the docs test to refuse.
    """
    if len(text.split()) <= LONG or summary is None:
        return text
    link = f"../src/esolangs/languages/{package}/language.toml"
    return f"{summary} ([full text]({link}))"


def answer_mode(record: esolangs.LanguageInfo) -> str:
    """Return how the program answers; a halt output is a dump or the page's own."""
    if record.answer_mode != "dump":
        return _MODES[record.answer_mode]
    pattern = record.answer_pattern or ""
    if _LABEL.match(pattern) is None:
        return PAGE_OUTPUT
    text, labels = "", []
    for line in pattern.split(r"\n"):
        label = _LABEL.match(line)
        text = label.group(1).replace(chr(92), "") if label else text
        # A group on a line whose label sits on an earlier line (a grid row).
        if _GROUP.search(line) and _code(text + ":") not in labels:
            labels.append(_code(text + ":"))
    return f"dump ({' or '.join(labels)} line)"


def _printed(name: str, record: esolangs.LanguageInfo) -> tuple[str, str]:
    """Return what the one-input programs answering 0 and 1 print at input 0.

    A termination answer prints nothing, so its cells name the answer itself.
    """
    if record.answer_mode == "termination":
        return record.answer_encoding
    language = esolangs.Language(name)
    outputs = []
    for table in ("00", "11"):
        artifact = language.generate(table)
        if isinstance(artifact, esolangs.TemplateArtifact):
            artifact = artifact.fill([0])
        stdin = language.encode_inputs([0]) if record.reads_input else ""
        outputs.append(language.run(artifact, stdin=stdin).unwrap().output)
    return outputs[0], outputs[1]


def _lines(text: str) -> str:
    """Return ``text`` as one code span per line, spacing kept, for a cell."""
    if not text:
        return "(nothing)"
    body = text.removesuffix("\n")
    shown = [_code(line) if line else "(blank line)" for line in body.split("\n")]
    if body != text:
        shown.append("(then a newline)")
    return "<br>".join(shown).replace("|", "\\|")


def _row(name: str) -> str:
    record = esolangs.describe(name)
    data = _toml(name)
    package = LANGUAGES[name].id
    summaries = data.get("summaries", {})
    if record.parameterized:
        template = esolangs.generate(name, "0110")
        assert isinstance(template, esolangs.TemplateArtifact), name
        ((zero, one),) = set(template.bindings.setters)
        given = f"setters {_code(zero)} / {_code(one)}"
        # `minimal` and `closest` are the setters convention's own reasons; `minimal`
        # first: Minsky Swap's `closest` is about its long form, not the default pair
        # (docs/limitations.md "Parameterized generators"); `pair` covers the rest.
        setters = data.get("setters", {})
        key = next((k for k in ("pair", "minimal", "closest") if k in setters), None)
        reason = (
            shown(setters[key], summaries.get("setters", {}).get(key), package)
            if key
            else "—"
        )
    else:
        stdin = repr(esolangs.encode_inputs(name, _SAMPLE_BITS))
        given = f"{_code(stdin)} ({_code(str(record.input_shape))})"
        sentence = _page_input(record.spec)
        reason = "page input" + (
            f": {shown(sentence, summaries.get('input'), package)}" if sentence else ""
        )
    zero, one = _printed(name, record)
    shape = data.get("answer_shape", {})
    short = summaries.get("answer_shape", {})
    why = "<br>".join(
        f"**{key}:** {shown(_shape_cell(key, shape[key]), short.get(key), package)}"
        for key in _ANSWER_KEYS
        if key in shape
    )
    mode = answer_mode(record)
    head = (name, given, reason)
    tail = (mode, why or "—")
    # The printed cells keep their spacing and line breaks: they are the output.
    cells = [*map(_cell, head), _lines(zero), _lines(one), *map(_cell, tail)]
    return "| " + " | ".join(cells) + " |"


def render() -> str:
    """Return docs/io.md's table, a row per language with a boolean generator."""
    names = sorted(
        (name for name in LANGUAGES if esolangs.describe(name).boolean_generator),
        key=str.casefold,
    )
    # A column would be "—" on all but a few rows, so the caps are one sentence.
    caps = [(n, esolangs.describe(n).generator_max_inputs) for n in names]
    capped = [f"{name} at {cap}" for name, cap in caps if cap]
    return "\n".join(
        [
            "| Language | Input | Input reason | Prints for 0 | Prints for 1"
            " | Answer mode | Output reason |",
            "| --- | --- | --- | --- | --- | --- | --- |",
            *(_row(name) for name in names),
            "",
            f"Input caps (`describe().generator_max_inputs`): {', '.join(capped)};"
            " every other generator takes any n.",
        ]
    )


def update_io(root: pathlib.Path = ROOT) -> bool:
    """Rewrite docs/io.md's table between its markers."""
    path = root / "docs" / "io.md"
    return write_if_changed(path, splice(path.read_text(), "IO-TABLE", render()))
