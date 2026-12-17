"""Immutable language declarations and their scoped lookup indexes."""

from __future__ import annotations

import difflib
import re
import unicodedata
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType

import esolangs
from esolangs.exceptions import ArgumentError, UnknownLanguageError
from esolangs.registry._language import LanguageDeclaration
from esolangs.registry._slug import SUGGESTION_CUTOFF, canonical_id
from esolangs.runtime._validate import _has_backing_type


@dataclass(frozen=True, slots=True, eq=False, init=False, repr=False)
class Catalog:
    """Own a frozen declaration set; derived indexes share the same scope."""

    languages: Mapping[str, LanguageDeclaration]
    _by_id: Mapping[str, str]
    _by_folded: Mapping[str, str]
    _by_origin_slug: Mapping[str, tuple[str, ...]]
    _by_boolean: Mapping[str, LanguageDeclaration]
    _example_stems: Mapping[str, str]
    _runners: Mapping[str, tuple[str, bool]]
    _interpreters: Mapping[str, str]

    def __init__(self, declarations: Iterable[LanguageDeclaration]) -> None:
        try:
            records = tuple(declarations)
        except TypeError as error:
            raise ArgumentError(
                "catalog requires iterable LanguageDeclaration records"
            ) from error
        if any(not _has_backing_type(lang, LanguageDeclaration) for lang in records):
            raise ArgumentError("catalog entries must be LanguageDeclaration records")
        languages = {lang.name: lang for lang in records}
        if len(languages) != len(records):
            raise ArgumentError("catalog language names must be unique")
        ids = {lang.id: lang.name for lang in records}
        if len(ids) != len(records):
            raise ArgumentError("catalog language identifiers must be unique")
        folded: dict[str, str] = {}
        origins: dict[str, list[str]] = {}
        for language in records:
            slug = canonical_id(language.name)
            if slug:
                origins.setdefault(slug, []).append(language.name)
            for spelling in (language.id, language.name, *language.aliases):
                key = _folded_spelling(spelling)
                if key in folded and folded[key] != language.name:
                    raise ArgumentError(
                        "catalog names, identifiers, and aliases must have one owner"
                    )
                folded[key] = language.name
        object.__setattr__(self, "languages", MappingProxyType(languages))
        object.__setattr__(self, "_by_id", MappingProxyType(ids))
        object.__setattr__(self, "_by_folded", MappingProxyType(folded))
        object.__setattr__(
            self,
            "_by_origin_slug",
            MappingProxyType({slug: tuple(owners) for slug, owners in origins.items()}),
        )
        object.__setattr__(
            self,
            "_by_boolean",
            MappingProxyType({lang.id: lang for lang in records if lang.has_backend}),
        )
        stems = {}
        for lang in records:
            if not lang.has_backend or lang.runtime.interpreter is None:
                continue
            # Windows rejects punctuation such as `?`; slash names also need IDs.
            stem = lang.name.lower().replace(" ", "-")
            stems[lang.id] = (
                lang.id.replace("_", "-")
                if re.search(r'[/*()+<>:"\\|?]', stem)
                else stem
            )
        object.__setattr__(self, "_example_stems", MappingProxyType(stems))
        object.__setattr__(
            self,
            "_runners",
            MappingProxyType(
                {
                    lang.name: (lang.runtime.interpreter, lang.runtime.split)
                    for lang in records
                    if lang.runtime.interpreter is not None
                }
            ),
        )
        object.__setattr__(
            self,
            "_interpreters",
            MappingProxyType(
                {
                    lang.name: f"esolangs.languages.{module}.interpreter"
                    for lang in records
                    if (module := lang.runtime.interpreter) is not None
                }
            ),
        )

    def __repr__(self) -> str:
        return f"Catalog({len(self.languages)} languages)"

    def with_language(self, language: LanguageDeclaration) -> Catalog:
        """Return a new scope with one declaration added or replaced."""
        if not _has_backing_type(language, LanguageDeclaration):
            raise ArgumentError("catalog entries must be LanguageDeclaration records")
        return Catalog(({**self.languages, language.name: language}).values())

    def bind(
        self, name: str, *, dialect: esolangs.DialectSettings | None = None
    ) -> esolangs.Language:
        """Bind public operations to this immutable catalog."""
        from esolangs._language import Language as BoundLanguage

        return BoundLanguage(name, catalog=self, dialect=dialect)

    def resolve(self, name: str) -> str:
        """Return the registered display name matching ``name``.

        An exact hit wins; otherwise :func:`canonical_id` makes the lookup case-
        and punctuation-insensitive: ``Brainfuck``, ``brainfuck`` and ``BRAINFUCK``
        all reach the registered ``brainfuck``.  Display names mix conventions, so
        callers cannot guess the spelling.  Only punctuation the name itself has
        may be dropped: ``Piet++`` and ``Brainfuck++`` are other wiki languages,
        and slugging them onto Piet and brainfuck ran the wrong one.  A miss raises
        :class:`UnknownLanguageError` naming the closest registered spellings.
        """
        if not _has_backing_type(name, str):
            # Before ``canonical_id`` touches it: a ``None`` name would otherwise
            # escape as ``'NoneType' object has no attribute 'replace'`` from
            # inside the API.
            raise ArgumentError(
                f"a language name must be a string, got {type(name).__name__}"
            )
        name = str.__str__(name)
        if name in self.languages:
            return name
        match = self._by_folded.get(_folded_spelling(name))
        if match is not None:
            return match
        slug = canonical_id(name)
        match = self._by_id.get(slug)
        if match is not None:
            own = _symbols(match, *self.languages[match].aliases)
            if not _symbols(name) - own:
                return match
        candidates = tuple(
            owner
            for owner in self._by_origin_slug.get(slug, ())
            if not (_symbols(name) - _symbols(owner))
        )
        if len(candidates) == 1:
            return candidates[0]
        close = self._close_ids(name, SUGGESTION_CUTOFF)
        if not close:
            # A short prefix of a long name can fall below the fuzzy cutoff.
            # Suggest it without resolving it:
            # a head unique today turns ambiguous when a language is added.
            head = canonical_id(name).replace("_", "")
            starts = list(
                dict.fromkeys(
                    owner
                    for slug, owner in self._spellings().items()
                    if slug.replace("_", "").startswith(head)
                )
            )
            close = starts if len(head) >= 3 and len(starts) <= 2 else []
        raise UnknownLanguageError(
            name, suggestions=tuple(self._by_id[c] for c in close)
        )

    def _spellings(self) -> dict[str, str]:
        """Map each id and name slug to its language's id.

        A short id (``irc_trench``) shares nothing with its display name, so
        a misspelled name is matched against the name's slug as well.
        """
        spellings = {slug: slug for slug in self._by_id}
        ids = {display: slug for slug, display in self._by_id.items()}
        for slug, owners in self._by_origin_slug.items():
            spellings.setdefault(slug, ids[owners[0]])
        return spellings

    def _close_ids(self, name: str, cutoff: float) -> list[str]:
        """Match slugs, preserving a name's terminal period as fuzzy evidence."""
        key = canonical_id(name)
        punctuated = key + "." if name.rstrip().endswith(".") else key
        spellings = self._spellings()
        candidates = (
            slug
            for slug, owner in spellings.items()
            if not self._by_id[owner].endswith(".")
            or difflib.SequenceMatcher(None, punctuated, slug + ".").ratio() >= cutoff
        )
        close = difflib.get_close_matches(key, candidates, n=2, cutoff=cutoff)
        return list(dict.fromkeys(spellings[slug] for slug in close))


def _folded_spelling(spelling: str) -> str:
    """Compare canonically equivalent spellings without changing display names."""
    decomposed = unicodedata.normalize("NFD", spelling.strip())
    return unicodedata.normalize("NFD", decomposed.casefold())


def _symbols(*names: str) -> Counter[str]:
    """Count the characters a slug drops that are not separators."""
    counts: Counter[str] = Counter()
    for name in names:
        counts |= Counter(
            c
            for c in unicodedata.normalize("NFC", name)
            if not (c.isalnum() or _separator(c))
        )
    return counts


def _origin_spelling(spelling: str) -> str:
    """Keep symbols and accents while treating word separators alike."""
    folded = _folded_spelling(spelling)
    separated = "".join(" " if _separator(c) else c for c in folded)
    return " ".join(separated.split())


def _same_origin_spelling(origin: str, owner: str) -> bool:
    """Match stored ownership without dropping or moving punctuation."""
    if _folded_spelling(origin) == _folded_spelling(owner):
        return True
    key = _origin_spelling(origin)
    return bool(key) and key == _origin_spelling(owner)


def _separator(c: str) -> bool:
    # Whitespace and every dash: ``'\tfor_thorn\n'``, ``'Super\xa0SNUSP'`` and
    # ``'6\u20135'`` resolved before the symbol rule and must still.
    return c.isspace() or c == "_" or unicodedata.category(c) == "Pd"


def get_catalog(catalog: Catalog | None = None) -> Catalog:
    """Choose an explicit scope or the immutable installed catalog."""
    if catalog is None:
        from esolangs.registry._table import CATALOG

        return CATALOG
    if not _has_backing_type(catalog, Catalog):
        raise ArgumentError("catalog must be a Catalog")
    return catalog


def resolve_origin(origin: str, *, catalog: Catalog) -> str | None:
    """Resolve canonical display-name spellings used as stored ownership."""
    origin = str.__str__(origin)
    if origin in catalog.languages:
        return origin
    folded = _folded_spelling(origin)
    owner = catalog._by_folded.get(folded)  # noqa: SLF001 - catalog-owned index
    if owner is not None and folded == _folded_spelling(owner):
        return owner
    slug = canonical_id(origin)
    # IDs can differ from display slugs or point to unrelated languages.
    owners = catalog._by_origin_slug.get(slug, ())  # noqa: SLF001
    matches = tuple(owner for owner in owners if _same_origin_spelling(origin, owner))
    return matches[0] if len(matches) == 1 else None
