"""Diff an interpreter's step-by-step behaviour against another revision.

The refactor check AGENTS.md asks for: run the old and new declared factories side
by side and compare, at every step, each public property, the snapshot and
the output, and on an error its type, message, notes and the state left
behind.  The corpus is the suite sample, wiki examples, every table through
n=3 on every input row (and wrapped at width 8 below n=3), and seeded random
programs.  Machines that draw get the same seeded source in both copies.
``--mutant`` is the positive control: a deliberately broken copy
that must differ somewhere, or the corpus never reached the change.
Baselines and mutants must expose the declared preparation hook.
``--speed`` also times both over the longest-running programs: a teaching
rewrite once cost Deadfish a third of its step rate, unmeasured.

Exits 1 on any difference, on a mutant that went unseen, or with ``--speed``
on a new copy more than 10% slower (CONTRIBUTING.md's bar).
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import importlib.util
import itertools
import json
import math
import os
import random
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import tomllib
from collections.abc import Mapping
from contextlib import suppress
from pathlib import Path
from types import ModuleType
from typing import Any, cast

ROOT = Path(__file__).resolve().parent.parent
# tests/ holds the suite samples; run as a script, only scripts/ is on the path.
sys.path.insert(0, str(ROOT))

import esolangs  # noqa: E402
from esolangs.exceptions import GeneratorCapError  # noqa: E402
from esolangs.registry import INTERPRETERS, LANGUAGES, resolve  # noqa: E402
from esolangs.registry._certification import load as load_certification  # noqa: E402
from esolangs.runtime._definition import RuntimeSpec  # noqa: E402
from esolangs.runtime._lifecycle import Completion  # noqa: E402
from esolangs.runtime._machine import MachinePreparation  # noqa: E402
from esolangs.runtime._program import RunnerProgram  # noqa: E402
from esolangs.runtime.io import ScriptedIO  # noqa: E402
from esolangs.runtime.randomness import Seeded  # noqa: E402

# Imported by name so mypy, which checks scripts/ but not tests/, stops here.
SAMPLES = importlib.import_module("tests.support.samples").SAMPLES

#: Steps traced per random program; past it the trace ends ``capped``.
LIMIT = 400
#: Steps a fixed program (sample, example, generated row) may run: it is traced
#: to its halt, and only one still running here is capped at ``LIMIT``.  At 400
#: every LaserFuck corpus program was cut off (n <= 3 halts by 3,150 steps).
CEILING = 100_000
RANDOM_PROGRAMS = 3000
#: The slowdown a refactor may cost before ``--speed`` fails it.
SLOWDOWN = 0.10
_ADDRESS = re.compile(r"<[\w.]+\.(\w+) object at 0x[0-9a-f]+>| at 0x[0-9a-f]+")

#: ``(source or runnable artifact, stdin)``; native fixtures stay raw.
type Program = tuple[Any, str]
type Event = tuple[object, ...]


def _preparation(module: ModuleType, runtime: RuntimeSpec) -> MachinePreparation:
    """Require the declared hook, including in old revisions and mutants."""
    prepare = getattr(module, runtime.machine_preparation, None)
    if not callable(prepare):
        raise TypeError(
            f"{getattr(module, '__name__', 'module')} needs declared preparation "
            f"{runtime.machine_preparation}; "
            "choose a revision or mutant with the declared factory"
        )
    return cast(MachinePreparation, prepare)


def _machine(
    module: ModuleType, source: object, io: ScriptedIO, *, runtime: RuntimeSpec
) -> Any:
    """Bind declared source/options and construct with a fresh seeded random source."""
    prepare = _preparation(module, runtime)
    options: dict[str, object] = {}
    if isinstance(source, esolangs.ProgramArtifact):
        if source.scale is not None:
            options["scale"] = source.scale
        source = source.source
    if runtime.split and isinstance(source, str):
        source = source.splitlines()
    if runtime.random:
        options["rng"] = Seeded(0)
    return prepare(cast(RunnerProgram, source), options)(io)


def _load(path: Path, name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    # Dataclasses look their module up while it is still executing.
    sys.modules[name] = module
    # Same-size edits within one timestamp tick can reuse stale .pyc mutations.
    exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
    return module


def _error(error: BaseException) -> Event:
    return (type(error).__name__, str(error), tuple(getattr(error, "__notes__", ())))


def _views(machine: object, ignored: frozenset[str]) -> Event:
    names = sorted(
        name
        for name in dir(type(machine))
        if isinstance(getattr(type(machine), name), property)
        and not name.startswith("_")
        and name not in ignored
    )
    if "state" in getattr(machine, "__dict__", {}) and "state" not in ignored:
        names = sorted({*names, "state"})
    seen: list[tuple[str, object]] = []
    for name in names:
        try:
            value = getattr(machine, name)
        except Exception as error:
            seen.append((name, _error(error)))
            continue
        if isinstance(value, list):
            # A grown store makes repr dominate the run; a hash compares in C.
            value = (len(value), hash(tuple(map(_repr, value))))
        seen.append((name, _repr(value)))
    return tuple(seen)


def _repr(value: object) -> str:
    """``repr`` without memory addresses or module paths, which differ by copy."""
    return _ADDRESS.sub(lambda m: f"<{m[1]} object>" if m[1] else "", repr(value))


_SLOTS: dict[type, tuple[str, ...]] = {}
_NAN_TAG = "tracediff.nan"


def _slots(cls: type) -> tuple[str, ...]:
    """Every ``__slots__`` name along ``cls``'s MRO."""
    if cls not in _SLOTS:
        _SLOTS[cls] = tuple(
            name for base in cls.__mro__ for name in getattr(base, "__slots__", ())
        )
    return _SLOTS[cls]


def _plain(value: object, memo: dict[int, object]) -> object:
    """``value`` as builtins: an instance becomes its class name and fields.

    A default ``repr`` names the module copy and hides the fields, so two
    copies' equal continuations differed and unequal ones would not.  ``memo``
    maps ``id`` to result: Unlambda's terms and continuations are shared from
    step to step, and without it the walk ran its tracediff 6x slower.
    """
    if isinstance(value, float) and math.isnan(value):
        return (_NAN_TAG, struct.pack("!d", value))
    if value is None or isinstance(value, int | float | str | bytes):
        return value
    key = id(value)
    if key in memo:
        return memo[key]
    result: object
    if isinstance(value, tuple | list):
        result = tuple(_plain(item, memo) for item in value)
    elif isinstance(value, Mapping):
        # A persistent Mapping's internal links may depend on read order;
        # compare it by content.
        result = tuple(sorted((_repr(k), _plain(v, memo)) for k, v in value.items()))
    elif isinstance(value, set | frozenset):
        result = tuple(sorted(map(_repr, value)))
    else:
        fields = {
            name: getattr(value, name)
            for name in _slots(type(value))
            if hasattr(value, name)
        }
        fields.update(getattr(value, "__dict__", {}))
        result = (
            (
                type(value).__name__,
                tuple((k, _plain(v, memo)) for k, v in sorted(fields.items())),
            )
            if fields
            else _repr(value)
        )
    memo[key] = result
    return result


def trace(
    module: ModuleType,
    program: Program,
    ignored: frozenset[str],
    *,
    runtime: RuntimeSpec,
    limit: int | None = LIMIT,
) -> list[Event]:
    """Return one event per step: views, snapshot and output so far.

    ``limit`` caps the steps traced; ``None`` traces to the halt, found by an
    untraced run of at most ``CEILING`` steps.  A trace the cap ends closes
    with a ``("capped", limit)`` event, so truncation is never silent.
    Completion comes from the runtime declaration, never a machine-class flag.
    The runtime declares source splitting, random draws and the preparation hook:
    a string passed to a split grid built one column and every program failed alike.
    """
    policy = runtime.capabilities.completion
    if not isinstance(policy, Completion):
        raise TypeError("policy must be a Completion policy")
    _preparation(module, runtime)
    code, stdin = program
    io = ScriptedIO(stdin)
    try:
        machine = _machine(module, code, io, runtime=runtime)
    except Exception as error:
        return [("error", *_error(error))]
    if limit is None:
        limit = _steps_to_halt(module, program, runtime=runtime)
    events: list[Event] = []
    try:
        for _ in range(limit):
            events.append((_views(machine, ignored), machine.snapshot(), io.getvalue()))
            if machine.halted:
                if policy is Completion.POST_HALT:
                    machine.step()
                    machine.step()  # idempotent by the VM contract
                    events.append(
                        (
                            "dumped",
                            _views(machine, ignored),
                            machine.snapshot(),
                            io.getvalue(),
                        )
                    )
                break
            machine.step()
        else:
            events.append(("capped", limit))
    except Exception as error:
        events.append(("error", *_error(error), machine.snapshot()))
    return events


def _steps_to_halt(
    module: ModuleType, program: Program, *, runtime: RuntimeSpec
) -> int:
    """The trace length that reaches the program's halt or error, else ``LIMIT``."""
    code, stdin = program
    steps = 0
    try:
        machine = _machine(module, code, ScriptedIO(stdin), runtime=runtime)
        while not machine.halted:
            if steps == CEILING:
                return LIMIT
            machine.step()
            steps += 1
    except Exception:
        pass  # the trace meets the same error at the same step
    return steps + 1


def _halts(events: list[Event]) -> bool:
    """Whether a trace ended by halting: no error, and no cap."""
    return events[-1][0] not in ("error", "capped")


def _capped(events: list[Event]) -> bool:
    """Whether a step cap, not the program, ended the trace."""
    return events[-1][0] == "capped"


def _cap_digits(code: str, limit: int | None) -> str:
    """Drop every digit past the first ``limit``; ``None`` keeps them all."""
    if limit is None:
        return code
    seen = itertools.accumulate(char.isdigit() for char in code)
    pairs = zip(code, seen, strict=True)
    return "".join(c for c, at in pairs if not (c.isdigit() and at > limit))


def _random_programs(
    corpus: list[Program], count: int, max_digits: int | None = None
) -> list[Program]:
    """Seeded programs over the corpus alphabet, and small integer tokens.

    Integer tokens appear when some corpus program is integers alone; a
    language that also takes assembly gets both kinds, half each.  A
    language's ``fuzz_max_digits`` caps the digits each one holds.
    """
    rng = random.Random(0)
    sources = (
        code.source if isinstance(code, esolangs.ProgramArtifact) else code
        for code, _ in corpus
    )
    texts = [code for code in sources if isinstance(code, str) and code.strip()]
    inputs = sorted({stdin for _, stdin in corpus}) or [""]
    numbers = [
        [int(token) for token in code.split()]
        for code in texts
        if all(token.lstrip("-").isdigit() for token in code.split())
    ]
    mixed = len(numbers) < len(texts)
    alphabet = sorted(set("".join(texts)) | {" "})
    # Negative values the corpus uses are special addresses; without them
    # a mutant of one went unseen.
    low = min([-1, *(value for row in numbers for value in row)])
    programs = []
    for _ in range(count):
        if numbers and not (mixed and rng.random() < 0.5):
            # Random digit strings address millions of cells; small ones
            # reach jumps, I/O and in-range writes instead.
            size = rng.randint(1, 15)
            words = (str(rng.randint(max(low, -16), 40)) for _ in range(size))
            code = " ".join(words)
        else:
            code = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 14)))
        programs.append((_cap_digits(code, max_digits), rng.choice(inputs)))
    return programs


def _example_text(page: Path, example: dict[str, str], key: str) -> str:
    """Return a wiki example's ``key``, inline or from its ``<key>_file``."""
    if f"{key}_file" in example:
        return (page.parent / example[f"{key}_file"]).read_text(encoding="utf-8")
    return example.get(key, "")


def corpus(name: str, count: int = RANDOM_PROGRAMS, max_n: int = 3) -> list[Program]:
    """Return the sample, wiki examples, generated rows and random programs."""
    fixed = fixed_corpus(name, max_n)
    return fixed + _random_programs(
        fixed, count, load_certification(LANGUAGES[name]).fuzz_max_digits
    )


def fixed_corpus(name: str, max_n: int = 3) -> list[Program]:
    """Return the sample, wiki examples and generated rows."""
    language = LANGUAGES[name]
    programs: list[Program] = []
    sample = SAMPLES.get(name)
    if sample is not None and isinstance(sample[0], str):
        programs.append((sample[0], sample[1]))
    tests = ROOT / "src/esolangs/languages" / language.id / "tests"
    path = tests / "cases.toml"
    if path.is_file():
        programs.extend(
            (
                _example_text(path, example, "source"),
                _example_text(path, example, "stdin"),
            )
            for example in tomllib.loads(path.read_text()).get("examples", [])
        )
    if language.backend is not None:
        bound = esolangs.Language(name)
        parameterized = bound.describe().parameterized
        for n in range(1, max_n + 1):
            for table in map("".join, itertools.product("01", repeat=1 << n)):
                for width in (None, 8) if n < 3 else (None,):
                    try:
                        program = bound.generate(table, width=width)
                    except GeneratorCapError:
                        continue
                    for row in range(1 << n):
                        bits = [int(c) for c in f"{row:0{n}b}"]
                        # Kept as generated: a raster or compressed program
                        # stringified is no longer that program.
                        if parameterized:
                            code = bound.instantiate(program, bits)
                            programs.append((code, ""))
                        else:
                            stdin = esolangs.encode_inputs(
                                name, bits, truth_table=table
                            )
                            programs.append((program, str(stdin)))
    return programs


def differences(
    old: ModuleType,
    new: ModuleType,
    programs: list[Program],
    ignored: frozenset[str] = frozenset(),
    *,
    runtime: RuntimeSpec,
) -> list[tuple[Program, int, Event | None, Event | None]]:
    """Return each differing program with its first differing step."""
    found = []
    for program in programs:
        before = trace(old, program, ignored, runtime=runtime)
        after = trace(new, program, ignored, runtime=runtime)
        if before == after:
            continue
        # A snapshot holding instances (Unlambda's terms and continuations,
        # FALSE's frames) never equals its twin from the other module copy:
        # __eq__ wants the same class object.  Such traces compare by fields.
        # Event by event, so a real difference stops at its first step.
        memo: dict[int, object] = {}  # both traces stay alive, so ids stay unique
        for step, (first, second) in enumerate(itertools.zip_longest(before, after)):
            if first != second and (
                first is None
                or second is None
                or _plain(first, memo) != _plain(second, memo)
            ):
                found.append((program, step, first, second))
                break
    return found


def _lap(
    module: ModuleType, work: list[tuple[Program, int]], *, runtime: RuntimeSpec
) -> float:
    """Seconds to build each machine and run it its step count."""
    _preparation(module, runtime)
    start = time.perf_counter()
    for (code, stdin), steps in work:
        with suppress(Exception):  # an error ends the run, as it did when traced
            machine = _machine(module, code, ScriptedIO(stdin), runtime=runtime)
            for _ in range(steps):
                machine.step()
    return time.perf_counter() - start


def speeds(
    old: ModuleType,
    new: ModuleType,
    programs: list[Program],
    *,
    runtime: RuntimeSpec,
    rounds: int = 5,
) -> tuple[float, float]:
    """Return each copy's steps per second over the longest-running programs.

    Both run the same steps, the trace's length, repeated until a lap takes
    0.2 s. Both copies warm the sized workload before timed laps; laps
    alternate and the fastest of ``rounds`` counts.
    """
    _preparation(old, runtime)
    _preparation(new, runtime)
    lengths = [(len(trace(new, p, frozenset(), runtime=runtime)), p) for p in programs]
    lengths.sort(key=lambda pair: pair[0], reverse=True)
    work = [(program, steps) for steps, program in lengths[:40]]
    work *= max(1, math.ceil(0.2 / max(_lap(new, work, runtime=runtime), 1e-6)))
    # Line's inherited warm prefix gave the baseline 15 misses versus 20.
    _lap(old, work, runtime=runtime)
    _lap(new, work, runtime=runtime)
    old_best = new_best = math.inf
    for _ in range(rounds):
        old_best = min(old_best, _lap(old, work, runtime=runtime))
        new_best = min(new_best, _lap(new, work, runtime=runtime))
    steps = sum(count for _, count in work)
    return steps / old_best, steps / new_best


def _worker(name: str, request: Path, mode: str) -> None:
    """Execute one shared corpus using only this process's interpreter tree."""
    rows, views, repetitions = json.loads(request.read_text())
    language = esolangs.Language(name)
    programs = [
        (language.from_json(source) if artifact else source, stdin)
        for artifact, source, stdin, _ in rows
    ]
    limits = [limit for *_, limit in rows]
    runtime = LANGUAGES[name].runtime
    module = importlib.import_module(INTERPRETERS[name])
    _preparation(module, runtime)
    if mode in {"calibrate", "speed"}:
        counts, repeats = repetitions
        work = list(zip(programs, counts, strict=True))
        if mode == "calibrate":
            lap = _lap(module, work, runtime=runtime)
            print(max(1, math.ceil(0.2 / max(lap, 1e-6))))
            return
        work *= repeats
        _lap(module, work, runtime=runtime)
        fastest = min(_lap(module, work, runtime=runtime) for _ in range(5))
        print(json.dumps(sum(counts) * repeats / fastest))
        return
    for program, limit in zip(programs, limits, strict=True):
        events = trace(module, program, frozenset(views), runtime=runtime, limit=limit)
        memo: dict[int, object] = {}
        fields = (repr(_plain(event, memo)) for event in events)
        if mode == "detail":
            print(json.dumps(list(fields)))
        else:
            digest = hashlib.sha256()
            for field in fields:
                data = field.encode("utf-8", "surrogatepass")
                digest.update(len(data).to_bytes(8))
                digest.update(data)
            print(
                json.dumps(
                    (digest.hexdigest(), len(events), _halts(events), _capped(events))
                )
            )


def _run_worker(src: Path, name: str, request: Path, mode: str) -> list[Any]:
    result = subprocess.run(
        [sys.executable, __file__, "--worker", name, str(request), mode],
        env=dict(os.environ, PYTHONPATH=str(src), PYTHONHASHSEED="0"),
        cwd=src.parent,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        raise SystemExit(result.stderr)
    return [json.loads(line) for line in result.stdout.splitlines()]


def main(argv: list[str] | None = None) -> int:
    """Print the first differences and the counts; return the exit status."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("language")
    parser.add_argument(
        "--old", default="main", help="revision with declared factory (default main)"
    )
    parser.add_argument("--mutant", type=Path, help="broken copy that must differ")
    parser.add_argument(
        "--ignore-views", default="", help="comma-separated renamed views"
    )
    parser.add_argument("--random", type=int, default=RANDOM_PROGRAMS)
    parser.add_argument("--speed", action="store_true", help="also compare steps/s")
    parser.add_argument(
        "--mutant-target",
        type=Path,
        help="module path within src replaced by the mutant",
    )
    args = parser.parse_args(argv)
    try:
        name = resolve(args.language)
    except ValueError as exc:
        parser.error(str(exc))
    ignored = frozenset(filter(None, args.ignore_views.split(",")))
    checkout = importlib.import_module("scripts.gendiff").checkout_source

    programs = corpus(name, args.random)
    language = esolangs.Language(name)
    # The random programs come last, ``args.random`` of them; the fixed ones
    # before them are traced to their halt, the random ones to ``LIMIT``.
    fixed = max(0, len(programs) - args.random)
    limits = [None] * fixed + [LIMIT] * (len(programs) - fixed)
    rows = [
        (False, code, stdin, limit)
        if isinstance(code, str)
        else (True, language.to_json(code), stdin, limit)
        for (code, stdin), limit in zip(programs, limits, strict=True)
    ]
    with tempfile.TemporaryDirectory() as directory:
        scratch = Path(directory)
        old = checkout(args.old, scratch / "old")
        new = ROOT / "src"
        request = scratch / "corpus.json"
        request.write_text(json.dumps((rows, sorted(ignored), [])))
        before = _run_worker(old, name, request, "trace")
        after = _run_worker(new, name, request, "trace")
        changes = [
            i
            for i, (first, second) in enumerate(zip(before, after, strict=True))
            if first != second
        ]
        halting = sum(row[2] for row in after)
        capped = [i for i, row in enumerate(after) if row[3]]
        fixed_capped = sum(i < fixed for i in capped)
        print(
            f"{name}: {len(rows)} programs ({halting} halt cleanly; "
            f"{fixed_capped} of {fixed} fixed still running at {CEILING:,} "
            f"steps and {len(capped) - fixed_capped} random at {LIMIT}, "
            f"compared to that cap), {len(changes)} differ from {args.old}"
        )
        failed = bool(changes)
        if args.mutant is not None:
            target = args.mutant_target or Path(
                importlib.import_module(INTERPRETERS[name]).__file__ or ""
            ).relative_to(new)
            mutated = scratch / "mutant" / "src"
            shutil.copytree(new, mutated, ignore=shutil.ignore_patterns("__pycache__"))
            if target.is_absolute() or ".." in target.parts:
                parser.error("--mutant-target must be relative to src")
            shutil.copyfile(args.mutant, mutated / target)
            controls = _run_worker(mutated, name, request, "trace")
            caught = sum(a != b for a, b in zip(after, controls, strict=True))
            print(f"control: mutant differs on {caught}")
            failed |= not caught
        if changes:
            sample = changes[:3]
            request.write_text(
                json.dumps(([rows[i] for i in sample], sorted(ignored), []))
            )
            left = _run_worker(old, name, request, "detail")
            right = _run_worker(new, name, request, "detail")
            for index, first, second in zip(sample, left, right, strict=True):
                for step, (x, y) in enumerate(itertools.zip_longest(first, second)):
                    if x != y:
                        print(
                            f"DIFF program {index} at step {step}: "
                            f"{str(x)[:300]} -> {str(y)[:300]}"
                        )
                        break
        if args.speed:
            longest = sorted(
                range(len(after)), key=lambda i: after[i][1], reverse=True
            )[:40]
            selected = [rows[i] for i in longest]
            counts = [after[i][1] for i in longest]
            request.write_text(json.dumps((selected, [], (counts, 1))))
            (repeats,) = _run_worker(new, name, request, "calibrate")
            request.write_text(json.dumps((selected, [], (counts, repeats))))
            (was,) = _run_worker(old, name, request, "speed")
            (now,) = _run_worker(new, name, request, "speed")
            change = now / was - 1
            print(f"speed: {was:,.0f} -> {now:,.0f} steps/s ({change:+.0%})")
            failed |= change < -SLOWDOWN
    return int(failed)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        _worker(sys.argv[2], Path(sys.argv[3]), sys.argv[4])
    else:
        raise SystemExit(main())
