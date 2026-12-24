"""How this collection's generators compare with a golfed one that writes Python.

Informational: nothing here is pinned.  The golfed generators are short because
Python parses and indexes for them, so their own length is a floor, not a goal.
"""

from __future__ import annotations

import ast
import random
from collections.abc import Callable, Iterator
from pathlib import Path
from statistics import median

import esolangs
from esolangs.exceptions import GeneratorCapError
from esolangs.registry import LANGUAGES

#: The shortest found that writes the table out, and one that packs it.
PLAIN = '"print(%r[int(input(),2)])".__mod__'
PACKED = 'lambda t:f"print({int(t[::-1],2)}>>int(input(),2)&1)"'

PACKAGES = Path(esolangs.__file__).parent / "languages"
INPUTS = 8


def golfed(source: str) -> Callable[[str], str]:
    """Return the generator ``source`` spells."""
    generator: Callable[[str], str] = eval(source)
    return generator


def code_size(source: str) -> int:
    """Return ``source``'s characters without comments, docstrings or layout."""
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef)
            and ast.get_docstring(node, clean=False) is not None
        ):
            node.body = node.body[1:] or [ast.Pass()]
    return len(ast.unparse(tree))


def generator_files(package: Path) -> Iterator[Path]:
    """Yield a language's own generator modules; shared ones are not counted."""
    for path in sorted(package.rglob("*.py")):
        parts = path.relative_to(package).parts
        if parts[0] not in ("tests", "interpreter", "__init__.py") and parts[
            -1
        ] not in (
            "certification.py",
            "descriptor.py",
            "interpreter.py",
            "lifecycle.py",
        ):
            yield path


def report() -> list[str]:
    """Return the comparison: program size, then generator source size."""
    rng = random.Random(1847)
    table = "".join(rng.choice("01") for _ in range(1 << INPUTS))
    plain, packed = (len(golfed(source)(table)) for source in (PLAIN, PACKED))
    programs: list[int] = []
    sources: list[int] = []
    for name in esolangs.list_languages():
        if not esolangs.describe(name).boolean_generator:
            continue
        package = PACKAGES / LANGUAGES[name].id
        sources.append(
            sum(code_size(p.read_text("utf-8")) for p in generator_files(package))
        )
        try:
            program = esolangs.generate(name, table, width=None).source
        except GeneratorCapError:
            continue
        if isinstance(program, str):
            programs.append(len(program))
    return [
        f"golfed Python, one random {INPUTS}-input table: {plain} characters with the"
        f" table written out, {packed} packed; {sum(p <= plain for p in programs)} and"
        f" {sum(p <= packed for p in programs)} of {len(programs)} text languages are"
        f" as short (median {median(programs):,.0f})",
        f"golfed Python, generator source: {len(PLAIN)} and {len(PACKED)} characters;"
        f" ours {min(sources):,} to {max(sources):,} (median {median(sources):,.0f},"
        " shared modules not counted)",
    ]
