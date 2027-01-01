"""Runtime-invariant sweep across every registered interpreter.

Checks ``PreparedProgram`` reuse determinism, ``ExecutionLimits(max_steps=5)``
and ``max_output=1`` enforcement, and ``vm.ip`` conformance to ``vm.ip_shape``
over ``SAMPLES`` and a slice of ``tracediff.corpus``.
"""

from __future__ import annotations

import pytest

import esolangs
from esolangs.registry import LANGUAGES
from esolangs.vm import make_vm
from tests.support.reference import REFERENCE
from tests.support.samples import SAMPLES
from tests.tooling.script_support import REPO_ROOT, load

tracediff = load(REPO_ROOT / "scripts" / "tracediff.py")


def _obs_key(result: object) -> tuple[object, ...]:
    error = getattr(result, "error", None)
    return (
        getattr(result, "status", None),
        getattr(result, "observation", None),
        type(error).__name__ if error is not None else None,
        str(error) if error is not None else None,
    )


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_ip_shape(shape: str, ip: object) -> None:
    if ip is None:
        assert shape in ("offset", "opaque"), f"{shape} vm.ip is None"
        return
    if shape == "grid":
        assert isinstance(ip, tuple), f"grid vm.ip={ip!r}"
        assert len(ip) >= 2, f"grid vm.ip={ip!r}"
        assert all(_is_int(c) for c in ip), f"grid vm.ip={ip!r}"
    elif shape == "line":
        ok_int = _is_int(ip) and int(ip) >= 0  # type: ignore[arg-type]
        ok_tup = (
            isinstance(ip, tuple)
            and len(ip) >= 1
            and all(_is_int(c) and int(c) >= 0 for c in ip)
        )
        assert ok_int or ok_tup, f"line vm.ip={ip!r}"
    elif shape == "offset":
        assert _is_int(ip), f"offset vm.ip={ip!r}"
        assert int(ip) >= 0, f"offset vm.ip={ip!r}"  # type: ignore[arg-type]


def _check_language_invariants(name: str, *, limit: int = 20) -> None:
    seed = {"seed": 0} if LANGUAGES[name].runtime.random else {}
    # The suite sample must load; the trace corpus holds programs that do not.
    programs = [SAMPLES[name], *tracediff.corpus(name)[:limit]]
    for index, (prog, stdin) in enumerate(programs):
        try:
            prep = esolangs.prepare(name, prog)
        except esolangs.EsolangError:
            if not index:
                raise
            continue
        r1 = prep.run(
            stdin=stdin, limits=esolangs.ExecutionLimits(max_steps=200), **seed
        )
        r2 = prep.run(
            stdin=stdin, limits=esolangs.ExecutionLimits(max_steps=200), **seed
        )
        assert _obs_key(r1) == _obs_key(r2), f"{name}: PreparedProgram reuse differed"

        r5 = prep.run(stdin=stdin, limits=esolangs.ExecutionLimits(max_steps=5), **seed)
        steps = r5.observation.steps
        assert steps is None or steps <= 5, f"{name}: max_steps=5 ran {steps}"

        try:
            vm = make_vm(name, prog, stdin=stdin, **seed)  # type: ignore[arg-type]
        except esolangs.EsolangError:
            if not index:
                raise
            continue
        shape = vm.ip_shape
        for _ in range(50):
            if vm.halted:
                break
            _check_ip_shape(shape, vm.ip)
            try:
                vm.step()
            except esolangs.EsolangError:
                break


#: Every seventh language per push; the weekly sweeps take the rest.
_SAMPLED = sorted(LANGUAGES)[::7]
_UNSAMPLED = sorted(set(LANGUAGES) - set(_SAMPLED))


@pytest.mark.medium
@pytest.mark.parametrize("name", _SAMPLED)
def test_runtime_invariants(name: str) -> None:
    _check_language_invariants(name)


@pytest.mark.weekly
@pytest.mark.cost_evidence(
    "the [::7] sample left six in seven languages unchecked (0f3387f54); "
    "45 s for the rest"
)
@pytest.mark.parametrize("name", _UNSAMPLED)
def test_every_unsampled_language_keeps_the_runtime_invariants(name: str) -> None:
    _check_language_invariants(name)


@pytest.mark.medium
@pytest.mark.parametrize("name", _SAMPLED)
def test_max_output_bound(name: str) -> None:
    _check_max_output(name)


@pytest.mark.weekly
@pytest.mark.cost_evidence(
    "the [::7] sample left six in seven languages unchecked (0f3387f54); "
    "18 s for the rest"
)
@pytest.mark.parametrize("name", _UNSAMPLED)
def test_every_unsampled_language_keeps_the_output_bound(name: str) -> None:
    _check_max_output(name)


def _check_max_output(name: str) -> None:
    prog, stdin = SAMPLES[name]
    seed = {"seed": 0} if LANGUAGES[name].runtime.random else {}
    result = esolangs.run(
        name,
        prog,
        stdin=stdin,
        limits=esolangs.ExecutionLimits(max_steps=200, max_output=1),
        **seed,
    )
    assert len(result.observation.output) <= 1, (
        f"{name}: max_output=1 emitted {result.observation.output!r}"
    )


def test_runtime_invariant_controls(monkeypatch) -> None:
    """Faulted PreparedProgram reuse, max_steps, and ip_shape are caught."""
    with pytest.raises(AssertionError, match=r"offset vm\.ip"):
        _check_ip_shape("offset", "bad")

    calls = 0
    orig_prepare = esolangs.prepare

    class DriftedPrep:
        def __init__(self, inner: esolangs.PreparedProgram) -> None:
            self._inner = inner

        def run(self, *args: object, **kwargs: object) -> object:
            nonlocal calls
            calls += 1
            res = self._inner.run(*args, **kwargs)  # type: ignore[arg-type]
            if calls == 2:
                return type(res)(
                    status=res.status,
                    observation=type(res.observation)(
                        output=res.observation.output + "!",
                        input_position=res.observation.input_position,
                        input_reads=res.observation.input_reads,
                        input_past_end=res.observation.input_past_end,
                        completion=res.observation.completion,
                        steps=res.observation.steps,
                    ),
                    error=res.error,
                )
            return res

    def drifted_prepare(lang: str, source: object) -> object:
        return DriftedPrep(orig_prepare(lang, source))  # type: ignore[arg-type]

    with monkeypatch.context() as patch:
        patch.setattr(esolangs, "prepare", drifted_prepare)
        with pytest.raises(AssertionError, match="PreparedProgram reuse differed"):
            _check_language_invariants(REFERENCE, limit=0)
