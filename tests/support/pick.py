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
    """Return the first match, failing when none has the facts.

    The facts come from ``describe()``, which is under test: a pick that
    comes out empty is a regression, never a reason to skip.
    """
    found = languages(**facts)
    if not found:
        pytest.fail(f"no registered language has {facts}")
    return found[0]


def one(**facts: Any) -> list[str]:
    """:func:`first` as a list, for ``parametrize``.

    An empty list fails collection (``empty_parameter_set_mark`` in the
    pytest config), so a ``describe()`` that stops reporting a fact fails
    the tests that pick on it instead of skipping them.
    """
    return languages(**facts)[:1]


def one_where(test: Callable[[esolangs.LanguageInfo], bool], **facts: Any) -> list[str]:
    """:func:`one`, narrowed further by ``test`` on the ``describe()`` record."""
    return [n for n in languages(**facts) if test(esolangs.describe(n))][:1]


def spread(*keys: str, **facts: Any) -> list[str]:
    """The first language for each distinct combination of ``keys``' values.

    One per way of doing something -- each input shape, each answer mode --
    so a test covers every mechanism the registry has.  A mechanism that
    leaves with its last language drops out; an empty spread fails
    collection like an empty :func:`one`.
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
