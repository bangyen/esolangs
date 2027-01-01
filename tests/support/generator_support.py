"""Generator round-trip checks for the development suite."""

import random
from collections.abc import Callable, Iterable
from itertools import pairwise, product
from math import isqrt
from operator import lt

import esolangs
from esolangs._bindings import TEMPLATE_CHAR, fill_runs
from esolangs.generation.projection import counted_lookup, input_weights
from esolangs.registry import resolve
from esolangs.registry._certification import load as load_certification
from esolangs.runtime._vm_adapter import _capture_workspace
from esolangs.runtime.io import ScriptedIO
from scripts.source_units import source_units
from tests.support.evaluation import _DEFAULT, _Default, _evaluate
from tests.support.event_io import ReadFirstIO
from tests.support.execution import run_observed
from tests.support.witness_tables import narrow_automaton, parity, row_bits


def generator_for(language: str):
    """Exercise the typed backend."""
    from functools import wraps

    from esolangs.generation.requests import GenerationRequest
    from esolangs.generation.template import TemplateLayout
    from esolangs.registry import LANGUAGES

    lang = LANGUAGES[resolve(language)]
    assert lang.backend is not None
    operation = lang.backend.generate

    @wraps(operation)
    def emit(table: str):
        program = operation(GenerationRequest(table))
        return program.source if isinstance(program, TemplateLayout) else program

    return emit


def assert_every_row(
    language: str, table: str, *, program: esolangs.ProgramSource | None = None
) -> None:
    """Check every row through the public I/O contract, generating when omitted."""
    n = len(table).bit_length() - 1
    if program is None:
        program = esolangs.generate(language, table)
    for row in range(len(table)):
        bits = [(row >> (n - 1 - i)) & 1 for i in range(n)]
        stdin = esolangs.encode_inputs(language, bits)
        got = run_observed(language, program, stdin=stdin, timeout=5).output
        assert esolangs.read_answer(language, got) == table[row], (table, row)


def assert_saved_rows(
    language: esolangs.Language,
    program: esolangs.Artifact,
    table: str,
    rows: Iterable[int],
) -> None:
    """Check selected answers and input consumption after portable restoration."""
    document = language.to_json(program)
    restored = language.from_json(document)
    assert language.to_json(restored) == document
    template = isinstance(restored, esolangs.TemplateArtifact)
    prepared = None if template else language.prepare(restored)
    termination = language.describe().answer_mode == "termination"
    limits = esolangs.ExecutionLimits(max_steps=200_000) if termination else None
    n = len(table).bit_length() - 1
    for row in rows:
        bits = row_bits(row, n)
        result = (
            restored.evaluate(bits, limits=limits)
            if prepared is None
            else prepared.evaluate(bits, limits=limits)
        )
        assert result.answer == table[row], (language.name, row)
        if template:
            assert result.observation.input_reads == 0
            assert result.observation.input_position == 0
        else:
            stdin = language.encode_inputs(bits)
            assert (
                len(stdin.rstrip("\n"))
                <= result.observation.input_position
                <= len(stdin)
            )
        if termination:
            assert result.termination is not None
        else:
            assert result.observation.completion is not None


def assert_interior_prefix_lookup(name: str, characters: int) -> None:
    """Measure and execute a lookup over an eighth surrounded by zeros."""
    rng = random.Random(1847)
    bits = "".join(rng.choice("01") for _ in range(1024))
    table = "0" * 384 + bits[384:512] + "0" * 512
    language = esolangs.Language(name)
    artifact = language.generate(table)
    assert len(artifact.source) == characters
    assert_saved_rows(language, artifact, table, (0, 383, 384, 385, 511, 512, 1023))


def assert_a_heavy_class(name: str) -> None:
    """Assert four rows of a table where two alike inputs of 14 weigh 4,096."""
    table = narrow_automaton(14, 12, 5)
    weighted = counted_lookup(input_weights(table, 14))
    assert weighted is not None
    assert max(weighted.weights) == 4096
    artifact = esolangs.generate(name, table)
    for row in (0, 5000, 12287, 16383):
        assert artifact.evaluate(row_bits(row, 14)).answer == table[row]


def assert_two_classes_of_six(name: str, size: int) -> None:
    """Assert the characters and 16 rows of a table counting inputs in two halves."""
    table = "".join(
        str(int((3 * (row >> 6).bit_count() + (row & 63).bit_count() ** 2) % 5 < 2))
        for row in range(4096)
    )
    artifact = esolangs.generate(name, table)
    assert len(str(artifact.source)) == size
    for row in (0, 4095, *random.Random(12).sample(range(4096), 14)):
        assert artifact.evaluate(row_bits(row, 12)).answer == table[row], row


def assert_two_numbers(
    name: str,
    size: int,
    walks: Callable[[str, int], Iterable[esolangs.ProgramSource]] | None = None,
    arities: Iterable[int] = (4, 6),
) -> None:
    """Assert every row of the ``walks`` of two numbers' tables, and one's size.

    The tables are a shared 1, ``a < b``, ``a = b`` and a carry; without
    ``walks`` the shipped programs run.  ``size`` is a shared 1's at n=12.
    """
    for n in arities:
        half = 1 << n // 2
        pairs = [divmod(row, half) for row in range(1 << n)]
        for table in (
            "".join("01"[a & b > 0] for a, b in pairs),
            "".join("01"[a < b] for a, b in pairs),
            "".join("01"[a == b] for a, b in pairs),
            "".join("01"[a + b >= half] for a, b in pairs),
        ):
            if walks is None:
                shipped = esolangs.generate(name, table)
                for row, answer in enumerate(table):
                    assert shipped.evaluate(row_bits(row, n)).answer == answer, row
                continue
            forced = [*walks(table, n)]
            assert forced
            for program in forced:
                assert _evaluate(name, program, inputs=n) == table
    table = "".join("01"[row >> 6 & row & 63 > 0] for row in range(4096))
    artifact = esolangs.generate(name, table)
    assert len(str(artifact.source)) == size
    for row in (0, 4095, *random.Random(12).sample(range(4096), 14)):
        assert artifact.evaluate(row_bits(row, 12)).answer == table[row], row


def assert_native_rows(
    language, table, program, run, *, sentinel="7", token=False, count_whitespace=False
):
    """Check native answers, read-before-write ordering and the following record."""
    n = len(table).bit_length() - 1
    for row, expected in enumerate(table):
        stdin = esolangs.encode_inputs(language, row_bits(row, n))
        io = ReadFirstIO(
            stdin + sentinel, expected=len(stdin.rstrip()) if count_whitespace else n
        )
        run(program, io)
        got = io.getvalue()
        assert io.past_end == 0
        if token:
            assert io.input_token() == sentinel.strip()
        else:
            assert io.input_char() == ord(sentinel)
        assert esolangs.read_answer(language, got) == expected, (table, row)


def assert_proved_resource_cap(name: str) -> None:
    """Require a declared cap backed by a language-wide scaling obstruction."""
    from esolangs.registry import LANGUAGES
    from tests.proofs._roadmap import load

    lang = LANGUAGES[resolve(name)]
    row = load().by_name().get(lang.name)
    assert row is not None
    assert row.totality == "Cap"
    assert row.output_size == "Language lower bound"
    assert lang.backend.restrictions


def assert_cap_allowed(name: str, inputs: int) -> None:
    """Allow a ``GeneratorCapError`` at ``inputs`` only where a cap permits it.

    Past the declared ``max_inputs`` the refusal is the catalog's contract;
    within it only a proved resource cap may refuse, so a generator that
    starts refusing tables it should build fails instead of being skipped.
    """
    from esolangs.registry import LANGUAGES

    cap = LANGUAGES[resolve(name)].backend.max_inputs
    if cap is not None and inputs > cap:
        return
    assert_proved_resource_cap(name)


def shared_test_band(name: str, test: str) -> str | None:
    """A language's own band for one shared test: ``[test_bands]`` in its toml."""
    import tomllib
    from pathlib import Path

    from esolangs.registry import LANGUAGES

    path = (
        Path(esolangs.__file__).parent
        / "languages"
        / LANGUAGES[resolve(name)].id
        / "language.toml"
    )
    if not path.exists():
        return None
    bands = tomllib.loads(path.read_text(encoding="utf-8")).get("test_bands", {})
    return bands.get(test)


def probe_table(name: str, default: str = "0110") -> str:
    """Use a compact executable witness when a proved cap forbids the corpus."""
    from esolangs.registry import LANGUAGES

    lang = LANGUAGES[resolve(name)]
    if load_certification(lang).benchmark_tables:
        assert_proved_resource_cap(name)
        return next(
            table
            for table in load_certification(lang).benchmark_tables
            if "0" in table and "1" in table
        )
    return default


def multiple_tables() -> list[str]:
    """A fixed corpus of 128-bit truth tables for residual-structure tests.

    Two structured tables plus six seeded random ones, so the medium-marked
    parametrized tests exercise repeated bands across identical inputs.
    """
    rng = random.Random(88417)
    a, b = "00010111", "01101001"
    four = (
        "0001011101101001",
        "0110100100010111",
        "1010110010001101",
        "1101001010010010",
    )
    return [
        a + b + b + a + a + b + a + b,
        "".join(four[(row // 4 + row % 4) % 4] for row in range(16)),
        *("".join(str(rng.randrange(2)) for _ in range(128)) for _ in range(6)),
    ]


def evaluate_generated(
    language: str,
    table: str,
    timeout: float | _Default | None = _DEFAULT,
    width: int | None = None,
    *,
    isolated: bool = False,
) -> str:
    """Generate a table's program, then evaluate its observed answers."""
    program = esolangs.generate(language, table, width=width)
    inputs = len(table).bit_length() - 1
    return _evaluate(language, program, timeout, inputs=inputs, isolated=isolated)


def verify_generated(
    language: str,
    table: str,
    timeout: float | _Default | None = _DEFAULT,
    width: int | None = None,
    *,
    isolated: bool = False,
) -> bool:
    """Compare a generator's observed table with its requested table."""
    return (
        evaluate_generated(language, table, timeout, width, isolated=isolated) == table
    )


#: What a coverage failure for a new language says to do: ``check`` names
#: the file and the entry, so the messages need not repeat it.
CHECK = "`just check-language <name>` names the entry to add"


def assert_an_ignored_input_costs(
    name: str, n: int, cost: int, *, inner: str | None = None
) -> None:
    """An input the table ignores adds ``cost`` characters, read and dropped.

    Lifted at every position from an ``n``-input one-hot table, or ``inner``.
    A lookup indexed by the essential inputs still reads the ignored one; it
    used to grow as much as a real input, the table doubled over the bit.
    """

    if inner is None:
        inner = "".join(str(int(row.bit_count() == 1)) for row in range(2**n))
    build = generator_for(name)
    assert build is not None
    for at in (0, n // 2, n):
        low = n - at
        table = "".join(
            inner[row >> (low + 1) << low | row & ((1 << low) - 1)]
            for row in range(2 * len(inner))
        )
        assert len(build(table)) - len(build(inner)) == cost, at
    assert evaluate_generated(name, table, timeout=30) == table


def overruns(name: str, table: str) -> tuple[int, int]:
    """Return how many widths a layout overran, and by the worst margin."""
    counted = [
        max(
            len(line)
            for line in esolangs.generate(name, table, width=w).source.splitlines()
        )
        - w
        for w in range(1, 124, 4)
    ]
    over = [margin for margin in counted if margin > 0]
    return len(over), max(over, default=0)


def assert_parity_at_most_doubles(generator, arities, slack=0):
    """A parity table's source at most doubles per input, plus ``slack``."""
    sizes = [len(generator(parity(n))) for n in arities]
    assert all(b <= 2 * a + slack for a, b in pairwise(sizes)), sizes


def run_filled(run, template: str, setters, row: int, n: int, char: str = "") -> str:
    """Fill ``template`` with row ``row``'s ``n`` bits, run it, return its output."""
    io = ScriptedIO("")
    run(fill_runs(template, char or TEMPLATE_CHAR, setters, row_bits(row, n)), io)
    return io.getvalue()


def run_read(run, program: str, words: tuple[str, str], row: int, n: int) -> str:
    """Run ``program`` on row ``row``'s ``n`` bits, a line ``words[bit]`` each."""
    io = ScriptedIO("".join(words[bit] + "\n" for bit in row_bits(row, n)))
    run(program, io)
    return io.getvalue()


def run_lines(run, program: str, bits: str) -> tuple[str, int]:
    """Run a grid ``program`` on ``bits``; return its output and reads."""
    io = ScriptedIO(bits)
    run(program.splitlines(), io)
    return io.getvalue(), io.reads


def assert_shared_program(
    language, table, plain, command_bound, *, size=len, rows=None
):
    """Execute shared-program rows and check their answers and command counts."""
    from esolangs.debugger import make_vm

    n = len(table).bit_length() - 1
    program = esolangs.generate(language, table)
    assert plain is None or size(program.source) < size(plain)
    parameterized = esolangs.describe(language).parameterized
    for row in range(len(table)) if rows is None else rows:
        expected = table[row]
        bits = [int(bit) for bit in format(row, f"0{n}b")]
        source = (
            esolangs.Language(language).instantiate(program, bits)
            if parameterized
            else program
        )
        stdin = (
            ""
            if parameterized
            else esolangs.encode_inputs(language, bits, truth_table=table)
        )
        machine = make_vm(language, source, stdin=stdin)
        commands, written = measure_run(machine, limit=command_bound)
        assert machine.halted
        if machine.dumps_on_the_post_halt_step:
            machine.step()
            written.sample(_capture_workspace(machine))
            commands += 1
        assert esolangs.read_answer(language, machine.output) == expected
        assert commands <= command_bound


def near_even_counts(size: int) -> set[int]:
    """Return ``size`` and the chunk counts near the divisors of ``size - 1``.

    Those are every count that splits ``size`` items near-evenly: O(sqrt size).
    """
    counts = {size}
    for divisor in range(1, isqrt(size - 1) + 1):
        counts.update((divisor + 1, (size - 1) // divisor + 1))
    return counts


def assert_constant_output(run, code, io, expected, reads, **run_kwargs):
    """Run a constant program; check output and reads without touching its sentinel."""
    run(code, io, **run_kwargs)
    assert io.getvalue() == expected
    assert io.reads == reads
    assert io.past_end == 0


def assert_constant_roots(language, run, *, split=False, token=False):
    """Check constants, all reads and the following character or numeric record."""
    for n in range(1, 13):
        for bit in "01":
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate(language, bit * (1 << n), **options).source
                for row in ("0" * n, "1" * n):
                    stdin = esolangs.encode_inputs(language, list(map(int, row)))
                    io = ReadFirstIO(stdin + ("7\n" if token else "7"), expected=n)
                    assert_constant_output(
                        run, program.splitlines() if split else program, io, bit, n
                    )
                    assert (io.input_num() if token else io.input_char()) == (
                        7 if token else ord("7")
                    )


def measure_run(machine, *, limit=None):
    """Return step count and sampled written state, stopping past ``limit``."""
    from esolangs.runtime._state import WorkspaceSnapshot
    from scripts.benchmark import WrittenState

    project = getattr(type(machine), "workspace_snapshot", None)

    def capture():
        if project is None:
            return _capture_workspace(machine)
        state = project(machine)
        if not isinstance(state, WorkspaceSnapshot):
            raise TypeError("workspace_snapshot must return a WorkspaceSnapshot")
        return state

    written = WrittenState(capture())
    commands = 0
    while not machine.halted and (limit is None or commands <= limit):
        machine.step()
        written.sample(capture())
        commands += 1
    return commands, written


def measured_worst(machine, language, source, table, rows=None):
    """Check each row's answer; return the most steps and written bits."""
    n = len(table).bit_length() - 1
    steps = bits = 0
    for row in range(len(table)) if rows is None else rows:
        io = ScriptedIO(esolangs.encode_inputs(language, row_bits(row, n)))
        count, written = measure_run(machine(source, io))
        assert esolangs.read_answer(language, io.getvalue()) == table[row], row
        steps, bits = max(steps, count), max(bits, written.bits)
    return steps, bits


def constant_runs(
    language, make_machine, program, n, bit, *, limit, token=False, strip=False
):
    """Yield steps and peak written bits, checking constant I/O and the next record."""
    from scripts.benchmark import WrittenState
    from tests.support.event_io import count_steps

    for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
        stdin = esolangs.encode_inputs(language, row_bits(row, n))
        io = ReadFirstIO(stdin + ("\n7\n" if token else "7"), expected=n)
        machine = make_machine(program, io)
        written = WrittenState(machine.workspace_snapshot())
        steps = count_steps(machine, limit - 1, written=written)
        assert (io.getvalue().strip() if strip else io.getvalue()) == bit
        assert io.past_end == 0
        assert (io.input_num() if token else io.input_char()) == (
            7 if token else ord("7")
        )
        yield steps, written.bits


def constant_layouts(build, balance, table):
    """Check the default and exhaustive balance oracle; return every width's source."""
    from esolangs.generation.wrap import balance_score

    default = build(table)
    assert build(table, len(default)) == default
    layouts = {width: build(table, width) for width in range(1, len(default) + 1)}
    oracle = min(layouts.values(), key=balance_score)
    assert balance_score(balance(table, default)) == balance_score(oracle)
    return layouts


def source_shape(source):
    """Return text characters, LF-separated rows and maximum row width."""
    rows = source.split("\n")
    return len(source), len(rows), max(map(len, rows))


def constant_programs(language, arities):
    """Yield each constant source with its arity, bit and exact option dictionary."""
    for n, bit, options, program in constant_artifacts(language, arities):
        yield n, bit, options, program.source


def three_input_corpus_size(language):
    """Sum emitted source lengths over every three-input Boolean function."""
    return sum(
        len(esolangs.generate(language, format(value, "08b")).source)
        for value in range(256)
    )


def constant_artifacts(language, arities):
    """Yield each constant artifact with its arity, bit and exact options."""
    for n in arities:
        for bit in "01":
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate(language, bit * (1 << n), **options)
                yield n, bit, options, program


def assert_two_halves(language: str, size: int) -> None:
    """A random table of six inputs xor another has the size and answers."""
    _assert_parts(language, size, 2, 6)


def assert_three_parts(language: str, size: int, inputs: int = 4) -> None:
    """Three random tables of ``inputs`` each, xored, have the size and answers."""
    _assert_parts(language, size, 3, inputs)


def _assert_parts(language: str, size: int, parts: int, inputs: int) -> None:
    draw = random.Random(3)
    table = "0"
    for _ in range(parts):
        part = [draw.randrange(2) for _ in range(1 << inputs)]
        table = "".join(str(int(a) ^ b) for a in table for b in part)
    artifact = esolangs.generate(language, table)
    assert source_units(artifact.source) == size
    n = parts * inputs
    for row in (0, len(table) - 1, *draw.sample(range(len(table)), 30)):
        assert artifact.evaluate(row_bits(row, n)).answer == table[row]


def assert_halves_in_step(
    language: str, size: int, rule: Callable[[int, int], object] = lt
) -> None:
    """``rule`` on two numbers of six bits has the size and answers."""
    table = "".join(str(int(bool(rule(a, b)))) for a in range(64) for b in range(64))
    artifact = esolangs.generate(language, table)
    assert source_units(artifact.source) == size
    for a, b in product((0, 21, 31, 32, 42, 63), repeat=2):
        assert artifact.evaluate(row_bits(64 * a + b, 12)).answer == table[64 * a + b]
