"""Interpreter for Modulous.

Commands are written as ``[OP arg]`` tokens.  PSH pushes an integer, string,
or variable value; POP/SWP/DUP reshape the stack; PRT prints the top as an
integer or byte; INP reads a line; JMP/IF conditionally jump; RST resets the
pointer to the start of the program; and END halts.

A ``STR`` push takes its string in straight quotes or in the typographic
pair “ ”, as the wiki's own Hello World writes it.

Input/output:
    Input numbers are whitespace-delimited tokens and strings are lines; the
    spec does not define their text framing.  Exhausted input raises (the
    repo-wide convention).

Errors:
    ProgramError: Text outside any ``[command]`` or an unbalanced bracket; an
    unknown command; a missing required argument; ``PSH STR`` with no quoted
    string; an invalid ``PSH`` operand; a non-integer operand; a ``PRT``
    character out of range.
    InputExhaustedError: ``INP`` at EOF.
    HaltError: An operation on an empty stack (except a ``JMP`` condition); an
    undefined variable (any name but VAR1-VAR4); ``SWP`` with fewer than two
    values; ``RND`` with a bound below 1.

Decisions:
    * The wiki declares four variables (VAR1-VAR4), and only those exist:
      every variable op -- the ``PSH`` store, the ``PRT`` read, and the
      ``VARn+k``/``VARn-k`` arithmetic -- halts on any other name.  Otherwise
      ``[PSH VAR VAR1]`` (the keyword spelling; the syntax is ``[PSH VAR1]``)
      would store into a phantom ``VAR`` and silently leave ``VAR1`` alone.
    * A ``JMP`` condition reads an empty stack's top as 0, and a backward jump
      past the start wraps to the end; the wiki says neither.
    * Unknown commands and stray text are refused.  The wiki says only that
      "a module is a command surrounded by square brackets" and not what to do
      with anything else.  Silently ignoring them ran ``[PRTINT]`` (a
      plausible slip for ``[PRT INT]``) as nothing, and ``[PSH INT 1[END]``
      dropped the unbalanced first half and ran the second, each exiting 0
      with no output; a program that does nothing and reports success is the
      worst answer to a typo, so both raise.  ``[]``, which the empty-token
      rule skips, serves as a comment.
    * A bare ``PRT`` prints a character, as ``PRT STR``; the wiki always
      writes the mode, so generated programs do (a clean-room reading
      rejected the bare form, 2026-10-30).
"""

import re
from collections.abc import Callable, Mapping
from functools import partial
from types import MappingProxyType
from typing import Any, NamedTuple, Never, cast

from esolangs.exceptions import HaltError
from esolangs.languages.modulous.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._input_retry import RejectedInput
from esolangs.runtime._interpreter_errors import interpreter_errors
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RandomRuntimePlan, RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import (
    WorkspaceModel,
    WorkspaceSnapshot,
    pending_output_cursor,
)
from esolangs.runtime.io import IO, ScriptedIO, _BufferedOutput
from esolangs.runtime.memory import format_integer, parse_integer
from esolangs.runtime.randomness import Randomness, draw
from esolangs.runtime.source_hints import keyword_hint, syntax_error, with_hint

#: A quoted string: straight quotes, or the typographic pair the wiki's own
#: Hello World is written with (``[PSH STR “Hello, World!”]``).
_QUOTED = r'"([^"]*)"|“([^”]*)”'

#: A command is a bracketed group, which may hold one quoted string.
_TOKEN = re.compile(rf'\[([^\[\]"“]*(?:{_QUOTED})?\s*)]')


def _parse_tokens(code: str) -> tuple[str, ...]:
    """Parse bracketed commands and refuse stray text.

    ``findall`` skips whatever does not match, so an unbalanced bracket
    simply vanished: ``[PSH INT 1[END]`` lost its first half and ran
    ``END``, exiting 0 with nothing printed and nothing said.  Whitespace
    between commands is fine and everything else is a mistake -- the wiki
    describes no comment syntax, and ``[]`` is already a skipped token for
    anyone who wants one.
    """
    end = 0
    stray: list[str] = []
    tokens: list[str] = []
    for match in _TOKEN.finditer(code):
        gap = code[end : match.start()].strip()
        if gap:
            stray.append(gap)
        tokens.append(match.group(1))
        end = match.end()
    if tail := code[end:].strip():
        stray.append(tail)
    if stray:
        raise syntax_error(
            f"{stray[0]!r} is outside any [command]; Modulous reads only "
            f"bracketed commands, so this would have been dropped silently",
            (
                "enclose each command in balanced square brackets; for "
                "example [PSH INT 1]"
            ),
        )
    return tuple(tokens)


# Handlers inspect at most the top two operands. Move deeper values in blocks.
_WINDOW = 16


type _Words = tuple[str, ...]


class _Image(NamedTuple):
    tokens: tuple[str, ...]
    words: Mapping[str, _Words]


def _image(tokens: tuple[str, ...]) -> _Image:
    return _Image(
        tokens, MappingProxyType({token: tuple(token.split()) for token in set(tokens)})
    )


#: One instant of a run: ``(stk, var, ind)`` -- the data stack, the four
#: named variables, and the token cursor.
#:
#: The tokens stay out: Modulous parses its program once and never
#: rewrites it, so a handler is handed the token it is running rather than
#: carrying the list.  ``var`` is a read-only mapping: a store returns a
#: fresh proxy, so a retained state never changes under a later step.
type _Core = tuple[tuple[int, ...], Mapping[str, int], int]

#: Every value a Modulous step can change: the handler's stack, variables,
#: and cursor, plus whether ``END`` has stopped the run.  Tokens are parsed
#: once and never rewritten, while ports and randomness stay in the shell.
type _State = tuple[_Core, bool]

#: One instant as the all-outcomes search sees it.  Identical to
#: :data:`_State` except that ``var`` is the sorted tuple of its items --
#: a dict cannot be a member of the search's visited set.
type _FrozenCore = tuple[tuple[int, ...], tuple[tuple[str, int], ...], int]
type _BranchState = tuple[_FrozenCore, bool]


#: The most outcomes one ``RND`` may open in a branching search.  Its range
#: is a program operand rather than a fixed coin, so a single token can ask
#: for more states than any search wants to hold.  This is deliberately a
#: property of the transition rather than the caller's remaining budget:
#: that budget shrinks as the search proceeds, which would make the same
#: program decidable or not depending on when the token was reached.
_RND_FANOUT = 256


def _freeze(state: _State) -> _BranchState:
    """Return ``state`` with its variable map made hashable."""
    (stk, var, ind), halted = state
    return ((stk, tuple(sorted(var.items())), ind), halted)


def _thaw(state: _BranchState) -> _State:
    """Invert :func:`_freeze` so a handler sees the read-only map it expects."""
    (stk, var, ind), halted = state
    return ((stk, MappingProxyType(dict(var)), ind), halted)


def _pre_read(
    image: _Image,
    ind: int,
    stk: tuple[int, ...],
    var: Mapping[str, int],
) -> tuple[int, str, str, int | None]:
    """Resolve one token and parse what its shell pre-reads.

    Shared by execution and the all-outcomes search, which wrap a backward
    jump and split the token alike and need the same answers before their
    own effectful part (the executor prints, reads, and draws; the search
    validates, declines, and forks).

    Returns ``(ind, mod, command, datum)``: the wrapped cursor, the token,
    its keyword (``""`` for an empty token), and the parsed pre-read --
    the validated ``PRT`` value, the ``RND`` bound when it draws, or
    ``None`` for a bound below one and every other command.
    """
    if ind < 0:
        # A backwards jump past the start wraps to the end: Python's own
        # negative indexing did that for a jump of at most one program
        # length (``[JMP B 1][END]`` lands on END) and raised IndexError
        # beyond it.  The wrap is total here, so the same mistake cannot
        # leak a Python error for the sake of its size.
        ind %= len(image.tokens)
    mod = image.tokens[ind]
    arg = image.words[mod]
    if not arg:
        return (ind, mod, "", None)
    command = arg[0]
    if command == "PRT":
        n = _print_value(stk, var, arg)
        if "INT" not in mod:
            chr(n)  # Reject the same out-of-range characters the I/O shell would.
        return (ind, mod, command, n)
    if command == "RND":
        bound = parse_integer(_operand(arg, 1))
        return (ind, mod, command, bound if bound >= 1 else None)
    return (ind, mod, command, None)


_WORKSPACE_MODEL = WorkspaceModel(
    "modulous-v1",
    (
        "instruction",
        "stack",
        "variables",
        "input_cursor",
        "stopped",
        "input_reads",
        "draws",
    ),
)


class _Machine:
    """Stack, variables, and instruction pointer for a Modulous run."""

    var: Mapping[str, int]
    ind: int
    io: IO
    tokens: tuple[str, ...]
    _halted: bool
    # Overrides ``RND``'s draw, which is what makes a stepped run
    # reproducible; ``None`` draws for real.
    rng: Randomness | None

    def __init__(
        self,
        code: str | tuple[str, ...] | _Image,
        io: IO,
        rng: Randomness | None = None,
    ) -> None:
        """Build a state for ``code`` with its variables and parsed tokens."""
        self._prefix: list[int] = []
        self._top: tuple[int, ...] = ()
        self.var: Mapping[str, int] = MappingProxyType(
            {f"VAR{k}": 0 for k in range(1, 5)}
        )
        self.ind = 0
        self.io = io
        self._rejected = RejectedInput()
        self._writer = _BufferedOutput()
        self._image = (
            code
            if isinstance(code, _Image)
            else _image(_parse_tokens(code) if isinstance(code, str) else code)
        )
        self.tokens = self._image.tokens
        self._halted = False
        self.rng = rng
        self._input_reads = 0
        self._draws = 0

    @property
    def halted(self) -> bool:
        """Whether the instruction pointer has run off the program."""
        return self._halted or self.ind >= len(self.tokens)

    # The VM's language-shaped view: the store is the stack, and the named
    # variables are not addressable cells, so ``memory`` stays empty.

    @property
    def stk(self) -> tuple[int, ...]:
        return (*self._prefix, *self._top) if self._prefix else self._top

    @stk.setter
    def stk(self, stack: tuple[int, ...]) -> None:
        self._prefix = list(stack[:-_WINDOW])
        self._top = stack[-_WINDOW:]

    @property
    def stack(self) -> list[object]:
        """The data stack, bottom first."""
        return list(self.stk)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        cursor = self._rejected.cursor(self.io.progress())
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            instruction=self.ind,
            stack=self.stk,
            variables=frozenset(self.var.items()),
            input_cursor=pending_output_cursor(cursor, accepted),
            stopped=self._halted,
            input_reads=self._input_reads,
            draws=self._draws,
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        boundary = self._rejected.snapshot(
            (
                self.ind,
                self.stk,
                tuple(sorted(self.var.items())),
                self.io.progress(),
                self._halted,
                self.tokens,
                self._input_reads,
                self._draws,
            )
        )
        return self._writer.snapshot(boundary)

    # The all-random-outcomes search.  ``_Core`` holds ``var`` as a dict,
    # which a search cannot key on, so the branching state carries it as
    # the sorted tuple ``snapshot`` already uses and rebuilds the dict on
    # the way back in.  The input cursor is left out: ``INP`` declines
    # rather than forking, and output cannot affect a later token.

    def branching_snapshot(self) -> _BranchState:
        """Acquire a branch root or replay an already rejected read."""
        if self._rejected.details is not None:
            with interpreter_errors(
                "the Modulous interpreter recursed deeper than CPython's stack "
                "limit allows on this program",
                language="modulous",
            ):
                self._rejected.raise_if_rejected()
        return _freeze(self._state)

    def branching_halted(self, state: object) -> bool:
        """Report whether ``state`` has ended or run off the program.

        Unlike a machine-shaped halt this reads the value alone: ``END``
        sets the flag inside the state, and running off the token list is a
        property of the cursor, so both live in the tuple.
        """
        (_stk, _var, ind), halted = cast(_BranchState, state)
        return halted or ind >= len(self.tokens)

    def branching_successors(
        self, state: object, limit: int
    ) -> tuple[_BranchState, ...] | None:
        """Return the state for every value ``RND`` could draw.

        Uses the same :func:`_advance` transition as :meth:`step`, so a
        successor cannot dispatch on the un-advanced core and re-run the
        same token forever.

        ``RND n`` takes its range from the program text, so one token can ask
        for arbitrarily many outcomes; a bound above ``_RND_FANOUT`` raises
        ``TimeoutError`` rather than being materialized. The caller's
        ``limit`` also bounds outcomes. ``n < 1`` draws nothing and is left to
        the single deterministic call, as in the step.
        """
        if limit < 1:
            return None
        core, halted = _thaw(cast(_BranchState, state))
        stk, var, ind = core
        ind, mod, command, datum = _pre_read(self._image, ind, stk, var)

        if command == "INP":
            return None

        values: tuple[str | int | None, ...] = (None,)
        if command == "RND" and datum is not None:
            if datum > _RND_FANOUT:
                raise with_hint(
                    TimeoutError(
                        f"undecided: one 'RND {format_integer(datum)}' exceeds "
                        f"the {_RND_FANOUT}-outcome "
                        "cap on a single transition"
                    ),
                    (
                        f"reduce RND to at most {_RND_FANOUT}; limit "
                        "does not raise this transition cap"
                    ),
                )
            if datum > limit:
                return None
            values = tuple(range(datum))

        return tuple(
            _freeze(
                _advance(((stk, var, ind), halted), mod, value, self._image.words[mod])
            )
            for value in values
        )

    @property
    def _state(self) -> _State:
        """The complete changing state, with the handler core inside it."""
        return ((self.stk, self.var, self.ind), self._halted)

    def step(self) -> None:
        """Execute one ``[OP arg]`` token, advancing the pointer.

        The shell answers the three effectful commands -- ``PRT`` prints the
        value the handler then consumes, ``INP`` takes a line, and ``RND``
        draws -- then applies the pure :func:`_advance` transition.
        """
        if self.halted:
            return
        stk = self._top
        if len(stk) < 2 and self._prefix:
            stk = (*self._prefix[-_WINDOW:], *stk)
            del self._prefix[-_WINDOW:]
            self._top = stk
        var, ind = self.var, self.ind
        ind, mod, command, datum = _pre_read(self._image, ind, stk, var)

        value: str | int | None = None
        if command == "PRT":
            # The pre-read validates every PRT value, so the datum is set.
            self._print(mod, cast(int, datum))
        elif command == "INP":
            if "INT" in mod:
                value = self._rejected.read(self.io, self._read_integer)
            else:
                value = self.io.input_str()
                self._input_reads += 1
        elif command == "RND" and datum is not None:
            value = draw(self.rng, datum)
            self._draws += 1
        (stk, self.var, self.ind), self._halted = _advance(
            ((stk, var, ind), False), mod, value, self._image.words[mod]
        )
        if len(stk) > 2 * _WINDOW:
            self._prefix.extend(stk[:-_WINDOW])
            stk = stk[-_WINDOW:]
        self._top = stk

    def _read_integer(self) -> int:
        token = self.io.input_token()
        self._input_reads += 1
        try:
            return parse_integer(token)
        except ValueError as error:
            self._rejected.remember(error)
            raise

    def _print(self, mod: str, n: int) -> None:
        """Write a ``PRT`` value the pre-read validated."""
        io = self.io
        if "INT" in mod:
            if isinstance(io, ScriptedIO):
                self._writer.write(io, format_integer(n), first=lambda: io.print_num(n))
            else:
                io.print_num(n)
        else:
            char = chr(n)
            if isinstance(io, ScriptedIO):
                self._writer.write(io, char, first=lambda: io.print_char(char))
            else:
                io.print_char(char)


type _Handler = Callable[[_Core, str, _Words, str | int | None], _Core]


def _handler(mod: str, arg: _Words) -> _Handler:
    """Resolve execution and branching commands by the same rules."""
    if (handler := _DISPATCH.get(arg[0])) is not None:
        return handler
    if "+" in mod or "-" in mod:
        return _var_arith
    # Not a command and not variable arithmetic.  This used to
    # ``return``, so ``[PRTINT]`` -- a plausible slip for ``[PRT
    # INT]`` -- ran as nothing at all: the program exited 0 having
    # printed nothing, which is the worst answer to a typo.
    return _reject_unknown(mod, arg[0])


def _reject_unknown(mod: str, command: str) -> Never:
    """Reject a token neither dispatch nor variable arithmetic understands."""
    raise syntax_error(
        f"[{mod}] is not a Modulous command: {command!r} is not one of "
        f"{', '.join(sorted(_DISPATCH))}, and a bare VARn+k or VARn-k "
        "is the only other thing a command can be",
        "use a listed command keyword, with spaces before its operands",
    )


def _advance(
    state: _State,
    mod: str,
    value: str | int | None = None,
    arg: _Words | None = None,
) -> _State:
    """Return the state after running token ``mod`` with its cursor advanced.

    Pure: ``value`` is what the shell read (``INP``) or drew (``RND``); the
    handler receives the already-advanced core, so a jump lands relative to
    the token after the jump.  ``END`` sets the halt flag, and an empty
    token only advances.
    """
    (stk, var, ind), halted = state
    if arg is None:
        arg = tuple(mod.split())
    advanced: _Core = (stk, var, ind + 1)
    if not arg:
        return (advanced, halted)
    core = _handler(mod, arg)(advanced, mod, arg, value)
    return (core, halted or arg[0] == "END")


def _print_value(stk: tuple[int, ...], var: Mapping[str, int], arg: _Words) -> int:
    """Return the value a PRT command prints."""
    if len(arg) > 1 and arg[1].startswith("VAR"):
        return _named(var, _operand(arg, 1))
    return _top(stk)


def _top(stk: tuple[int, ...]) -> int:
    """Return the top of the stack, halting on an empty stack."""
    if not stk:
        raise HaltError(
            "the stack is empty, so there is no top value to read",
            hint="push a value before reading or removing the stack top",
        )
    return stk[-1]


def _operand(arg: _Words, n: int) -> str:
    """Return the ``n``-th token of a command, rejecting a missing operand."""
    if n >= len(arg):
        raise syntax_error(
            f"missing operand in {' '.join(arg)}",
            (
                "supply the required operand; for example [PSH INT 1], [ADD "
                "1] or [JMP F 1]"
            ),
        )
    return arg[n]


def _named(var: Mapping[str, int], name: str) -> int:
    """Return the value of ``name``, halting when it is not a variable."""
    if name not in var:
        known = ", ".join(sorted(var)) or "none are defined yet"
        raise HaltError(
            f"{name} is not a defined variable ({known})",
            hint=keyword_hint(
                name, var, "define the variable before reading it; check its spelling"
            ),
        )
    return var[name]


def _jmp(core: _Core, mod: str, arg: _Words, _value: str | int | None) -> _Core:
    """Jump relative, optionally only when the top matches an operand."""
    stk, var, ind = core
    cond = True
    val = _top(stk) if stk else 0

    if "NIF" in mod:
        cond = val != parse_integer(_operand(arg, -1))
    elif "IF" in mod:
        cond = val == parse_integer(_operand(arg, -1))

    if cond:
        if _operand(arg, 1) == "F":
            ind += parse_integer(_operand(arg, 2)) - 1
        else:
            ind -= parse_integer(_operand(arg, 2)) + 1
    return (stk, var, ind)


def _add(core: _Core, _mod: str, arg: _Words, _value: str | int | None) -> _Core:
    """Add an operand to the top of the stack."""
    stk, var, ind = core
    n = parse_integer(_operand(arg, 1))
    return ((*stk[:-1], _top(stk) + n), var, ind)


def _sub(core: _Core, _mod: str, arg: _Words, _value: str | int | None) -> _Core:
    """Subtract an operand from the top of the stack."""
    stk, var, ind = core
    n = parse_integer(_operand(arg, 1))
    return ((*stk[:-1], _top(stk) - n), var, ind)


def _rst(core: _Core, _mod: str, _arg: _Words, _value: str | int | None) -> _Core:
    """Send the cursor back to the first token."""
    stk, var, _ind = core
    return (stk, var, 0)


def _psh(core: _Core, mod: str, arg: _Words, _value: str | int | None) -> _Core:
    """Push a literal, the characters of a string, or store into a variable."""
    stk, var, ind = core
    kind = _operand(arg, 1)
    if kind == "INT":
        return ((*stk, parse_integer(_operand(arg, 2))), var, ind)
    if kind == "STR":
        quoted = re.search(_QUOTED, mod)
        if quoted is None:
            # ``[PSH STR hello]`` has no quoted section; this used to escape
            # ``run`` as a raw IndexError.
            raise syntax_error(
                f'missing quoted string in {" ".join(arg)}; expected [PSH STR "text"]',
                ('enclose the string in double quotes, for example [PSH STR "text"]'),
            )
        m = quoted.group(1) if quoted.group(1) is not None else quoted.group(2)
        return ((*stk, *map(ord, reversed(m))), var, ind)
    if kind.startswith("VAR"):
        # The store names its target the same way every other variable op
        # does, so it rejects an unknown name the same way too: ``PRT`` and
        # the ``VARn+k`` arithmetic both halt on one, and letting the store
        # through created the variable instead.  That made ``[PSH VAR VAR1]``
        # -- the keyword spelling, which the syntax is ``[PSH VAR1]`` -- store
        # into a phantom ``VAR`` and silently do nothing to ``VAR1``.
        _named(var, kind)
        return (stk, MappingProxyType({**var, kind: _top(stk)}), ind)
    raise ValueError(f"invalid PSH operand {kind!r}")


def _pop(core: _Core, _mod: str, _arg: _Words, _value: str | int | None) -> _Core:
    """Discard the top of the stack."""
    stk, var, ind = core
    _top(stk)
    return (stk[:-1], var, ind)


def _swp(core: _Core, _mod: str, _arg: _Words, _value: str | int | None) -> _Core:
    """Move the second value to the top."""
    stk, var, ind = core
    if len(stk) < 2:
        were = "is 1" if len(stk) == 1 else f"are {len(stk)}"
        raise HaltError(
            f"SWP needs two values on the stack and there {were}",
            hint="push two values before SWP",
        )
    return ((*stk[:-2], stk[-1], stk[-2]), var, ind)


def _prt(core: _Core, mod: str, arg: _Words, _value: str | int | None) -> _Core:
    """Consume what the shell printed: a popped top, or nothing for a variable."""
    stk, var, ind = core
    if "VAR" in mod:
        _named(var, _operand(arg, 1))
        return core
    _top(stk)
    return (stk[:-1], var, ind)


def _inp(core: _Core, mod: str, _arg: _Words, value: str | int | None) -> _Core:
    """Push what the shell read.

    ``INT`` pushes the line as one number and the bare form pushes its
    characters, rightmost on top -- so what arrives is a sequence either
    way; numeric EOF is raised before this transition.
    """
    stk, var, ind = core
    if "INT" in mod:
        return ((*stk, cast(int, value)), var, ind)
    text = cast(str, value)
    return ((*stk, *map(ord, reversed(text))), var, ind)


def _end(core: _Core, _mod: str, _arg: _Words, _value: str | int | None) -> _Core:
    """Halt: ``_advance`` raises the halt flag; the core is unchanged."""
    return core


def _dup(core: _Core, _mod: str, _arg: _Words, _value: str | int | None) -> _Core:
    """Push a copy of the top."""
    stk, var, ind = core
    return ((*stk, _top(stk)), var, ind)


def _rnd(core: _Core, _mod: str, arg: _Words, value: str | int | None) -> _Core:
    """Push the draw the shell made, rejecting a bound below one."""
    stk, var, ind = core
    n = parse_integer(_operand(arg, 1))
    if n < 1:
        raise HaltError(
            f"RND needs an upper bound of at least 1, got {format_integer(n)}",
            hint="give RND an upper bound of at least 1",
        )
    return ((*stk, int(value) if value is not None else 0), var, ind)


def _var_arith(core: _Core, mod: str, _arg: _Words, _value: str | int | None) -> _Core:
    """Add to or subtract from a named variable, in place in the token."""
    stk, var, ind = core
    # The caller only routes a token here when it holds a ``+`` or a ``-``,
    # so the one that is not a ``+`` is a ``-``.
    plus = "+" in mod and ("-" not in mod or mod.index("+") < mod.index("-"))
    lhs, rhs = mod.split("+" if plus else "-", 1)
    delta = parse_integer(rhs) if plus else -parse_integer(rhs)
    return (stk, MappingProxyType({**var, lhs: _named(var, lhs) + delta}), ind)


_DISPATCH: dict[str, _Handler] = {
    "JMP": _jmp,
    "ADD": _add,
    "SUB": _sub,
    "RST": _rst,
    "PSH": _psh,
    "POP": _pop,
    "SWP": _swp,
    "PRT": _prt,
    "INP": _inp,
    "END": _end,
    "DUP": _dup,
    "RND": _rnd,
}


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse source once and build fresh state for each run."""
    if not isinstance(source, str):
        raise TypeError("modulous machines require text source")
    if options.keys() - {"rng"}:
        raise TypeError("modulous machines accept only the rng runtime option")
    image = _image(_parse_tokens(source))
    return RandomRuntimePlan.driven(
        partial(_Machine, image), policy=CAPABILITIES.completion
    ).bind(options.get("rng"))


def _execute(
    code: str | tuple[str, ...], io: IO, rng: Randomness | None = None
) -> CompletionReport:
    """Run a Modulous program, drawing ``RND`` from ``rng``.

    ``rng`` is the source ``RND`` draws from; ``None`` draws for real,
    which is the spec's behaviour and what a plain run gets.  The machine
    has always taken one -- it is how the VM makes a stepped run
    reproducible -- but ``run`` did not forward it, so a caller holding
    only ``run`` could not pin the draw without patching ``secrets``
    globally.  This is the signature the other random-drawing runs take.
    """
    return drive(_Machine(code, io, rng), policy=CAPABILITIES.completion)


def run(code: str, io: IO, rng: Randomness | None = None) -> None:
    """Run a Modulous program, drawing ``RND`` from ``rng``.

    ``rng`` is the source ``RND`` draws from; ``None`` draws for real,
    which is the spec's behaviour and what a plain run gets.  The machine
    has always taken one -- it is how the VM makes a stepped run
    reproducible -- but ``run`` did not forward it, so a caller holding
    only ``run`` could not pin the draw without patching ``secrets``
    globally.  This is the signature the other random-drawing runs take.
    """
    _execute(code, io, rng)


if __name__ == "__main__":
    script_main(run)
