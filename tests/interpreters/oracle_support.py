"""Observe production only; independent models supply their own expected traces."""

from collections import Counter
from dataclasses import fields, is_dataclass

import pytest

from esolangs.exceptions import ArgumentError, HaltError, InterpreterLimitError
from esolangs.runtime.io import ScriptedIO


def assert_exact(actual, expected):
    """Compare modeled records, including the exact types of nested values."""
    pending = [(actual, expected)]
    while pending:
        left, right = pending.pop()
        assert type(left) is type(right)
        if type(right) in (str, int, bool, type(None)):
            assert left == right
        elif is_dataclass(right):
            pending.extend(
                (getattr(left, field.name), getattr(right, field.name))
                for field in fields(right)
            )
        elif isinstance(right, (tuple, list)):
            assert len(left) == len(right)
            pending.extend(zip(left, right, strict=True))
        elif type(right) is frozenset:
            assert len(left) == len(right)
            remaining = list(left)
            for item in right:
                matches = [
                    i
                    for i, value in enumerate(remaining)
                    if type(value) is type(item) and value == item
                ]
                assert matches
                pending.append((remaining.pop(matches[0]), item))
        else:
            # Only enum members remain in declared completion reports.
            assert left is right


def stalled(factory):
    """Return a fault that never steps."""

    class Fault(factory):
        def step(self):
            pass

    return Fault


def overread(factory):
    """Return a fault that consumes an extra character before every step."""

    class Fault(factory):
        def step(self):
            self.io.input_char()
            super().step()

    return Fault


def _error(error):
    if isinstance(error, ArgumentError):
        return "argument"
    if isinstance(error, EOFError):
        return "input"
    if isinstance(error, InterpreterLimitError):
        return "limit"
    if isinstance(error, HaltError):
        return "halt"
    return "syntax"


def stable_halt(view):
    """Wrap a view with the machine's post-halt snapshot-stability contract."""
    snapshots = []

    def state(machine):
        if machine.halted:
            snapshots.append(machine.snapshot())
            assert snapshots[-1] == snapshots[0]
        return view(machine)

    return state


def observed(factory, code, stdin, state, *, cap=64, post_halt=3):
    """Record state, halt, output and both input counters, including failed steps."""
    io = ScriptedIO(stdin)
    errors = (ArgumentError, EOFError, HaltError, ValueError)
    try:
        machine = factory(code, io)
    except errors as error:
        return _error(error), [
            (None, False, io.getvalue(), io.position(), io.progress())
        ]

    def view():
        return (
            state(machine),
            machine.halted,
            io.getvalue(),
            io.position(),
            io.progress(),
        )

    trace, failure = [view()], None
    for _ in range(cap):
        if machine.halted:
            break
        try:
            machine.step()
        except errors as error:
            failure = _error(error)
        trace.append(view())
        if failure:
            break
    if not failure and machine.halted:
        for _ in range(post_halt):
            try:
                machine.step()
            except errors as error:
                failure = _error(error)
            trace.append(view())
            if failure:
                break
    return failure, trace


def check_terminal(factory, code, stdin, view, expected, *, cap=64):
    """Compare a bounded run's terminal state/IO, with stable post-halt steps."""
    error, trace = observed(factory, code, stdin, stable_halt(view), cap=cap)
    assert error is None
    assert trace[-1] == expected


def checker(predict, state, *, cap=64):
    """Bind a full-trace predictor and native view to a fixed observation cap."""

    def check(factory, source, stdin):
        expected = predict(source, stdin)
        assert observed(factory, source, stdin, state, cap=cap) == expected, (
            source,
            stdin,
        )
        return expected

    return check


def decorate_io(factory, method, decorate):
    """Return a fault class decorating IO before positional source/IO init."""

    class Fault(factory):
        def __init__(self, source, io):
            original = getattr(io, method)
            setattr(io, method, decorate(original))
            super().__init__(source, io)

    return Fault


def after_step(factory, change):
    """Return a fault applying change only after a successful native step."""

    class Fault(factory):
        def step(self):
            super().step()
            change(self)

    return Fault


def reject_faults(check, native, wrong, *args):
    """Reject each stalled, altered and overreading native run independently."""
    for factory in (stalled(native), wrong, overread(native)):
        with pytest.raises(AssertionError):
            check(factory, *args)


def outcome(name, source, stdin, cap):
    """Return a public run of ``name`` as a blind model reports one: kind, output.

    Kinds: ``ok`` a halt, ``cap`` the step bound or a detected cycle, ``eof``
    input ran out, ``err`` any other failure.
    """
    import esolangs

    run = esolangs.Language(name).run(
        source, stdin=stdin, limits=esolangs.ExecutionLimits(max_steps=cap)
    )
    error = run.error
    if error is None:
        kind = "cap" if run.completion.kind.value == "periodic" else "ok"
    elif isinstance(error, esolangs.ExecutionBudgetError):
        kind = "cap"
    else:
        kind = "eof" if isinstance(error, EOFError) else "err"
    return kind, run.observation.output


def match_model(name, model, corpus, cap, *, control=None, slack=10):
    """Assert ours and ``model`` agree on each (source, stdin); count the kinds.

    The two count steps differently, so a run only one side caps is rerun at
    ``slack * cap``; two capped runs agree when one output prefixes the other.
    ``kinds["caught"]`` counts the runs where ``control``, a broken copy of
    the model, differs from it.
    """
    kinds = Counter()
    for source, stdin in corpus:
        ours, theirs = outcome(name, source, stdin, cap), model(source, stdin, cap)
        if control is not None:
            kinds["caught"] += control(source, stdin, cap) != theirs
        if (ours[0] == "cap") != (theirs[0] == "cap"):
            if ours[0] == "cap":
                ours = outcome(name, source, stdin, slack * cap)
            else:
                theirs = model(source, stdin, slack * cap)
        if ours[0] == theirs[0] == "cap":
            short, long = sorted((ours[1], theirs[1]), key=len)
            assert long.startswith(short), (source, stdin, ours, theirs)
        else:
            assert ours == theirs, (source, stdin, ours, theirs)
        kinds[theirs[0]] += 1
    return kinds


def generated(name, seed, count, arities=(1, 2, 3)):
    """Yield ``count`` programs for random tables, each bound to a random row."""
    import random

    import esolangs

    rng = random.Random(seed)
    for _ in range(count):
        n = rng.choice(arities)
        table = "".join(rng.choice("01") for _ in range(1 << n))
        row = esolangs.generate(name, table).bind([rng.randint(0, 1) for _ in range(n)])
        yield row.program.source, row.stdin


def broken_copy(module, old, new):
    """Return ``run`` from a copy of the model ``module`` with ``old`` replaced once."""
    import inspect

    text = inspect.getsource(module)
    assert text.count(old) == 1, old
    space = {"__name__": module.__name__ + "_broken"}
    exec(compile(text.replace(old, new), module.__file__, "exec"), space)
    return space["run"]
