"""Languages chosen by what they are, so a shared test names none."""

from collections.abc import Callable
from typing import Any

import pytest

import esolangs


def languages(**facts: Any) -> list[str]:
    """Every language whose ``describe()`` has these facts, in list order."""
    found = []
    for name in esolangs.list_languages():
        described = esolangs.describe(name) if facts else None
        if all(getattr(described, key) == value for key, value in facts.items()):
            found.append(name)
    return found


def first(**facts: Any) -> str:
    """Return the first match or skip; use ``one`` for empty import-time picks."""
    found = languages(**facts)
    if not found:
        pytest.skip(f"no registered language has {facts}")
    return found[0]


def one(**facts: Any) -> list[str]:
    """:func:`first` as a list, empty when no language has the facts.

    For ``parametrize``: an empty list skips the test instead of failing
    collection, so removing the only language with a fact skips its tests.
    """
    return languages(**facts)[:1]


def one_where(test: Callable[[esolangs.LanguageInfo], bool], **facts: Any) -> list[str]:
    """:func:`one`, narrowed further by ``test`` on the ``describe()`` record."""
    return [n for n in languages(**facts) if test(esolangs.describe(n))][:1]


def spread(*keys: str, **facts: Any) -> list[str]:
    """The first language for each distinct combination of ``keys``' values.

    One per way of doing something -- each input shape, each answer mode --
    so a test covers every mechanism the registry has, and a mechanism that
    leaves with its last language simply drops out.
    """
    seen: dict[tuple[object, ...], str] = {}
    for name in languages(**facts):
        described = esolangs.describe(name)
        seen.setdefault(tuple(getattr(described, key) for key in keys), name)
    return list(seen.values())


def diverging_table(language: str, table: str = "0110") -> str:
    """``table``, or ``0101...`` where it is past the generator's cap: both diverge."""
    try:
        esolangs.generate(language, table)
    except esolangs.GeneratorCapError:
        return "01" * (len(table) // 2)
    return table
