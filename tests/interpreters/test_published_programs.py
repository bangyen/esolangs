"""Revision-pinned published programs, independent of this repo's generators.

Each language's ``tests/cases.toml`` holds its wiki page's examples (CC0):
``language``, ``oldid`` and one ``[[examples]]`` table each.  An example has
an ``id``, its ``source`` (or a ``source_file`` relative to the TOML),
optional ``stdin``, and the page's stated output as ``expected`` (or
``expected_file``).  Expected values come from the cited page, not local
execution.  A program from another page (Truth-machine, Cat program, ...)
cites that page's revision as the example's own ``oldid``; its ``expected``
is that page's stated output or the output its task defines.

``stop`` says how the run ends: ``halt`` (default); ``steps`` for a program
that never halts, whose output after ``max_steps`` must start with
``expected``; ``eof`` for one that reads past its input, which these
interpreters refuse rather than invent a value for.  ``decode`` names a
converter from our I/O convention to the page's (bits versus bytes, say).
A halting run is also stepped to completion, unless ``vm = false`` or it
draws on a ``seed``.  ``settings`` holds dialect choices; ``band`` marks a
case past the fast band (``"medium"``).
"""

import tomllib
from pathlib import Path

import pytest

import esolangs
from esolangs.exceptions import ExecutionCapError, InputExhaustedError
from esolangs.vm import complete_vm, make_vm
from tests.support.cases import cases
from tests.support.execution import run_observed

_DIR = Path(__file__).resolve().parents[2] / "src/esolangs/languages"


def _bits(text: str, *, lsb_first: bool) -> str:
    """Pack a stream of '0'/'1' output characters into bytes."""
    bits = [c for c in text if c in "01"]
    chunks = ["".join(bits[i : i + 8]) for i in range(0, len(bits) - 7, 8)]
    return "".join(chr(int(c[::-1] if lsb_first else c, 2)) for c in chunks)


_DECODERS = {
    "bits_lsb": lambda out: _bits(out, lsb_first=True),
    "bits_msb": lambda out: _bits(out, lsb_first=False),
    "unpad": lambda out: "\n".join(line.strip(" \0") for line in out.split("\n")),
    "acgt": lambda out: out.translate(str.maketrans("ACGT", "NNNN")),
    "codes": lambda out: "".join(str(ord(c)) for c in out),
}


def _text(page: Path, example: dict, key: str) -> str:
    if f"{key}_file" in example:
        return (page.parent / example[f"{key}_file"]).read_text(encoding="utf-8")
    return example.get(key, "")


def _cases():
    for page in sorted(_DIR.glob("*/tests/cases.toml")):
        data = tomllib.loads(page.read_text(encoding="utf-8"))
        seen_medium = False
        for example in data.get("examples", []):
            band = example.get("band")
            if band == "medium":
                if seen_medium:
                    continue
                seen_medium = True
            yield pytest.param(
                data["language"],
                page,
                example,
                "https://esolangs.org/w/index.php?oldid="
                f"{example.get('oldid', data['oldid'])}",
                id=f"{page.relative_to(_DIR).parts[0]}-{example['id']}",
                marks=[getattr(pytest.mark, example["band"])]
                if "band" in example
                else [],
            )


def test_every_language_pins_its_wiki_revision() -> None:
    """CreativeScript v2 cited ``oldid = 0``; 40 others cited nothing."""
    ids = [path.parent.name for path in _DIR.glob("*/descriptor.py")]
    assert ids
    assert [i for i in ids if cases(i).get("oldid", 0) <= 0] == []


@pytest.mark.medium
@pytest.mark.parametrize(("language", "page", "example", "citation"), tuple(_cases()))
def test_wiki_examples(language, page, example, citation) -> None:
    source = _text(page, example, "source")
    stdin = example.get("stdin", "")
    expected = _text(page, example, "expected")
    stop = example.get("stop", "halt")
    settings = esolangs.Language(language).settings(**example.get("settings", {}))
    if stop == "halt":
        output = run_observed(
            language,
            source,
            stdin=stdin,
            timeout=5,
            seed=example.get("seed"),
            settings=settings,
        ).output
        if example.get("vm", "seed" not in example):
            vm = make_vm(language, source, stdin=stdin, settings=settings)
            assert complete_vm(vm, max_steps=None) == output, "stepping parity"
    else:
        error = {"steps": ExecutionCapError, "eof": InputExhaustedError}[stop]
        with pytest.raises(error) as info:
            run_observed(
                language,
                source,
                stdin=stdin,
                timeout=5,
                max_steps=example.get("max_steps"),
                settings=settings,
            )
        output = info.value.partial_output
    output = _DECODERS[example["decode"]](output) if "decode" in example else output
    if stop == "steps":
        assert output.startswith(expected), citation
    else:
        assert output == expected, citation
