"""Interpreter for Taglate.

Syntax and execution:
    The first line seeds a queue of integers (0-65535, wrapping); the rest
    hold commands: arithmetic ``a``-``d``, rotate/discard ``e``/``f``, loops
    ``gy``/``gz``, char I/O ``h``/``i``, ``j`` toggle-counter, and ``t``,
    which replaces the queue with a Google Translate URL of its text.  A
    non-command character (and a lone ``g``) is **skipped**, so ``qqq`` runs
    cleanly where a word-command queue language would reject it.  An entered
    ``gy`` needs no partner.  ``t`` keeps the RFC 3986 unreserved set and
    ``%XX``-encodes the rest (uppercase hex, wider above 255), narrower than
    the real page's ``!$'()*,/:;?@`` and ``+`` but within the spec.

Input/output:
    ``h`` reads a character and ``i`` prints one.  ``h`` at EOF raises.

Errors:
    ProgramError: ``gy``/``gz`` with no partner, when it would jump.
    InputExhaustedError: ``h`` at EOF.
    HaltError: division by zero; popping an empty queue.

Decisions:
    * An empty queue counts as not zero for loop conditions (``gy``
      enters, ``gz`` jumps back): the page's Cat (an empty first line, then
      ``gyhigz``) starts on an empty queue and copies its input only so; it
      ends on EOF.  Reading empty as 0 skipped its loop and printed nothing.
      The page's URL example (``tgyigz``) still prints its whole URL, then
      ``i`` pops the emptied queue and halts with an error.  No reading
      ends both cleanly: the Cat needs ``gz`` to loop on an empty queue,
      the URL example needs it to exit.
    * A character above U+FFFF (seed or ``h``) is one value, its code
      point mod 65536, not a UTF-16 surrogate pair ("typically
      represented as UTF-16" leaves it open).
    * ``c`` and ``d`` pop both operands like ``a`` and ``b``; ``d`` floors.
    * Command lines are joined, so a token may span a line break.
    * The first line is data, every character of it a queue value: the page
      says it "can contain anything except newlines".  So a character that
      is skipped on a command line (dropped when the lines are tokenized,
      taking no step) is a value when it stands in the first line.
"""

import re
from collections.abc import Iterable, Mapping
from functools import lru_cache, partial
from types import MappingProxyType
from typing import Any, NamedTuple

from esolangs.exceptions import HaltError
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import HALTED_REPORT, CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._source import native_text_source
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_split_source
from esolangs.runtime.brackets import unmatched
from esolangs.runtime.io import IO, _BufferedOutput

_TOKEN = re.compile(r"g[yz]|[abcdefhijt]")


def _tokens(commands: str) -> list[str]:
    """Split a command string into tokens; ``gy``/``gz`` are two-char."""
    return _TOKEN.findall(commands)


def _match(tokens: list[str]) -> dict[int, int]:
    """Map each ``gy`` to its ``gz`` partner and vice versa."""
    stack: list[int] = []
    res: dict[int, int] = {}
    for i, tok in enumerate(tokens):
        if tok == "gy":
            stack.append(i)
        elif tok == "gz" and stack:
            j = stack.pop()
            res[j] = i
            res[i] = j
    return res


@lru_cache(maxsize=8)
def _program(commands: str) -> tuple[tuple[str, ...], Mapping[int, int]]:
    """Return immutable tokens and loop partners for a command string."""
    tokens = _tokens(commands)
    return tuple(tokens), MappingProxyType(_match(tokens))


_URL_SAFE = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_.~",
)
_PREFIX = "https://translate.google.com/?sl=en&tl=es&text="
_SUFFIX = "&op=translate"


def percent_encode(text: str) -> str:
    """Return ``text`` with every character outside ``_URL_SAFE`` escaped."""
    return "".join(c if c in _URL_SAFE else f"%{ord(c):02X}" for c in text)


def _google_url(queue: Iterable[int]) -> str:
    return _PREFIX + percent_encode("".join(map(chr, queue))) + _SUFFIX


#: One instant of a run: ``(queue, ind)`` -- the queue of 16-bit values and
#: the token cursor.  A value the transitions below map forward, with the
#: queue as a ``tuple`` for the same reason.
#:
#: The tokens and their ``gy``/``gz`` pairing are not here: neither changes
#: during a run, so a step is given them rather than carrying them.
type _State = tuple[tuple[int, ...], int]


def _pop(state: _State) -> tuple[int, _State]:
    """Return the front value and the state without it.

    Raises :class:`HaltError` on an empty queue.
    """
    queue, ind = state
    if not queue:
        raise HaltError(
            "the queue is empty, so there is nothing to pop",
            hint="enqueue a value before removing one from the queue",
        )
    return (queue[0], (queue[1:], ind))


def _push(state: _State, value: int) -> _State:
    """Return ``state`` with ``value`` on the back of the queue."""
    queue, ind = state
    return ((*queue, value % 65536), ind)


def _advance(
    state: _State,
    tok: str,
    match: Mapping[int, int],
    byte: int | None = None,
) -> _State:
    """Return the state after executing ``tok``.

    Pure; ``i``'s value is popped here and handed back, ``h``'s byte
    arrives as ``byte``.  Popping is threaded so ``a``/``c`` on a one-value
    queue lose it before the second pop halts, as the original did.  ``d``
    does not wrap and halts on zero.
    """
    queue, ind = state
    if tok in ("a", "b", "c", "d"):
        if len(queue) < 2:
            _x, remaining = _pop(state)
            _pop(remaining)
        x, y = queue[0], queue[1]
        if tok == "a":
            result = x + y
        elif tok == "b":
            result = x - y
        elif tok == "c":
            result = x * y
        else:
            if not y:
                raise HaltError(
                    f"'d' divides {x} by the queued {y}, which is zero",
                    hint="ensure the divisor is nonzero before dividing",
                )
            result = x // y
        state = _push((queue[2:], ind), result)
    elif tok == "e":
        x, state = _pop(state)
        state = _push(state, x)
    elif tok == "f":
        _x, state = _pop(state)
    elif tok == "gy":
        if queue and queue[0] == 0:
            state = (queue, _partner(match, ind, "gy"))
    elif tok == "gz":
        if not queue or queue[0] != 0:
            state = (queue, _partner(match, ind, "gz"))
    elif tok == "h":
        state = _push(state, byte if byte is not None else 0)
    elif tok == "i":
        # The pop happens here; the caller prints what it finds missing.
        _x, state = _pop(state)
    elif tok == "j":
        value, state = _pop(state)
        state = _push(state, (value - 1) % 65536 if value else 1)
    else:  # "t"
        state = (tuple(ord(c) for c in _google_url(queue)), ind)

    return (state[0], state[1] + 1)


def _partner(match: Mapping[int, int], ind: int, tok: str) -> int:
    """Return the token index ``ind`` jumps to, rejecting an unmatched one."""
    partner = match.get(ind)
    if partner is None:
        # The position is the *token* index, which is what Taglate counts:
        # its program is a token list, not a character string.
        raise unmatched(tok, ind)
    return partner


#: How many values a token pops before it can fail.  ``d`` takes both of
#: its operands before testing the divisor, so a halt on division by zero
#: has still consumed two.
_POPS = {"a": 2, "b": 2, "c": 2, "d": 2, "e": 1, "f": 1, "i": 1, "j": 1}


_WORKSPACE_MODEL = WorkspaceModel(
    "taglate-v1", ("queue", "instruction", "input_cursor")
)


class _Image(NamedTuple):
    queue: tuple[int, ...]
    tokens: tuple[str, ...]
    match: Mapping[int, int]


def _prepare_source(code: list[str]) -> _Image:
    queue = tuple(ord(c) % 65536 for c in code[0]) if code else ()
    tokens, match = _program("".join(code[1:]))
    return _Image(queue, tokens, match)


class _Machine:
    """The queue and cursor for one Taglate invocation.

    A loop whose head never zeroes is a finite-state cycle the hang
    detector can prove.
    """

    def __init__(self, code: list[str] | _Image, io: IO) -> None:
        self.io = io
        image = code if isinstance(code, _Image) else _prepare_source(code)
        self.queue, self.tokens, self.match = image
        self.ind = 0
        self._fault: tuple[tuple[object, ...], tuple[str, ...]] | None = None
        self._writer = _BufferedOutput()

    # The queue is ``_cells[_head:]``: a push appends and a pop moves the
    # head, where a tuple copied all T cells per command.

    @property
    def queue(self) -> tuple[int, ...]:
        return tuple(self._cells[self._head :])

    @queue.setter
    def queue(self, values: tuple[int, ...]) -> None:
        self._cells = list(values)
        self._head = 0

    def _shift(self, popped: int, pushed: Iterable[int] = ()) -> None:
        """Pop ``popped`` cells and push ``pushed``, dropping a long dead front."""
        self._cells.extend(pushed)
        self._head += popped
        if self._head > 1024 and 2 * self._head > len(self._cells):
            del self._cells[: self._head]
            self._head = 0

    def bulk(self) -> bool:
        """Run a whole ``e`` or ``f`` run at once; False for another command."""
        tok, size = self.tokens[self.ind], len(self._cells) - self._head
        if tok not in ("e", "f") or not size:
            return False
        end = self.ind + 1
        while end < len(self.tokens) and self.tokens[end] == tok:
            end += 1
        if tok == "e":
            offset = (end - self.ind) % size
            self._shift(offset, self._cells[self._head : self._head + offset])
            self.ind = end
        else:
            consumed = min(end - self.ind, size)
            self._shift(consumed)
            self.ind += consumed
        return True

    @property
    def halted(self) -> bool:
        """Whether the cursor has passed the last token."""
        return self.ind >= len(self.tokens)

    # The VM's language-shaped view: Queue + token cursor; ip the cursor, memory the
    # queue.

    @property
    def memory(self) -> list[int]:
        """The addressable cells."""
        return list(self.queue)

    def _instruction(self) -> int | WorkspaceVariant:
        if self._fault is not None:
            return WorkspaceVariant("halt_fault", (self.ind, *self._fault))
        accepted = self._writer.accepted
        return (
            WorkspaceVariant("pending_output", (self.ind, accepted))
            if accepted
            else self.ind
        )

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture semantic components independently of cycle grouping."""
        return _WORKSPACE_MODEL.capture(
            queue=self.queue,
            instruction=self._instruction(),
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        boundary = (self.queue, self.ind, self.io.progress())
        if self._fault is not None:
            return (*boundary, self._fault)
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        """Execute one token, advancing the cursor.

        ``i`` prints the value the transition is about to pop, read before
        the call.  A failed step still writes the state back, so the queue
        is left as the original left it.
        """
        if self._fault is not None:
            args, notes = self._fault
            error = HaltError(*args)
            for note in notes:
                error.add_note(note)
            raise error
        if self.halted:
            return
        tok = self.tokens[self.ind]

        byte = self.io.input_char() if tok == "h" else None
        if tok == "i" and self._head < len(self._cells):
            char, ind = _tick(self._cells[self._head], self.ind)
            self._writer.write(self.io, char, first=partial(self.io.print_char, char))
            self._shift(1)
            self.ind = ind
            return
        if tok == "t":
            self.queue, self.ind = _advance((self.queue, self.ind), tok, self.match)
            return

        # Every other token reads at most the two front cells and pushes one.
        front = tuple(self._cells[self._head : self._head + 2])
        popped = min(_POPS.get(tok, 0), len(front))
        try:
            after, self.ind = _advance((front, self.ind), tok, self.match, byte)
        except HaltError as error:
            # The successful pops stand, but the failed command cannot restart.
            self._shift(popped)
            self._fault = error.args, tuple(getattr(error, "__notes__", ()))
            raise
        self._shift(popped, after[len(front) - popped :])


def _tick(front: int, ind: int) -> tuple[str, int]:
    """Return ``i``'s character and the cursor once it is accepted."""
    return chr(front), ind + 1


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain queue seed, tokens and loop partners across invocations."""
    source = require_split_source(source, options, "taglate")
    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: _Image, io: IO) -> CompletionReport:
    """Run Taglate, taking each rotation or pop run at once."""
    machine = _Machine(code, io)
    while not machine.halted:
        if not machine.bulk():
            machine.step()
    return HALTED_REPORT


def run(code: list[str], io: IO) -> None:
    """Run Taglate, taking each rotation or pop run at once."""
    prepare_machine(code, {}).run(io)


if __name__ == "__main__":
    script_main(run, shape="strip", loader=native_text_source)
