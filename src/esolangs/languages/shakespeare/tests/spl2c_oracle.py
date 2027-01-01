"""spl2c 1.2.1's grammar as a recognizer: does the reference compiler accept a play?

Transcribed from spl2c's ``grammar.y`` and ``makescanner.c`` (Hasselstrom and
Aslund, 2001).  Tokens are flex's: longest match, case-insensitive, the earlier
rule winning a tie, word lists in ``words.toml``.  A value set takes ``You are``
and a constant with its article, ``You`` and a bare constant, or ``You are as
ADJ as`` and any value, and a constant inside a value needs its article too.
Error productions are left out: spl2c reports each one and writes no code.
"""

from __future__ import annotations

import re
import tomllib
from functools import cache
from pathlib import Path

_PHRASES = [
    "and", "as", "enter", "exeunt", "exit", "heart", "less", "mind", "more", "not",
    "open", "recall", "remember", "speak", "than", "twice",
    "if not", "if so", "let us", "listen to", "proceed to", "return to",
    "the cube of", "the difference between", "the factorial of", "the product of",
    "the quotient between", "the remainder of the quotient between",
    "the square of", "the square root of", "the sum of", "we must", "we shall",
]  # fmt: skip
_ONES = r"(?:i[vx]|vi{0,3}|i{1,3})"
_TENS = r"(?:x[lc]|lx{0,3}|x{1,3})"
_HUNDREDS = r"(?:c[dm]|dc{0,3}|c{1,3})"
_ROMAN = (
    rf"(?:m+{_HUNDREDS}?{_TENS}?{_ONES}?|{_HUNDREDS}{_TENS}?{_ONES}?"
    rf"|{_TENS}{_ONES}?|{_ONES})"
)
_BINARY = {"THE_" + w for w in ("DIFFERENCE_BETWEEN", "PRODUCT_OF", "SUM_OF")} | {
    "THE_QUOTIENT_BETWEEN",
    "THE_REMAINDER_OF_THE_QUOTIENT_BETWEEN",
}
_UNARY = {"THE_CUBE_OF", "THE_FACTORIAL_OF", "THE_SQUARE_OF", "THE_SQUARE_ROOT_OF"}
_PRONOUNS = {"FIRST_PERSON", "FIRST_PERSON_REFLEXIVE", "SECOND_PERSON"}
_ADJECTIVES = {"POSITIVE_ADJECTIVE", "NEUTRAL_ADJECTIVE", "NEGATIVE_ADJECTIVE"}
_POSSESSIVES = {f"{p}_PERSON_POSSESSIVE" for p in ("FIRST", "SECOND", "THIRD")}
_STOPS = {"PERIOD", "QUESTION_MARK", "EXCLAMATION_MARK", "COLON"}


class RefusedError(Exception):
    """spl2c reports an error here and writes no code."""


@cache
def _rules() -> tuple[tuple[re.Pattern[str], str], ...]:
    """Return flex's rules in spl2c's order: word lists, phrases, terminals."""
    words = tomllib.loads(Path(__file__).parents[1].joinpath("words.toml").read_text())
    owned = {
        "FIRST_PERSON_POSSESSIVE": ["mine", "my"],
        "SECOND_PERSON_POSSESSIVE": ["thine", "thy", "your"],
        "THIRD_PERSON_POSSESSIVE": ["his", "her", "its", "their"],
    }
    lists = [(key.upper(), entries) for key, entries in words.items()]
    lists += [*owned.items()]
    lists += [(w.upper().replace(" ", "_"), [w]) for w in _PHRASES]
    rules = [
        (re.compile(re.escape(w).replace(r"\ ", r"\s+"), re.IGNORECASE), token)
        for token, entries in lists
        if token != "POSSESSIVE"
        for w in entries
    ]
    terminals = {":": "COLON", ",": "COMMA", "!": "EXCLAMATION_MARK"}
    terminals |= {r"\[": "LEFT_BRACKET", r"\.": "PERIOD", r"\?": "QUESTION_MARK"}
    terminals |= {r"\]": "RIGHT_BRACKET", _ROMAN: "ROMAN_NUMBER"}
    terminals |= {rf"act\s+{_ROMAN}": "ACT_ROMAN", rf"scene\s+{_ROMAN}": "SCENE_ROMAN"}
    terminals |= {"[a-z0-9]+": "NONMATCH", ".": "NONMATCH"}
    rules += [(re.compile(p, re.IGNORECASE), token) for p, token in terminals.items()]
    return tuple(rules)


def _tokens(play: str) -> list[str]:
    at, out = 0, []
    while at < len(play):
        if play[at].isspace():
            at += 1
            continue
        matches = ((r.match(play, at), token) for r, token in _rules())
        end, token = max(((m.end(), t) for m, t in matches if m), key=lambda x: x[0])
        out.append(token)
        at = end
    return [*out, "EOF"]


class _Play:
    def __init__(self, play: str) -> None:
        self.tokens, self.at = _tokens(play), 0

    def peek(self) -> str:
        return self.tokens[self.at]

    def eat(self, *tokens: str) -> str:
        token = self.peek()
        if token not in tokens:
            raise RefusedError(
                f"token {self.at}: {token}, expected {' or '.join(tokens)}"
            )
        self.at += 1
        return token

    def string(self) -> None:
        start = self.at
        while self.peek() not in {*_STOPS, "LEFT_BRACKET", "RIGHT_BRACKET", "EOF"}:
            self.at += 1
        if self.at == start:
            raise RefusedError(f"token {start}: an empty String")

    def end(self) -> None:
        self.eat("PERIOD", "QUESTION_MARK", "EXCLAMATION_MARK")

    def play(self) -> None:
        """Title, one declaration or more, one act or more."""
        self.string()
        self.end()
        self.declaration()
        while self.peek() == "CHARACTER":
            self.declaration()
        self.act()
        while self.peek() == "ACT_ROMAN":
            self.act()
        self.eat("EOF")

    def declaration(self) -> None:
        self.eat("CHARACTER")
        self.eat("COMMA")
        self.string()
        self.end()

    def header(self, token: str) -> None:
        self.eat(token)
        self.eat("COLON")
        self.string()
        self.end()

    def act(self) -> None:
        """A header and one scene or more."""
        self.header("ACT_ROMAN")
        self.scene()
        while self.peek() == "SCENE_ROMAN":
            self.scene()

    def scene(self) -> None:
        """A header and one entrance, exit or line or more."""
        self.header("SCENE_ROMAN")
        if self.peek() not in ("LEFT_BRACKET", "CHARACTER"):
            raise RefusedError(f"token {self.at}: an empty scene")
        while self.peek() in ("LEFT_BRACKET", "CHARACTER"):
            if self.eat("LEFT_BRACKET", "CHARACTER") == "LEFT_BRACKET":
                self.stage()
                continue
            self.eat("COLON")
            self.sentence()
            while self.peek() not in ("LEFT_BRACKET", "CHARACTER", "EOF"):
                if self.peek() in ("SCENE_ROMAN", "ACT_ROMAN"):
                    break
                self.sentence()

    def characters(self) -> int:
        self.eat("CHARACTER")
        if self.peek() == "AND":
            self.at += 1
            self.eat("CHARACTER")
            return 2
        if self.peek() == "COMMA":
            self.at += 1
            return 1 + self.characters()
        return 1

    def stage(self) -> None:
        verb = self.eat("ENTER", "EXIT", "EXEUNT")
        if verb == "ENTER":
            self.characters()
        elif verb == "EXIT":
            self.eat("CHARACTER")
        elif self.peek() == "CHARACTER" and self.characters() < 2:
            raise RefusedError(f"token {self.at}: Exeunt names a CharacterList")
        self.eat("RIGHT_BRACKET")

    def sentence(self) -> None:
        if self.peek() in ("IF_SO", "IF_NOT"):
            self.at += 1
            self.eat("COMMA")
        verb = self.eat(
            "OPEN", "SPEAK", "LISTEN_TO", "LET_US", "WE_MUST", "WE_SHALL", "BE",
            "RECALL", "REMEMBER", "SECOND_PERSON",
        )  # fmt: skip
        if verb in ("OPEN", "SPEAK", "LISTEN_TO"):
            self.eat("SECOND_PERSON_POSSESSIVE")
            nouns = {"OPEN": ("HEART", "MIND"), "SPEAK": ("MIND",)}
            self.eat(*nouns.get(verb, ("HEART",)))
        elif verb in ("LET_US", "WE_MUST", "WE_SHALL"):
            self.eat("PROCEED_TO", "RETURN_TO")
            self.eat("ACT_ROMAN", "SCENE_ROMAN")
        elif verb == "BE":
            self.value()
            self.comparison()
            self.value()
            self.eat("QUESTION_MARK")
            return
        elif verb == "RECALL":
            self.string()
        elif verb == "REMEMBER":
            self.value()
        elif self.peek() != "BE":
            self.bare()
        elif self.eat("BE") and self.peek() == "AS":
            self.equality()
            self.value()
        else:
            self.constant()
        self.eat("PERIOD", "EXCLAMATION_MARK")

    def equality(self) -> None:
        self.eat("AS")
        self.eat(*_ADJECTIVES)
        self.eat("AS")

    def comparison(self) -> None:
        if self.peek() == "NOT":
            self.at += 1
        if self.peek() == "AS":
            self.equality()
            return
        if self.eat("POSITIVE_COMPARATIVE", "NEGATIVE_COMPARATIVE", "MORE", "LESS") in (
            "MORE",
            "LESS",
        ):
            self.eat("POSITIVE_ADJECTIVE", "NEGATIVE_ADJECTIVE")
        self.eat("THAN")

    def constant(self) -> None:
        if self.eat("NOTHING", "ARTICLE", *_POSSESSIVES) != "NOTHING":
            self.bare()

    def bare(self) -> None:
        """An UnarticulatedConstant: adjectives of the noun's sign, then the noun."""
        signs = set()
        while self.peek() in _ADJECTIVES:
            signs.add(self.eat(*_ADJECTIVES))
        noun = self.eat("POSITIVE_NOUN", "NEUTRAL_NOUN", "NEGATIVE_NOUN")
        wrong = "POSITIVE" if noun == "NEGATIVE_NOUN" else "NEGATIVE"
        if f"{wrong}_ADJECTIVE" in signs:
            raise RefusedError(f"token {self.at}: an adjective of the wrong sign")

    def value(self) -> None:
        token = self.peek()
        if token in _BINARY:
            self.at += 1
            self.value()
            self.eat("AND")
            self.value()
        elif token in _UNARY or token == "TWICE":
            self.at += 1
            self.value()
        elif token in {"CHARACTER", "SECOND_PERSON_REFLEXIVE", *_PRONOUNS}:
            self.at += 1
        else:
            self.constant()


def refusal(play: str) -> str | None:
    """Return where spl2c 1.2.1 refuses ``play``, or ``None`` if it compiles it."""
    try:
        _Play(play).play()
    except RefusedError as error:
        return str(error)
    return None
