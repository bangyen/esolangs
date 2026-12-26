"""Interpreter for Fargo.

Memory is an *input number* (read once before the run) and a write-only
*output number*.  A line is a definition, a call, blank, or a ``#`` comment.
A definition's parameters are the tokens before the first already-defined
name or literal (the function's own name counts, so it can recurse); a ``:``-prefixed
token is passed raw.  No expression can build a negative bit index.

Evaluation uses an explicit frame stack: recursion is Fargo's only loop,
native recursion would hit Python's limit, and the growing stack is what
:func:`esolangs.vm.run_until_halt_or_ancestor` proves a hang on.

Syntax:
    ``<``/``>``: shift by 1.
    ``&`` ``|`` ``^``: bitwise.
    ``[] x``, ``+[] x y``, ``[?] x y``: make/concatenate/index arrays.
    ``@ x``: reads input bit ``x``.
    ``% x y``: sets output bit ``x``.
    ``$``: prints the output number.
    ``: x y``: does ``y`` iff ``x`` is nonzero.

Input/output:
    The input number is a whitespace-delimited integer token; the spec does
    not define text framing.  Empty or non-integer input is 0, so there is no
    EOF.

Errors:
    ProgramError: A definition whose code is not exactly one outer call (a
    bare literal or value argument is none), or a call left wanting arguments.
    HaltError: An undefined name, calling a non-function argument, bad array
    indexing, and any arithmetic, bit, guard or index use of an array or
    function.

Decisions:
    * ``: x y`` evaluates ``y`` only if ``x`` is nonzero, forced by the wiki
      truth machine's ``: @ 0 one`` (strict evaluation would loop on input
      0).  ``y`` is an expression: only a ``:``-marked token is raw, so
      ``one`` there is a call and ``: 1 % 0 1`` sets bit 0.
    * ``%``, ``$`` and a failed ``:`` return 0.
    * A definition's code must be exactly one outer call, though a top-level
      line may hold several (``$ $``).
    * ``% x y`` writes ``y``'s low bit ("sets the xth bit ... to y" leaves
      y=10 open; the clean-room reading writes 1 for any nonzero y).
    * A literal ends a definition's parameters, since it cannot name an
      argument.
    * ``[?] x y`` counts from 0, like ``@``'s bit index.
    * ``$`` prints bare decimal digits, so consecutive prints run together.
    * Redefinition is unreachable, since a defined first token parses as a
      call.
    * A top-level line headed by a literal (``1 0``), a ``:``-marked name
      outside a raw slot (``: 1 :f`` yields ``f``), and an undefined name in
      a definition never called are accepted; a clean-room reading refuses
      all three.
"""

from __future__ import annotations

from collections.abc import Callable, Hashable, Mapping, Sequence
from dataclasses import dataclass, fields, replace
from reprlib import recursive_repr
from types import MappingProxyType
from typing import Any

from esolangs.exceptions import HaltError
from esolangs.languages.fargo._parse import (
    _bare_name,
    _Def,
    _is_literal,
    _parse_program,
)
from esolangs.languages.fargo.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput
from esolangs.runtime.memory import format_integer, parse_integer
from esolangs.runtime.source_hints import syntax_error


class _Func:
    """A callable: a builtin or a user definition, with its arity.

    Not a ``@dataclass``: the removed mutation harness rewrote the decorator
    to ``C = dataclass(C)`` after the body, below ``_BUILTINS``' use of it.
    """

    __slots__ = ("arity", "name", "raw")

    def __init__(self, name: str, arity: int, raw: tuple[int, ...] = ()) -> None:
        self.name = name
        self.arity = arity
        #: Parameter positions taking a function unevaluated (``:``-marked).
        self.raw = raw

    def __repr__(self) -> str:
        """Identify a callable's semantics, independent of allocation."""
        return f"_Func({self.name!r}, {self.arity}, {self.raw!r})"


# Arrays nest (``+[] x y`` concatenates two of them), so the alias is
# recursive; the ``type`` statement is lazily evaluated, which is what lets
# it name itself.
type _Value = int | tuple[_Value, ...] | _Func


#: The frame stack as ``(below, top)`` pairs.  A flat tuple was copied by every
#: step: 15 us a step at two-stack height 16, 41 us at 256.
type _Frames = tuple[()] | _Running
type _Running = tuple[_Frames, _Frame]

#: What one step leaves: the frame stack, the output bits, and a number to print.
type _Outcome = tuple[_Frames, int, int | None]


# The builtins, by name.  ``$`` alone takes no arguments, which is why a
# bare ``$`` is a complete call and can sit in an argument position.
_BUILTINS: dict[str, _Func] = {
    "<": _Func("<", 1),
    ">": _Func(">", 1),
    "&": _Func("&", 2),
    "|": _Func("|", 2),
    "^": _Func("^", 2),
    "[]": _Func("[]", 1),
    "+[]": _Func("+[]", 2),
    "[?]": _Func("[?]", 2),
    "@": _Func("@", 1),
    "%": _Func("%", 2),
    "$": _Func("$", 0),
    ":": _Func(":", 2),
}


def _value_repr(value: object) -> str:
    """Keep value spelling usable for cycles and views beyond the digit cap."""
    if type(value) is int:
        try:
            return repr(value)
        except ValueError:
            return format_integer(value)
    if type(value) is tuple:
        text = ", ".join(map(_value_repr, value))
        return "(" + text + ("," if len(value) == 1 else "") + ")"
    return repr(value)


@dataclass(frozen=True, slots=True)
class _Frame:
    """One expression evaluation in progress.

    ``tokens``/``pos`` is the cursor; ``pending`` stacks partially-applied
    calls with their gathered arguments; ``binds`` maps parameters to values.
    Frozen with tuple collections, so a step returns new frames.
    """

    tokens: tuple[str, ...]
    pos: int = 0
    pending: tuple[tuple[_Func, tuple[_Value, ...]], ...] = ()
    binds: tuple[tuple[str, _Value], ...] = ()
    fn_name: str = ""
    result: _Value = 0

    @recursive_repr()
    def __repr__(self) -> str:
        """Render owned frame values without changing the host digit policy."""
        values = ", ".join(
            f"{field.name}={_value_repr(getattr(self, field.name))}"
            for field in fields(self)
            if field.repr
        )
        return f"{type(self).__qualname__}({values})"

    def bound(self, name: str) -> _Value | None:
        """Return ``name``'s bound value, or ``None`` when it is unbound."""
        for key, value in self.binds:
            if key == name:
                return value
        return None


@dataclass(frozen=True, slots=True)
class _State:
    """Every changing value in a Fargo run.

    A value, not a record: the frame stack is immutable pairs and
    :func:`_advance` returns a new state rather than editing this one.
    """

    number: int
    output: int
    ind: int
    frames: _Frames


_WORKSPACE_MODEL = WorkspaceModel(
    "fargo-v1",
    ("instruction", "input_number", "output_number", "frames", "input_cursor"),
)


def _workspace_value(value: _Value, frozen: dict[int, Hashable]) -> Hashable:
    """Freeze nested arrays and callables without repr or recursive traversal."""
    pending = [(value, False)]
    while pending:
        node, ready = pending.pop()
        if id(node) in frozen:
            continue
        if isinstance(node, int):
            frozen[id(node)] = node
        elif isinstance(node, _Func):
            frozen[id(node)] = WorkspaceVariant(
                "callable", (node.name, node.arity, node.raw)
            )
        elif ready:
            frozen[id(node)] = WorkspaceVariant(
                "array", tuple(frozen[id(v)] for v in node)
            )
        else:
            pending.append((node, True))
            pending.extend((v, False) for v in node)
    return frozen[id(value)]


type _Image = tuple[Mapping[str, _Def], tuple[tuple[str, ...], ...]]


def _prepare_source(code: str) -> _Image:
    definitions, calls = _parse_program(code, _BUILTINS)
    for definition in definitions.values():
        _check_outer_call(definition, definitions)
    return MappingProxyType(definitions), tuple(calls)


class _Machine:
    """One Fargo run: the definitions, the two numbers, and the call stack.

    The run state is an immutable :class:`_State`; :func:`_advance` is the
    semantics, and :meth:`step` is the shell that performs the effect it
    returns.
    """

    #: Whether a read past the end of the input yields a *value* here
    #: rather than raising.  A few languages do; the rest raise
    #: :class:`~esolangs.exceptions.InputExhaustedError`, which is the
    #: package norm and what :func:`esolangs.run` documents; this one does
    #: not, so an underfed program answers a different row of its table
    #: instead of refusing, and a caller has no way to tell from the output
    #: that it happened.
    #:
    #: Declared rather than changed.  The zero-beyond-input convention was
    #: audited against every wiki page and settled deliberately; rewriting it
    #: would be a decision about what these languages *mean*, not a fix.
    #: What was wrong was that nothing said so, so the promise ``run`` made
    #: was false for seven languages and a generic caller could not find
    #: out which.
    eof_is_a_value = True

    def __init__(self, code: str | _Image, io: IO) -> None:
        self.io = io
        self._writer = _BufferedOutput()
        self.defs, self.calls = _prepare_source(code) if isinstance(code, str) else code
        self.state = _State(self._read_input(), 0, 0, ())

    @property
    def number(self) -> int:
        return self.state.number

    @property
    def output(self) -> int:
        return self.state.output

    @property
    def ind(self) -> int:
        return self.state.ind

    @property
    def frames(self) -> list[_Frame]:
        return _unlinked(self.state.frames)

    def _read_input(self) -> int:
        """Read the input number, treating empty or invalid input as 0."""
        try:
            text = self.io.input_token()
        except EOFError:
            return 0
        try:
            return parse_integer(text.strip())
        except ValueError:
            return 0

    @property
    def halted(self) -> bool:
        """Whether every top-level call has run to completion."""
        return self.ind >= len(self.calls) and not self.state.frames

    # The VM's language-shaped view: Prefix-call evaluator; ip is the top-level line
    # cursor.

    @property
    def memory(self) -> list[int]:
        """The addressable cells."""
        return [self.number, self.output]

    @property
    def stack(self) -> list[object]:
        """The stack."""
        return [*self.frames]

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical values and continuations independently of cycle rendering."""
        frozen: dict[int, Hashable] = {}
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            instruction=(
                WorkspaceVariant("pending_output", (self.ind, accepted))
                if accepted
                else self.ind
            ),
            input_number=self.number,
            output_number=self.output,
            frames=tuple(
                WorkspaceVariant(
                    "frame",
                    (
                        frame.tokens,
                        frame.pos,
                        frame.fn_name,
                        _workspace_value(frame.result, frozen),
                        tuple(
                            (
                                _workspace_value(fn, frozen),
                                tuple(_workspace_value(arg, frozen) for arg in args),
                            )
                            for fn, args in frame.pending
                        ),
                        frozenset(
                            (key, _workspace_value(value, frozen))
                            for key, value in frame.binds
                        ),
                    ),
                )
                for frame in self.frames
            ),
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> Hashable:
        """Return the complete internal state, hashable for cycle detection.

        Values retain their ordinary spelling. A non-returning recursion
        grows the frame stack, so it is never mistaken for a repeat.
        """
        boundary = (
            self.ind,
            self.number,
            self.output,
            tuple(
                (
                    frame.tokens,
                    frame.pos,
                    frame.fn_name,
                    _value_repr(frame.result),
                    tuple(
                        (fn.name, tuple(_value_repr(a) for a in args))
                        for fn, args in frame.pending
                    ),
                    tuple(sorted((k, _value_repr(v)) for k, v in frame.binds)),
                )
                for frame in self.frames
            ),
            self.io.progress(),
        )
        return (*boundary, self._writer.accepted) if self._writer.accepted else boundary

    def frame_entry_key(self, frame: _Frame) -> Hashable:
        """Return what ``frame`` is about to run, for the ancestor check.

        The function and its bindings; the output number is absent because
        nothing reads it.  See :func:`esolangs.vm.run_until_halt_or_ancestor`.
        """
        return (
            frame.fn_name,
            tuple(sorted((k, _value_repr(v)) for k, v in frame.binds)),
            self.io.progress(),
        )

    def step(self) -> None:
        """Execute one command, advancing the machine.

        The shell: the input number was read once before the run, so the
        only port left is ``$``'s write, performed from the effect the pure
        transition returns.
        """
        if self.halted:
            return
        state, effect = _advance(self.state, self.defs, self.calls)
        if effect is not None:
            self._writer.write(
                self.io, format_integer(effect), first=lambda: self.io.print_num(effect)
            )
        self.state = state


def _unlinked(frames: _Frames) -> list[_Frame]:
    """Return the frames, outermost first."""
    found = []
    while frames:
        frames, top = frames
        found.append(top)
    return found[::-1]


def _retop(frames: _Running, frame: _Frame) -> _Running:
    """Return ``frames`` with its top replaced by ``frame``."""
    return (frames[0], frame)


def _lookup(name: str, frame: _Frame | None, defs: Mapping[str, _Def]) -> _Func:
    """Resolve ``name`` to a callable in ``frame``'s scope."""
    if frame is not None and (bound := frame.bound(name)) is not None:
        if isinstance(bound, _Func):
            return bound
        raise HaltError(
            f"calling non-function argument {name!r}",
            hint="pass a callable function argument before invoking it",
        )
    if name in _BUILTINS:
        return _BUILTINS[name]
    if name in defs:
        return _defined(name, defs)
    raise HaltError(
        f"calling undefined function {name!r}",
        hint="define the function before calling it; check its spelling",
    )


def _defined(name: str, defs: Mapping[str, _Def]) -> _Func:
    """Return a definition's arity and unevaluated argument positions."""
    definition = defs[name]
    raw = tuple(
        index
        for index, parameter in enumerate(definition.params)
        if _bare_name(parameter) != parameter
    )
    return _Func(name, len(definition.params), raw)


def _check_outer_call(
    definition: _Def, defs: Mapping[str, _Def], binds: dict[str, _Value] | None = None
) -> None:
    """Require one expression; bound functions supply their arity at invocation."""
    parameters = {_bare_name(parameter) for parameter in definition.params}
    raw_parameters = {
        _bare_name(parameter)
        for parameter in definition.params
        if _bare_name(parameter) != parameter
    }
    head = definition.code[0] if definition.code else ":"
    if (
        _bare_name(head) != head
        or _is_literal(head)
        or (head in parameters and head not in raw_parameters)
    ):
        # A literal, raw name or value argument is no call (``f0 101``).
        raise syntax_error(
            f"function {definition.name!r} has no outer call",
            "start the code with a function call",
        )
    # Whether each still-expected argument is passed raw (unevaluated);
    # the body must fill every slot with exactly one outer prefix call.
    expected_raw = [False]
    finished = True
    for index, token in enumerate(definition.code):
        if not expected_raw:
            raise syntax_error(
                f"function {definition.name!r} has more than one outer call",
                "nest calls as arguments of one outer prefix call",
            )
        raw = expected_raw.pop()
        bare = _bare_name(token)
        if bare != token or _is_literal(bare) or raw:
            continue
        if bare in parameters:
            if binds is None and bare not in raw_parameters:
                # Wiki: an unmarked argument is a value, so
                # ``myFn x y z otherFn x y z anotherFn x`` is malformed.
                continue
            if binds is None:
                # Each remaining token supplies at most one owed argument.
                # Extra tokens may belong to this parameter's unknown arity.
                if len(definition.code) - index < len(expected_raw) + 1:
                    finished = False
                    break
                return
            value = binds[bare]
            if not isinstance(value, _Func):
                continue
            fn = value
        elif bare in _BUILTINS:
            fn = _BUILTINS[bare]
        elif bare in defs:
            fn = _defined(bare, defs)
        else:
            continue
        expected_raw.extend(i in fn.raw for i in reversed(range(fn.arity)))
    if finished and not expected_raw:
        return
    raise syntax_error(
        f"function {definition.name!r} has no outer call",
        "supply every argument required by the outer prefix call",
    )


def _wants_raw(frame: _Frame) -> bool:
    """Whether the innermost waiting call takes its next argument raw."""
    if not frame.pending:
        return False
    fn, args = frame.pending[-1]
    return len(args) in fn.raw


# The semantics are a pure transition: :func:`_advance` maps an immutable
# ``_State`` (the two numbers, the top-level cursor, the frame stack) plus
# the parsed definitions to a new state and the number ``$`` asks to print.
# ``step`` is the shell that performs that one write.  The input number is
# read once before the run, so no read reaches the transition.
def _advance(
    state: _State, defs: Mapping[str, _Def], calls: Sequence[tuple[str, ...]]
) -> tuple[_State, int | None]:
    """Return the state after one command, and the number to print, if any.

    Pure: ``defs`` and ``calls`` are parameters, the frame stack is a value,
    and ``$``'s write leaves as the returned effect instead of reaching a
    port.
    """
    number, output, ind, frames = state.number, state.output, state.ind, state.frames
    if not frames:
        return _State(number, output, ind + 1, ((), _Frame(calls[ind]))), None
    frame = frames[-1]
    if frame.pos >= len(frame.tokens):
        left, output, effect = _finish(frames, number, output, defs)
        return _State(number, output, ind, left), effect
    token = frame.tokens[frame.pos]
    frame = replace(frame, pos=frame.pos + 1)
    left, output, effect = _consume(
        _retop(frames, frame), frame, token, number, output, defs
    )
    return _State(number, output, ind, left), effect


def _consume(
    frames: _Running,
    frame: _Frame,
    token: str,
    number: int,
    output: int,
    defs: Mapping[str, _Def],
) -> _Outcome:
    """Handle one token: a literal, a raw function, or a call."""
    if _is_literal(token):
        return _supply(frames, int(token, 2), number, output, defs)
    if token.startswith(":") and len(token) > 1:
        name = token.removeprefix(":")
        return _supply(frames, _lookup(name, frame, defs), number, output, defs)
    if _wants_raw(frame):
        # The waiting call takes this parameter unevaluated, so the
        # name is passed along as a function instead of being run.
        return _supply(frames, _lookup(token, frame, defs), number, output, defs)
    bound = frame.bound(token) if frame.binds else None
    if bound is not None and not isinstance(bound, _Func):
        return _supply(frames, bound, number, output, defs)
    fn = _lookup(token, frame, defs)
    if fn.arity == 0:
        return _invoke(frames, fn, (), number, output, defs)
    return (
        _retop(frames, replace(frame, pending=(*frame.pending, (fn, ())))),
        output,
        None,
    )


def _supply(
    frames: _Running,
    value: _Value,
    number: int,
    output: int,
    defs: Mapping[str, _Def],
) -> _Outcome:
    """Deliver ``value`` to whichever call is waiting for it.

    Replaces the top frame, so callers re-read the top afterwards.  A
    builtin that the value completes passes its result on in this loop,
    not by recursion: ``^ 1 ^ 1 ... 1`` completes a call per ``^`` at
    once, and 600 of them passed CPython's stack limit.
    """
    effect = None
    while True:
        frame = frames[-1]
        if not frame.pending:
            return _retop(frames, replace(frame, result=value)), output, effect
        fn, args = frame.pending[-1]
        if fn is _BUILTINS[":"] and not args and not _number(value):
            # A zero guard skips ``y`` unevaluated: the wiki truth machine's
            # ``: @ 0 one`` recurses through ``one`` and would never halt.
            pos = _skipped(frame, defs)
            frames = _retop(frames, replace(frame, pos=pos, pending=frame.pending[:-1]))
            value = 0
            continue
        # A raw slot takes whatever arrives unchanged.
        args = (*args, value)
        # ``==`` rather than ``>=``, and the two cannot be told apart: an
        # argument arrives one at a time and the call is popped the moment
        # it is full, so the count never passes the arity without landing
        # on it.  Instrumenting this comparison over the corpus sees 16
        # deliveries and no overshoot.
        if len(args) < fn.arity:
            frame = replace(frame, pending=(*frame.pending[:-1], (fn, args)))
            return _retop(frames, frame), output, effect
        frames = _retop(frames, replace(frame, pending=frame.pending[:-1]))
        if not _is_builtin(fn, defs):
            return _enter(frames, fn, args, defs), output, effect
        value, frames, output, made = _builtin(frames, fn, args, number, output)
        # The first ``$`` met is the one printed, as before.
        effect = made if effect is None else effect


def _skipped(frame: _Frame, defs: Mapping[str, _Def]) -> int:
    """Return the position past the one expression starting at ``frame.pos``."""
    pos, expected_raw = frame.pos, [False]
    while expected_raw:
        if pos >= len(frame.tokens):
            raise syntax_error(
                "call wants more args",
                "supply every argument required by the pending prefix call",
            )
        token = frame.tokens[pos]
        pos += 1
        raw = token.startswith(":") and len(token) > 1
        if expected_raw.pop() or raw or _is_literal(token):
            continue
        bound = frame.bound(token) if frame.binds else None
        if bound is not None and not isinstance(bound, _Func):
            continue
        fn = _lookup(token, frame, defs)
        expected_raw.extend(i in fn.raw for i in reversed(range(fn.arity)))
    return pos


def _invoke(
    frames: _Running,
    fn: _Func,
    args: list[_Value] | tuple[_Value, ...],
    number: int,
    output: int,
    defs: Mapping[str, _Def],
) -> _Outcome:
    """Apply ``fn`` to ``args``, pushing a frame for a user function."""
    if _is_builtin(fn, defs):
        result, frames, output, effect = _builtin(frames, fn, args, number, output)
        left, output, supplied = _supply(frames, result, number, output, defs)
        return left, output, effect if effect is not None else supplied
    return _enter(frames, fn, args, defs), output, None


def _is_builtin(fn: _Func, defs: Mapping[str, _Def]) -> bool:
    return fn.name in _BUILTINS and fn.name not in defs


def _enter(
    frames: _Running,
    fn: _Func,
    args: list[_Value] | tuple[_Value, ...],
    defs: Mapping[str, _Def],
) -> _Running:
    """Return ``frames`` with a frame for the user function ``fn`` on top."""
    definition = defs[fn.name]
    binds = tuple(
        zip(
            (_bare_name(parameter) for parameter in definition.params),
            args,
            strict=True,
        )
    )
    # Loading checked the body; only a function value or a ``:`` parameter can
    # change that verdict, and the check reads the whole body.
    if fn.raw or any(isinstance(value, _Func) for value in args):
        _check_outer_call(definition, defs, dict(binds))
    return (frames, _Frame(definition.code, fn_name=fn.name, binds=binds))


def _finish(
    frames: _Running, number: int, output: int, defs: Mapping[str, _Def]
) -> _Outcome:
    """Pop a finished frame, delivering its value to its caller.

    Definitions are checked again once parameter arities are bound.
    """
    frame = frames[-1]
    if frame.pending:
        raise syntax_error(
            "call wants more args",
            "supply every argument required by the pending prefix call",
        )
    below = frames[0]
    if below:
        return _supply(below, frame.result, number, output, defs)
    return below, output, None


def _number(value: _Value) -> int:
    """Coerce ``value`` to an integer, refusing an array or function."""
    if isinstance(value, int):
        return value
    raise HaltError(
        "expected a number, got an array or function",
        hint="use a numeric value in this expression",
    )


# Builtins that only map their arguments to a value; ``@``, ``%``, ``$`` and
# ``:`` also touch the input or output and stay in ``_builtin``.
_PURE: dict[str, Callable[[Sequence[_Value]], _Value]] = {
    "<": lambda a: _number(a[0]) >> 1,
    ">": lambda a: _number(a[0]) << 1,
    "&": lambda a: _number(a[0]) & _number(a[1]),
    "|": lambda a: _number(a[0]) | _number(a[1]),
    "^": lambda a: _number(a[0]) ^ _number(a[1]),
    "[]": lambda a: (a[0],),
    "+[]": lambda a: _array(a[0]) + _array(a[1]),
    "[?]": lambda a: _index(a[0], a[1]),
}


def _builtin(
    frames: _Running,
    fn: _Func,
    args: list[_Value] | tuple[_Value, ...],
    number: int,
    output: int,
) -> tuple[_Value, _Running, int, int | None]:
    """Apply one builtin to its finished arguments."""
    name = fn.name
    if name in _PURE:
        return _PURE[name](args), frames, output, None
    if name == "@":
        return _bit(number, args[0]), frames, output, None
    if name == "%":
        return 0, frames, _set_bit(output, args[0], args[1]), None
    if name == "$":
        return 0, frames, output, output
    return args[1], frames, output, None  # ``:``: _supply skipped y on a zero x


def _array(value: _Value) -> tuple[_Value, ...]:
    """Coerce ``value`` to an array, refusing anything else."""
    if isinstance(value, tuple):
        return value
    raise HaltError("expected an array", hint="pass an array value to this operation")


def _index(array: _Value, which: _Value) -> _Value:
    """Return the ``which``th element of ``array``."""
    items = _array(array)
    pos = _number(which)
    if not 0 <= pos < len(items):
        raise HaltError(
            f"array index {format_integer(pos)} out of range",
            hint="keep the index within the array bounds",
        )
    return items[pos]


def _bit(number: int, which: _Value) -> int:
    """Return the ``which``th bit of the input number (LSB = 0th).

    No negative guard: literals match ``/[0-1]+/``, ``@`` yields 0 or 1,
    and every operator preserves non-negativity.
    """
    return (number >> _number(which)) & 1


def _set_bit(output: int, which: _Value, value: _Value) -> int:
    """Return ``output`` with the ``which``th bit set (LSB = 0th)."""
    pos = _number(which)
    if _number(value) & 1:
        return output | (1 << pos)
    return output & ~(1 << pos)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain validated source and read startup input per invocation."""
    source = require_text_source(source, options, "Fargo")

    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Run a Fargo program, reading its input number before it begins."""
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a Fargo program, reading its input number before it begins."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
