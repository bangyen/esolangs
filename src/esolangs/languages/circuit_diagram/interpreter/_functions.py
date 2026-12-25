"""Atomic function evaluation and clock replay for Circuit Diagram."""

from __future__ import annotations

import re
from collections import OrderedDict
from contextvars import ContextVar
from itertools import chain
from threading import Lock
from typing import TYPE_CHECKING

from esolangs.languages.circuit_diagram.interpreter._hints import Hint
from esolangs.runtime.io import ScriptedIO

if TYPE_CHECKING:
    from esolangs.languages.circuit_diagram.interpreter import _Topology
    from esolangs.languages.circuit_diagram.interpreter._parse import _Gate


class _ClockStream:
    """Count runtime clock reads so a changing clock cannot fake a cycle."""

    def __init__(self) -> None:
        self.position = 0

    def read(self) -> int:
        from esolangs.languages.circuit_diagram.interpreter import _seconds_since_2000

        value = _seconds_since_2000()
        self.position += 1
        return value


type _WidthKey = tuple[
    tuple[tuple[str, tuple[str, ...]], ...],
    str,
    tuple[str, ...] | None,
    tuple[int, ...],
]
_FUNCTION_WIDTHS: OrderedDict[_WidthKey, int] = OrderedDict()
_FUNCTION_WIDTH_LOCK = Lock()


def _cached_width(key: _WidthKey) -> int | None:
    with _FUNCTION_WIDTH_LOCK:
        return _FUNCTION_WIDTHS.get(key)


def _remember_width(key: _WidthKey, width: int) -> None:
    with _FUNCTION_WIDTH_LOCK:
        _FUNCTION_WIDTHS[key] = width
        _FUNCTION_WIDTHS.move_to_end(key)
        if len(_FUNCTION_WIDTHS) > 256:
            _FUNCTION_WIDTHS.popitem(last=False)


def _width_key(gate: _Gate, inputs: tuple[tuple[int, ...], ...]) -> _WidthKey:
    return (
        tuple(sorted(gate.definitions.items())),
        gate.kind,
        gate.body,
        tuple(map(len, inputs)),
    )


class _TypeClock(_ClockStream):
    """Width analysis depends on arrival presence, not clock data."""

    def read(self) -> int:
        self.position += 1
        return 0


class _ClockNeededError(Exception):
    """A generation read more clock values than it was given; ask for one more."""


class _BufferedClock(_ClockStream):
    """Serve a generation's clock reads from values the shell sampled."""

    def __init__(self, values: tuple[int, ...]) -> None:
        super().__init__()
        self.values = values

    def read(self) -> int:
        if self.position >= len(self.values):
            raise _ClockNeededError
        value = self.values[self.position]
        self.position += 1
        return value


class _ReplayClock(_ClockStream):
    """Replay a suspended atomic call's reads without reading the clock twice."""

    def __init__(self, parent: _ClockStream) -> None:
        self.parent = parent
        self.values: list[int] = []
        self.cursor = 0
        self.position = parent.position

    def read(self) -> int:
        # Walk up past the clocks that have nothing recorded; every one we
        # pass must record the value we eventually serve, so a later replay
        # of an inner call sees the same prefix.
        recorders: list[_ReplayClock] = []
        node: _ClockStream = self
        while isinstance(node, _ReplayClock) and node.cursor >= len(node.values):
            recorders.append(node)
            node = node.parent
        if isinstance(node, _ReplayClock):
            value = node.values[node.cursor]
            node.cursor += 1
            node.position = node.parent.position
        else:
            value = node.read()
        for recorder in reversed(recorders):
            recorder.values.append(value)
            recorder.cursor += 1
            recorder.position = node.position
        return value

    def skip(self, count: int) -> None:
        self.cursor += count
        if self.cursor > len(self.values):  # pragma: no cover - replay invariant
            raise RuntimeError("clock replay exceeds recorded prefix")
        self.position = self.parent.position


class _NeedFunctionError(Exception):
    """Suspend a body until an atomic dependency has been evaluated."""

    def __init__(
        self,
        gate: _Gate,
        inputs: tuple[tuple[int, ...], ...],
        clock: _ClockStream | None,
        *,
        type_only: bool,
        slot: int | None = None,
        start: int = 0,
    ) -> None:
        super().__init__(gate.kind)
        self.gate = gate
        self.inputs = inputs
        self.clock = clock
        self.type_only = type_only
        self.slot = slot
        self.start = start
        self.key = _width_key(gate, inputs)


#: Nested calls evaluated on the Python stack, some ten frames each.
_DIRECT_DEPTH = 24

#: Widest inputs a nested call is remembered for, in wires: the small calls
#: repeat, and a wide one would hold its whole bundle.
_REMEMBERED_WIRES = 64


def _is_narrow(inputs: tuple[tuple[int, ...], ...]) -> bool:
    return sum(map(len, inputs)) <= _REMEMBERED_WIRES


#: One recorded nested call: its width key, the inputs it saw, the output
#: it produced, and how many clock reads the parent had served when it ran.
type _FrameResult = tuple[_WidthKey, tuple[tuple[int, ...], ...], tuple[int, ...], int]


class _FunctionFrame:
    """One suspended body and the results of its ordered nested calls."""

    def __init__(self, request: _NeedFunctionError) -> None:
        self.request = request
        parent = _TypeClock() if request.type_only else request.clock
        self.clock = _ReplayClock(parent if parent is not None else _ClockStream())
        self.results: dict[int, _FrameResult] = {}
        self.next_call = 0


class _FunctionEvaluation:
    """Evaluate nested calls directly, then on a heap past ``_DIRECT_DEPTH``.

    The heap restarts a suspended body at each new call, so a body of many
    calls costs their square there; direct calls restart nothing.
    """

    def __init__(
        self, request: _NeedFunctionError, parent: _FunctionEvaluation | None = None
    ) -> None:
        self.frames = [_FunctionFrame(request)]
        self.widths: dict[_WidthKey, int] = {} if parent is None else parent.widths
        # Results of clock-free calls.  Every body here sees one set of
        # definitions, so the name and the inputs determine the output.
        self.outputs: dict[tuple[str, tuple[tuple[int, ...], ...]], tuple[int, ...]] = (
            {} if parent is None else parent.outputs
        )
        # Compiled bodies: with one set of definitions, the name and the input
        # widths determine a body's diagram.
        self.bodies: dict[tuple[str, tuple[int, ...]], _Topology] = (
            {} if parent is None else parent.bodies
        )
        self.callers: tuple[str, ...] = (
            ()
            if parent is None
            else (*parent.callers, parent.frames[0].request.gate.kind)
        )

    def resolve(
        self,
        gate: _Gate,
        inputs: tuple[tuple[int, ...], ...],
        clock: _ClockStream | None,
        *,
        type_only: bool,
    ) -> tuple[int, ...]:
        frame = self.frames[-1]
        type_only = type_only or frame.request.type_only
        if type_only:
            key = _width_key(gate, inputs)
            width = self.widths.get(key, _cached_width(key))
            if width is not None:
                return (0,) * width
            slot = None
            start = 0
        else:
            slot = frame.next_call
            frame.next_call += 1
            if slot in frame.results:
                old_key, old_inputs, output, reads = frame.results[slot]
                if (_width_key(gate, inputs), inputs) != (
                    old_key,
                    old_inputs,
                ):  # pragma: no cover
                    raise RuntimeError("function replay changed its request")
                frame.clock.skip(reads)
                return output
            if _is_narrow(inputs):
                remembered = self.outputs.get((gate.kind, inputs))
                if remembered is not None:
                    return remembered
            clock = frame.clock
            start = frame.clock.cursor
        if gate.kind in self.callers or any(
            old.request.gate.kind == gate.kind for old in self.frames
        ):
            raise ValueError(f"function {gate.kind!r} recursively depends on itself")
        request = _NeedFunctionError(
            gate, inputs, clock, type_only=type_only, slot=slot, start=start
        )
        if len(self.callers) >= _DIRECT_DEPTH:
            raise request
        output = _evaluate_nested(_FunctionEvaluation(request, self))
        if not type_only and frame.clock.cursor == start:
            self._remember(request, output)
        return output

    def _remember(self, request: _NeedFunctionError, output: tuple[int, ...]) -> None:
        """Keep a clock-free call's output when its inputs are narrow."""
        if _is_narrow(request.inputs):
            self.outputs[request.gate.kind, request.inputs] = output

    def run(self) -> tuple[int, ...]:
        while True:
            frame = self.frames[-1]
            frame.next_call = 0
            frame.clock.cursor = 0
            inputs = frame.request.inputs
            if frame.request.type_only:
                inputs = tuple((0,) * len(value) for value in inputs)
            try:
                gate = frame.request.gate
                key = (gate.kind, tuple(map(len, inputs)))
                if key not in self.bodies:
                    self.bodies[key] = _compile_function_body(gate, inputs)
                output = _run_function_machine(
                    gate, self.bodies[key], inputs, frame.clock
                )
            except _NeedFunctionError as dependency:
                dependency.__traceback__ = None
                self.frames.append(_FunctionFrame(dependency))
                continue
            self.frames.pop()
            request = frame.request
            if request.type_only:
                width = len(output)
                self.widths[request.key] = width
                _remember_width(request.key, width)
                output = (0,) * width
            if not self.frames:
                return output
            if request.slot is not None:
                parent = self.frames[-1]
                reads = parent.clock.cursor - request.start
                if not reads:
                    self._remember(request, output)
                parent.results[request.slot] = (
                    request.key,
                    request.inputs,
                    output,
                    reads,
                )


_FUNCTION_WORK: ContextVar[_FunctionEvaluation | None] = ContextVar(
    "circuit_function_work", default=None
)


def _evaluate_function(
    gate: _Gate,
    inputs: tuple[tuple[int, ...], ...],
    clock: _ClockStream | None = None,
    *,
    type_only: bool = False,
) -> tuple[int, ...]:
    """Evaluate an atomic gate on a heap; width analysis caches only lengths."""
    active = _FUNCTION_WORK.get()
    if active is not None:
        return active.resolve(gate, inputs, clock, type_only=type_only)
    key = _width_key(gate, inputs)
    cached = _cached_width(key) if type_only else None
    if cached is not None:
        return (0,) * cached
    work = _FunctionEvaluation(
        _NeedFunctionError(gate, inputs, clock, type_only=type_only)
    )
    return _evaluate_nested(work)


def _evaluate_nested(work: _FunctionEvaluation) -> tuple[int, ...]:
    """Run ``work`` as the evaluation its bodies' calls resolve against."""
    token = _FUNCTION_WORK.set(work)
    try:
        return work.run()
    finally:
        _FUNCTION_WORK.reset(token)


def _is_wired_label(line: str, match: re.Match[str], wires: frozenset[str]) -> bool:
    """Whether ``match`` names a label flanked by wires on both sides."""
    return (
        match.start() > 0
        and line[match.start() - 1] in wires
        and match.end() < len(line)
        and line[match.end()] in wires
    )


def _wired_labels(gate: _Gate, line: str) -> list[re.Match[str]]:
    """Return ``line``'s wired label runs that are not definition names."""
    from esolangs.languages.circuit_diagram.interpreter._parse import (
        _LABEL_RUN,
        _WIRES,
    )

    return [
        match
        for match in _LABEL_RUN.finditer(line)
        if match.group() not in gate.definitions
        if _is_wired_label(line, match, _WIRES)
    ]


def _bind_function_inputs(
    gate: _Gate, body: tuple[str, ...], inputs: tuple[tuple[int, ...], ...]
) -> dict[str, int]:
    """Check input widths against the body's rows; return its name bindings."""
    from esolangs.languages.circuit_diagram.interpreter._parse import _width_integer

    bindings: dict[str, int] = {}
    input_rows = [line for line in body if line.lstrip().startswith("-")]
    if len(input_rows) != len(inputs):  # pragma: no cover - arity checked earlier
        raise Hint.FUNCTION_ARITY.error(
            f"function {gate.kind!r} input count changed while running"
        )
    for line, value in zip(input_rows, inputs, strict=True):
        labels = _wired_labels(gate, line)
        if not labels:
            if len(value) != 1:
                raise Hint.SINGLE_INPUT_WIRE.error(
                    f"function {gate.kind!r} expects a one-wire input, "
                    f"received {len(value)}"
                )
            continue
        terms = labels[0].group().split("+")
        if all(term.isdigit() for term in terms):
            expected = sum(_width_integer(term) for term in terms)
            if expected != len(value):
                raise Hint.INPUT_WIDTH.error(
                    f"function {gate.kind!r} expects {expected} input wires, "
                    f"received {len(value)}"
                )
        elif len(terms) == 1 and terms[0].isalpha():
            old = bindings.setdefault(terms[0], len(value))
            if old != len(value):
                raise Hint.BOUND_WIDTH.error(
                    f"function {gate.kind!r} binds {terms[0]!r} "
                    f"to both {old} and {len(value)}"
                )
        else:
            raise Hint.INPUT_LABEL.error(
                f"function {gate.kind!r} input label must be a number or one name"
            )
    return bindings


def _expand_function_body(
    gate: _Gate, body: tuple[str, ...], bindings: dict[str, int]
) -> list[str]:
    """Substitute bound widths into every wired label in the body."""
    expanded = []
    for line in body:
        pieces: list[str] = []
        end = 0
        for match in _wired_labels(gate, line):
            pieces.append(line[end : match.start()])
            terms = match.group().split("+")
            pieces.append("+".join(str(bindings.get(term, term)) for term in terms))
            end = match.end()
        pieces.append(line[end:])
        expanded.append("".join(pieces))
    return expanded


class _BundleIO(ScriptedIO):
    """Hand a body its input bits without spelling them as text."""

    def __init__(self, inputs: tuple[tuple[int, ...], ...]) -> None:
        super().__init__("")
        self._bits = (
            inputs[0] if len(inputs) == 1 else tuple(chain.from_iterable(inputs))
        )
        self._at = 0

    def input_bundle(self, width: int) -> tuple[int, ...]:
        """Return the next ``width`` bits, a whole input without copying it."""
        self._at += width
        return self._bits[self._at - width : self._at]


def _run_function_machine(
    gate: _Gate,
    topology: _Topology,
    inputs: tuple[tuple[int, ...], ...],
    clock: _ClockStream | None,
) -> tuple[int, ...]:
    """Run the compiled body atomically and return its emitted bits."""
    from esolangs.languages.circuit_diagram.interpreter import _Machine

    printed = [
        topology.wire_index[id(gate.inputs[0])]
        for gate in topology.gates
        if gate.kind == ":"
    ]
    machine = _Machine(topology, _BundleIO(inputs), clock=clock)
    seen: set[tuple[object, ...]] = set()
    emitted: list[tuple[int, ...]] = []
    while not machine.halted:
        # Signal presence and filled latches alone determine future firing;
        # clock data may change, but cannot make an activity cycle settle.
        snapshot = (
            tuple(value is not None for value in machine.values),
            tuple(
                tuple(slot is not None for slot in slots) for slots in machine.latches
            ),
        )
        if snapshot in seen:
            raise Hint.SETTLED_FUNCTION.error(f"function {gate.kind!r} does not settle")
        seen.add(snapshot)
        values = (machine.values[wire] for wire in printed)
        emitted.extend(value for value in values if value is not None)
        # Drive the atomic machine through the pure transition with the
        # clock the caller passed; its shell ``step`` would read wall time.
        machine._generate(machine.clock)  # noqa: SLF001 -- the function evaluation core
    if not any(emitted):
        raise Hint.RETURN_BITS.error(f"function {gate.kind!r} did not return bits")
    return emitted[0] if len(emitted) == 1 else tuple(chain.from_iterable(emitted))


def _compile_function_body(
    gate: _Gate, inputs: tuple[tuple[int, ...], ...]
) -> _Topology:
    """Return one custom gate's diagram for inputs as wide as ``inputs``."""
    from esolangs.languages.circuit_diagram.interpreter import _compile
    from esolangs.languages.circuit_diagram.interpreter._parse import _LABEL_NAME

    if gate.body is None:  # pragma: no cover - callers select custom gates
        raise Hint.FUNCTION_BODY.error(f"{gate.kind!r} has no function body")
    bindings = _bind_function_inputs(gate, gate.body, inputs)
    expanded = _expand_function_body(gate, gate.body, bindings)
    # Only what the body can reach: a table function left in would be parsed
    # again at every width, and would keep two tables from sharing a step.
    declarations: dict[str, tuple[str, ...]] = {}
    waiting = [gate.body]
    while waiting:
        for name in _LABEL_NAME.findall("\n".join(waiting.pop())):
            if name in gate.definitions and name not in declarations:
                declarations[name] = gate.definitions[name]
                waiting.append(declarations[name])
    lines = [
        line
        for name, body in declarations.items()
        for line in (f"{{{name}", *body, "}")
    ]
    return _compile(tuple(lines + expanded))
