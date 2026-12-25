"""Parse Trml's meta-description and match its declared terms."""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from esolangs.runtime.source_hints import syntax_error

_ATOM = re.compile(r"\(([^()]+)\)|[^()]+")


@dataclass(frozen=True, slots=True)
class Variable:
    """A variable occurrence in a declaration or rewrite pattern."""

    name: str


type Pattern = tuple[str | Variable, ...]
type Rule = tuple[Pattern, Pattern]

#: Nested terms followed by recursion, five frames each, before the text is
#: gone through from its end instead.
_DEPTH = 50


def _pattern(source: str) -> Pattern:
    atoms = [
        Variable(match[1]) if match[1] is not None else match[0]
        for match in _ATOM.finditer(source)
    ]
    if sum(
        len(atom) if isinstance(atom, str) else len(atom.name) + 2 for atom in atoms
    ) != len(source):
        raise syntax_error(
            "unmatched parentheses in Trml pattern",
            "enclose each metavariable name in one pair",
        )
    return tuple(atoms)


def parse(source: str) -> tuple[tuple[Pattern, ...], tuple[Rule, ...], str]:
    """Read declarations, rules, and the initial object text."""
    description, separator, subject = "".join(source.split()).partition("$")
    if not separator or "$" in subject or not description.endswith(";"):
        raise syntax_error(
            "Trml needs semicolon-terminated statements followed by '$'",
            "put one $ between the description and object text",
        )
    terms: list[Pattern] = []
    rules: list[Rule] = []
    for statement in description[:-1].split(";"):
        left, colon, right = statement.partition(":")
        if not left or ":" in right:
            raise syntax_error(
                "empty or malformed Trml statement",
                "use one colon in a rule and no colon in a declaration",
            )
        lhs = _pattern(left)
        if colon:
            rhs = _pattern(right)
            variables = {part for part in lhs if isinstance(part, Variable)}
            if any(
                isinstance(part, Variable) and part not in variables for part in rhs
            ):
                raise syntax_error(
                    "unbound Trml replacement variable",
                    "bind the replacement variable on the left side of the rule",
                )
            rules.append((lhs, rhs))
        else:
            terms.append(lhs)
    return tuple(terms), tuple(rules), subject


class _Node(dict[str, "_Node"]):
    """A place in the tree of leading texts, and the patterns whose text ends there."""

    def __init__(self) -> None:
        super().__init__()
        self.held: list[int] = []


class Heads:
    """Patterns by the text they begin with from atom ``at`` on.

    Trying each at every start made a start cost one match per declaration.
    """

    def __init__(self, patterns: Sequence[Pattern], at: int = 0) -> None:
        """File each pattern under its leading text, if it has any."""
        self._root = _Node()
        for order, pattern in enumerate(patterns):
            node = self._root
            head = pattern[at] if at < len(pattern) else ""
            for char in head if isinstance(head, str) else "":
                node = node.setdefault(char, _Node())
            node.held.append(order)

    def at(self, text: str, position: int) -> list[int]:
        """Return in order the patterns that can begin at ``position``."""
        node = self._root
        found = list(node.held)
        while position < len(text) and text[position] in node:
            node = node[text[position]]
            found += node.held
            position += 1
        found.sort()
        return found

    def starts(self) -> re.Pattern[str]:
        """Match wherever some pattern's first character is."""
        if self._root.held:
            return re.compile(".", re.DOTALL)
        chars = "".join(map(re.escape, self._root))
        return re.compile(f"[{chars}]" if chars else r"(?!)")


class Terms:
    """The declared terms, by how they begin."""

    def __init__(self, terms: Sequence[Pattern]) -> None:
        """Part the terms that begin with a variable from the others."""
        self.plain = [term for term in terms if isinstance(term[0], str)]
        self.heads = Heads(self.plain)
        #: Each grows a term already found at the same start.
        self.growing = [
            (term[0], term) for term in terms if isinstance(term[0], Variable)
        ]
        self.growths = Heads([term for _, term in self.growing], 1)


def matches(
    atoms: Pattern,
    text: str,
    start: int,
    chart: Chart,
    bound: dict[Variable, str] | None = None,
) -> Iterator[tuple[int, dict[Variable, str]]]:
    """Match atoms in order, preferring the shortest declared binding.

    ``bound`` holds the first atom's binding if it is already matched.
    """
    states = [(0, start, {}) if bound is None else (1, start, bound)]
    while states:
        index, position, captures = states.pop()
        if index == len(atoms):
            yield position, captures
            continue
        atom = atoms[index]
        literal = atom if isinstance(atom, str) else captures.get(atom)
        if literal is not None:
            if text.startswith(literal, position):
                states.append((index + 1, position + len(literal), captures))
            continue
        assert isinstance(atom, Variable)
        states.extend(
            (index + 1, end, {**captures, atom: text[position:end]})
            for end in sorted(chart[position], reverse=True)
        )


class Chart:
    """The ends of the nonempty terms from each start, found when asked for.

    They depend on later starts alone, and on left recursion at the start.
    """

    def __init__(self, terms: Terms, text: str) -> None:
        """Hold the text; no term is looked for yet."""
        self._terms = terms
        self._text = text
        self._ends: dict[int, set[int]] = {len(text): set()}
        self._depth = 0

    def __getitem__(self, position: int) -> set[int]:
        """Return the ends of the terms that start here."""
        if (ends := self._ends.get(position)) is not None:
            return ends
        if self._depth == _DEPTH:
            # Terms nest past the recursion limit: settle the later starts first.
            for later in range(len(self._text) - 1, position, -1):
                if later not in self._ends:
                    self._settle(later)
        return self._settle(position)

    def _settle(self, position: int) -> set[int]:
        ends = self._ends[position] = set()
        self._depth += 1
        text, terms = self._text, self._terms
        for order in terms.heads.at(text, position):
            term = terms.plain[order]
            ends.update(end for end, _ in matches(term, text, position, self))
        # Only declarations that begin with a variable can depend on a new
        # endpoint at this same start, and each endpoint is grown once.
        fresh = list(ends)
        while fresh and terms.growing:
            middle = fresh.pop()
            for order in terms.growths.at(text, middle):
                name, term = terms.growing[order]
                bound = {name: text[position:middle]}
                for end, _ in matches(term, text, middle, self, bound):
                    if end not in ends:
                        ends.add(end)
                        fresh.append(end)
        self._depth -= 1
        return ends
