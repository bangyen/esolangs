"""Shared driving and output finalization for interpreter shells and VMs."""

from collections.abc import Callable, Hashable
from typing import Protocol, runtime_checkable

from esolangs.exceptions import ArgumentError, EsolangError, InterpreterLimitError
from esolangs.runtime._lifecycle import (
    HALTED_REPORT,
    POST_HALT_REPORT,
    BoundaryCycle,
    Completion,
    CompletionReport,
)
from esolangs.runtime._validate import check_whole


class Machine(Protocol):
    @property
    def halted(self) -> bool: ...

    def step(self) -> None: ...


class SnapshotMachine(Machine, Protocol):
    def snapshot(self) -> Hashable:
        """Return future computational state, including input progress."""


@runtime_checkable
class PeriodicMachine(SnapshotMachine, Protocol):
    """A machine whose final image follows a repeated complete pass."""

    def interrupt(self) -> None: ...


class _SnapshotUnavailableError(ArgumentError):
    """An inspection requires a snapshot the underlying VM does not provide."""

    def __init__(self, vm: object) -> None:
        super().__init__("vm must provide snapshot() to inspect internal state")
        self.vm = vm


_SNAPSHOT_HASH_ERROR = "snapshot() must return a hashable state"


def _check_snapshot_hash(
    state: Hashable,
    error_type: type[Exception],
    *,
    on_fault: Callable[[EsolangError], None] | None = None,
) -> Hashable:
    """Validate the returned state independently of the snapshot hook itself."""
    try:
        hash(state)
    except TypeError as error:
        raise error_type(_SNAPSHOT_HASH_ERROR) from error
    except EsolangError as error:
        if on_fault is not None:
            on_fault(error)
        raise
    return state


def _repeat_hook(machine: object, name: str) -> Callable[[], Hashable]:
    hook: Callable[[], Hashable] | None = getattr(machine, name, None)
    if not callable(hook):
        raise InterpreterLimitError(f"repeat execution requires a callable {name}()")
    return hook


def finalize(
    machine: Machine,
    *,
    cycle: BoundaryCycle | None = None,
    policy: Completion,
) -> None:
    """Write final output after a halt or an evidenced boundary repetition."""
    if type(policy) is not Completion:
        raise TypeError("completion must be a Completion policy")
    if policy is Completion.PERIODIC:
        if cycle is None:
            raise ValueError("periodic completion needs boundary-cycle evidence")
        state = _repeat_hook(machine, "snapshot")()
        if state is not cycle.state:
            _check_snapshot_hash(state, InterpreterLimitError)
        if state != cycle.state:
            raise ValueError("boundary-cycle evidence no longer matches the machine")
        _repeat_hook(machine, "interrupt")()
        machine.step()
    else:
        if cycle is not None:
            raise ValueError("boundary-cycle evidence requires periodic completion")
        if not _checked_halted(machine.halted):
            raise ValueError("completion requires a halted machine")
        if policy is Completion.POST_HALT:
            machine.step()


def drive(machine: Machine, *, policy: Completion) -> CompletionReport:
    """Run to halt, including a language's declared final output step."""
    if type(policy) is not Completion:
        raise TypeError("completion must be a Completion policy")
    while not machine.halted:
        machine.step()
    finalize(machine, policy=policy)
    return POST_HALT_REPORT if policy is Completion.POST_HALT else HALTED_REPORT


def _repeat_evidence(
    state: Hashable, first_pass: int, repeat_pass: int, commands_per_pass: int
) -> BoundaryCycle:
    try:
        return BoundaryCycle(state, first_pass, repeat_pass, commands_per_pass)
    except TypeError as error:
        raise InterpreterLimitError(_SNAPSHOT_HASH_ERROR) from error


def _invalid_halted() -> InterpreterLimitError:
    return InterpreterLimitError("machine halted must be a bool")


def _checked_halted(halted: object) -> bool:
    """Read a caller's halt result as an actual boolean."""
    if halted is False or halted is True:
        return halted
    raise ArgumentError("machine halted must be a bool")


def drive_until_repeat(
    machine: SnapshotMachine,
    *,
    step: Callable[[], None] | None = None,
    key: Callable[[], Hashable] | None = None,
) -> CompletionReport:
    """Run to a halt or the first exact repeat without taking a dump step."""
    take_step = machine.step if step is None else step
    first_seen: dict[Hashable, int] = {}
    snapshot: Callable[[], Hashable] | None
    while True:
        halted = machine.halted
        if halted is not False:
            if halted is True:
                return HALTED_REPORT
            raise _invalid_halted()
        try:
            snapshot = machine.snapshot if key is None else key
        except AttributeError:
            snapshot = None
        if not callable(snapshot):
            raise InterpreterLimitError(
                "repeat execution requires a callable snapshot()"
            )
        state = snapshot()
        try:
            step_number = len(first_seen)
            first = first_seen.setdefault(state, step_number)
        except TypeError:
            _check_snapshot_hash(state, InterpreterLimitError)
            raise
        if first != step_number:
            cycle = _repeat_evidence(
                state if key is None else machine.snapshot(), first, step_number, 1
            )
            return CompletionReport(Completion.PERIODIC, cycle)
        take_step()


def drive_periodic(
    machine: PeriodicMachine,
    commands_per_pass: int,
    *,
    policy: Completion,
    step: Callable[[], None] | None = None,
    check_each_snapshot: bool = True,
) -> BoundaryCycle:
    """Detect a boundary cycle with Brent's rule; the stride is one whole pass."""
    commands_per_pass = check_whole(commands_per_pass, "commands_per_pass")
    if policy is not Completion.PERIODIC:
        raise ValueError("periodic driving requires periodic completion")
    take_step = machine.step if step is None else step
    anchor = _check_snapshot_hash(
        _repeat_hook(machine, "snapshot")(), InterpreterLimitError
    )
    first_pass = 0
    repeat_pass = 0
    power = 1
    passes = 0
    while True:
        for _ in range(commands_per_pass):
            take_step()
        passes += 1
        repeat_pass += 1
        state = _repeat_hook(machine, "snapshot")()
        if state == anchor:
            break
        if check_each_snapshot or passes == power:
            _check_snapshot_hash(state, InterpreterLimitError)
        if passes == power:
            anchor = state
            first_pass = repeat_pass
            power *= 2
            passes = 0
    cycle = _repeat_evidence(state, first_pass, repeat_pass, commands_per_pass)
    finalize(machine, cycle=cycle, policy=policy)
    return cycle
