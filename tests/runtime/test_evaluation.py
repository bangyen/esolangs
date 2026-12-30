"""The private evaluation harness: supplied programs and budgets."""

import re
import threading
from dataclasses import replace
from functools import partial
from io import StringIO
from pathlib import Path

import pytest

import esolangs
import tests.support.evaluation as evaluator
from esolangs import serialization
from esolangs.registry import Catalog
from esolangs.runtime.io import ScriptedIO
from tests.support.evaluation import _evaluate, _iter_evaluate, _row_answerer
from tests.support.generator_support import probe_table
from tests.support.pick import first, languages
from tests.support.reference import REFERENCE


def _kinds() -> list[str]:
    """One generator language per source kind, answer mode and input shape."""
    seen: dict[tuple, str] = {}
    for name in languages(boolean_generator=True):
        facts = esolangs.describe(name)
        key = (facts.source_kind, facts.answer_mode, facts.parameterized)
        seen.setdefault(key, name)
        seen.setdefault((facts.input_shape,), name)
    return sorted(set(seen.values()))


@pytest.mark.parametrize("name", _kinds())
@pytest.mark.parametrize("gzip", [False, True])
def test_evaluate_files(name: str, tmp_path: Path, *, gzip: bool) -> None:
    table = probe_table(name)
    program = esolangs.generate(name, table)
    path = tmp_path / "source"
    if gzip and esolangs.describe(name).source_kind == "raster":
        with pytest.raises(esolangs.ProgramError, match="rasters use PNG"):
            serialization.to_file(name, program, path, gzip=True)
        assert not path.exists()
        return
    inputs = len(table).bit_length() - 1
    if isinstance(program, esolangs.TemplateArtifact):
        path.write_text(serialization.to_json(name, program))
        restored = serialization.from_json(name, path.read_text())
        assert _evaluate(name, restored, inputs=inputs) == table
        answer = _row_answerer(
            name,
            terminating=esolangs.describe(name).answer_mode == "termination",
            isolated=False,
            settings=program.settings,
            scale=None,
            max_output=None,
            max_memory=None,
        )
        for row, expected in enumerate(table):
            bits = [row >> shift & 1 for shift in reversed(range(inputs))]
            serialization.to_file(
                name,
                esolangs.Language(name).instantiate(restored, bits),
                path,
                gzip=gzip,
            )
            loaded = esolangs.Language(name).from_file(
                path, settings=program.settings, normalize=True
            )
            assert answer(loaded, "", 30) == expected
        return
    serialization.to_file(name, program, path, gzip=gzip)
    assert _evaluate(name, path, inputs=inputs) == table


@pytest.mark.parametrize("inputs", [True, 0, 65, 2.5, "2"])
def test_api_refuses_bad_inputs(inputs: object) -> None:
    with pytest.raises(esolangs.ArgumentError, match="inputs must"):
        _evaluate(REFERENCE, ",.", inputs=inputs)


def test_api_refuses_bad_source() -> None:
    with pytest.raises(esolangs.ProgramError, match="string of source"):
        _evaluate(REFERENCE, 42, inputs=1)


@pytest.mark.parametrize(
    "name",
    [first(source_kind="text", answer_mode=m) for m in ("output", "termination")],
)
def test_api_refuses_raster_for_text_answer(name: str) -> None:
    raster = esolangs.generate(first(source_kind="raster"), "0110").source
    with pytest.raises(
        esolangs.ProgramError, match="requires text source, but the program is a Raster"
    ):
        _evaluate(name, raster, inputs=2)


def test_timeout_is_not_a_boolean_answer() -> None:
    with pytest.raises(esolangs.ExecutionTimeoutError) as exc:
        _evaluate(REFERENCE, "+[]", inputs=1, timeout=0.01)
    assert any("row 0" in note for note in exc.value.__notes__)


def test_answer_rejection_keeps_successful_execution_evidence() -> None:
    api = esolangs.Language(REFERENCE)
    program = api.from_source(",+.")
    result = api.run(program, stdin=api.encode_inputs([1])).unwrap()
    assert result.output == "2"
    with pytest.raises(esolangs.ProgramError, match="no answer") as caught:
        program.evaluate([1])
    assert caught.value.observation == result
    assert caught.value.partial_output == result.output


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"answer_mode": "termination"}, "invalid termination answer encoding"),
        (
            {"answer_mode": "termination", "answer_values": ("halts",)},
            "invalid answer encoding",
        ),
        ({"answer_mode": "unknown"}, "invalid answer mode"),
        ({"answer_values": ("1", "1")}, "invalid answer encoding"),
        ({"answer_values": ("1",)}, "invalid answer encoding"),
        (
            {"answer_values": ("false", "true")},
            "invalid answer encoding.*answer_pattern",
        ),
        ({"answer_values": ("0", "")}, "invalid answer encoding.*answer_pattern"),
        ({"answer_values": ("0", "\u00a0")}, "invalid answer encoding.*answer_pattern"),
        ({"answer_pattern": "("}, "invalid answer pattern"),
    ],
)
def test_invalid_answer_contracts_stop_before_execution(
    monkeypatch, changes, message
) -> None:
    from esolangs.operations import evaluation
    from esolangs.runtime import _execution, _isolated

    api = esolangs.Language(REFERENCE)
    declaration = api.catalog.languages[api.name]
    contract = replace(declaration.contract, **changes)
    scoped = Catalog([replace(declaration, contract=contract)]).bind(api.name)
    artifact = scoped.from_source(",.")
    prepared = scoped.prepare(artifact)
    assert scoped.encode_inputs([0]) == "0"
    assert prepared.run(stdin="0").unwrap().output == "0"

    def unexpected_execution(*_args, **_kwargs):
        pytest.fail("invalid answer contract started execution")

    monkeypatch.setattr(evaluation, "_execute_outcome", unexpected_execution)
    monkeypatch.setattr(_execution, "invoke", unexpected_execution)
    monkeypatch.setattr(_isolated, "_invoke_worker", unexpected_execution)
    for evaluate in (
        partial(artifact.evaluate, [0]),
        partial(prepared.evaluate, [0]),
    ):
        for limits in (esolangs.ExecutionLimits(max_steps=4), None):
            with pytest.raises(esolangs.ProgramError, match=message) as caught:
                evaluate(limits=limits)
            assert caught.value.observation is None
    with pytest.raises(esolangs.ArgumentError, match="output must be a string"):
        scoped.read_answer(None)  # type: ignore[arg-type]
    with pytest.raises(esolangs.ProgramError, match=message):
        scoped.read_answer("0")


@pytest.mark.parametrize(
    ("values", "pattern", "alphabet", "source", "output", "reads"),
    [
        (("Ö", "é"), "", ("Ö", "é"), ",.", "é", 1),
        (
            ("fals", "true"),
            r"(?:fals|true)",
            ("false", "true"),
            ",.,.,.,.",
            "true",
            4,
        ),
        (("0", "1"), re.compile(r"\d\Z"), ("0", "1"), ",.", "1", 1),
    ],
)
def test_answer_contract_decodes_single_characters_or_explicit_matches(
    values, pattern, alphabet, source, output, reads
) -> None:
    api = esolangs.Language(REFERENCE)
    declaration = api.catalog.languages[api.name]
    contract = replace(
        declaration.contract,
        alphabet=alphabet,
        answer_values=values,
        answer_pattern=pattern,
    )
    scoped = Catalog([replace(declaration, contract=contract)]).bind(api.name)
    artifact = scoped.from_source(source)
    result = artifact.evaluate([1])
    assert result.answer == scoped.read_answer(output) == "1"
    assert result.observation.output == output
    assert result.observation.input_reads == reads
    assert scoped.prepare(artifact).evaluate([1]) == result


def _scoped_contract(**changes) -> esolangs.Language:
    api = esolangs.Language(REFERENCE)
    declaration = api.catalog.languages[api.name]
    contract = replace(declaration.contract, **changes)
    return Catalog([replace(declaration, contract=contract)]).bind(api.name)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"input_shape": "unknown"}, "invalid input shape"),
        ({"alphabet": ("0",)}, "invalid input encoding"),
        ({"alphabet": (1, "1")}, "invalid input encoding"),
        ({"alphabet": ("", "x")}, "ambiguous when concatenated"),
        ({"alphabet": ("x", "xx")}, "ambiguous when concatenated"),
        (
            {"input_shape": "char_stream_cyclic", "alphabet": ("ab", "abab")},
            "ambiguous when concatenated",
        ),
        ({"input_shape": "line_per_bit", "alphabet": ("x", "x\nx")}, "one line"),
        ({"input_shape": "line_per_bit", "alphabet": ("x", "x\r")}, "CRLF decoding"),
    ],
)
def test_input_contract_validation_does_not_affect_answer_decoding(
    monkeypatch, changes, message
) -> None:
    from esolangs.operations import evaluation

    def unexpected_execution(*_args, **_kwargs):
        pytest.fail("invalid input contract started execution")

    scoped = _scoped_contract(**changes)
    assert scoped.read_answer("1") == "1"
    with pytest.raises(esolangs.ProgramError, match=message):
        scoped.encode_inputs([0, 1])
    monkeypatch.setattr(evaluation, "_execute_outcome", unexpected_execution)
    artifact = scoped.from_source(",.")
    with pytest.raises(esolangs.ProgramError, match=message) as caught:
        artifact.evaluate([0, 1])
    assert caught.value.observation is None


@pytest.mark.parametrize("shape", ["char_stream", "char_stream_cyclic"])
def test_stream_alphabet_can_have_distinct_variable_width_values(shape: str) -> None:
    scoped = _scoped_contract(
        input_shape=shape,
        alphabet=("x", "xy"),
        answer_pattern=r"(?:xyx|xxy)",
        answer_values=("xyx", "xxy"),
    )
    artifact = scoped.from_source(",.,.,.")
    for bits, output, answer in (([0, 1], "xxy", "1"), ([1, 0], "xyx", "0")):
        assert scoped.encode_inputs(bits) == output
        result = artifact.evaluate(bits)
        assert result.answer == answer
        assert result.observation.output == output
        assert result.observation.input_reads == 3


@pytest.mark.parametrize(
    ("alphabet", "lines"), [(("", "x"), ("", "x")), (("x\r", "y\r"), ("x", "y"))]
)
def test_line_alphabet_accepts_empty_lines_and_distinct_crlf(alphabet, lines) -> None:
    scoped = _scoped_contract(input_shape="line_per_bit", alphabet=alphabet)
    for first_bit, second_bit in ((0, 1), (1, 0)):
        encoded = scoped.encode_inputs([first_bit, second_bit])
        # Either alphabet needs the last newline: an empty last line or a CR.
        assert encoded == f"{alphabet[first_bit]}\n{alphabet[second_bit]}\n"
        io = ScriptedIO(encoded)
        assert (io.input_str(), io.input_str()) == (lines[first_bit], lines[second_bit])
        assert io.position() == len(encoded)


@pytest.mark.parametrize(
    ("shape", "encoded"),
    [("row_index", ("1", "2")), ("row_digits", ("101", "110"))],
)
def test_indexed_rows_ignore_the_alphabet(shape: str, encoded: tuple[str, str]) -> None:
    scoped = _scoped_contract(input_shape=shape, alphabet=("x", "xx"))
    assert (scoped.encode_inputs([0, 1]), scoped.encode_inputs([1, 0])) == encoded


def test_reversed_termination_contract_uses_its_declared_bit_order() -> None:
    api = esolangs.Language(REFERENCE)
    declaration = api.catalog.languages[api.name]
    contract = replace(
        declaration.contract,
        answer_mode="termination",
        answer_values=("diverges", "halts"),
        answer_pattern="(",
    )
    scoped = Catalog([replace(declaration, contract=contract)]).bind(api.name)
    limits = esolangs.ExecutionLimits(max_steps=5)
    for program, expected in (("[.]", "1"), ("+[]", "0")):
        artifact = scoped.from_source(program)
        assert artifact.evaluate([0], limits=limits).answer == expected
        assert scoped.prepare(artifact).evaluate([0], limits=limits).answer == expected


def _termination_language(*, random: bool = False) -> esolangs.Language:
    api = esolangs.Language(REFERENCE)
    declaration = api.catalog.languages[api.name]
    contract = replace(
        declaration.contract,
        answer_mode="termination",
        answer_values=("halts", "diverges"),
    )
    runtime = (
        replace(declaration.runtime, random=True, reproducible_seed=4)
        if random
        else declaration.runtime
    )
    return Catalog([replace(declaration, contract=contract, runtime=runtime)]).bind(
        api.name
    )


@pytest.mark.medium
@pytest.mark.parametrize(
    "deadline", [{}, {"total_timeout": 5}, {"preparation_timeout": 5}]
)
def test_termination_observes_completed_commands_and_loading_errors(deadline) -> None:
    api = _termination_language()
    limits = esolangs.ExecutionLimits(max_steps=2, **deadline)
    result = api.from_source(",.").evaluate([0], limits=limits)
    completed = esolangs.ExecutionResult("0", 1, 1, 0, steps=2)
    assert result.answer == "0"
    assert result.termination.commands == 2
    assert result.observation == completed
    with pytest.raises(esolangs.ExecutionCapError) as stopped:
        api.from_source(",.,").evaluate([0], limits=limits)
    assert stopped.value.observation == completed
    with pytest.raises(esolangs.InputExhaustedError) as fault:
        api.from_source(",.,").evaluate(
            [0], limits=replace(limits, max_steps=3), catalog=api.catalog
        )
    assert fault.value.observation == replace(completed, input_past_end=1)
    with pytest.raises(esolangs.ProgramError) as rejected:
        api.from_source("[").evaluate([0], limits=limits)
    assert rejected.value.observation == esolangs.ExecutionResult("", 0, 0, 0)


def test_active_random_runtime_needs_branch_evidence(monkeypatch) -> None:
    from esolangs.runtime._execution import interpreter_module

    class RandomMachine:
        halted = False

        def __init__(self, rng):
            self.rng = rng

        def step(self):
            self.halted = self.rng.randbelow(2) == 1

        def snapshot(self):
            return ()

    def prepare(_source, options):
        return lambda _io: RandomMachine(options["rng"])

    api = _termination_language(random=True)
    runtime = api.catalog.languages[api.name].runtime
    monkeypatch.setattr(
        interpreter_module(api.name), runtime.machine_preparation, prepare
    )
    artifact = api.from_source("+.")
    vm = api.make_vm(artifact)
    initial = vm.snapshot()
    vm.step()
    assert vm.snapshot() == initial
    assert not vm.halted
    vm.step()
    assert vm.halted
    with pytest.raises(
        esolangs.InterpreterLimitError, match="requires branch enumeration"
    ) as caught:
        artifact.evaluate(
            [0], limits=esolangs.ExecutionLimits(max_steps=3), catalog=api.catalog
        )
    assert caught.value.observation == esolangs.ExecutionResult("", 0, 0, 0)


def test_evaluation_requires_unfilled_template_for_embedded_inputs() -> None:
    api = esolangs.Language(first(parameterized=True, answer_mode="output"))
    template = api.generate("01")
    filled = template.fill([1])
    assert api.read_answer(api.run(filled).unwrap().output) == "1"
    for target in (filled, api.prepare(filled)):
        with pytest.raises(esolangs.ArgumentError, match="pass the unfilled template"):
            target.evaluate([0])

    declaration = api.catalog.languages[api.name]
    schema = esolangs.DialectSchema(api.name, {"mode": (0, 1)}, {"mode": 0})
    refusal = esolangs.ArgumentError("retained dialect refused")
    calls = []

    def reject(**choices):
        calls.append(choices)
        raise refusal

    runtime = replace(declaration.runtime, dialect=reject, dialect_schema=schema)
    scoped = Catalog([replace(declaration, runtime=runtime)]).bind(api.name)
    tagged = replace(template, settings=esolangs.DialectSettings(schema, mode=0))
    for operation in (
        partial(scoped.instantiate, tagged),
        partial(tagged.evaluate, catalog=scoped.catalog),
    ):
        for row, message in (([2], "each be 0 or 1"), ([0, 1], "1 input")):
            with pytest.raises(esolangs.ArgumentError, match=message):
                operation(row)
            assert calls == []
        with pytest.raises(esolangs.ArgumentError) as caught:
            operation([1])
        assert caught.value is refusal
        assert calls == [{"mode": 0}]
        calls.clear()


@pytest.mark.medium
@pytest.mark.parametrize("streaming", [False, True])
def test_isolated_row_output_limit_resets_per_row(streaming) -> None:
    source = "+" * 48 + "."
    evaluate = _iter_evaluate if streaming else _evaluate
    assert (
        "".join(evaluate(REFERENCE, source, inputs=1, isolated=True, max_output=1))
        == "00"
    )


@pytest.mark.medium
def test_evaluation_output_overflow_retains_partial_output_and_row() -> None:
    with pytest.raises(esolangs.ExecutionCapError, match="output limit") as caught:
        _evaluate(REFERENCE, "+" * 48 + "..", inputs=1, isolated=True, max_output=1)
    assert caught.value.partial_output == "0"
    assert any("row 0" in note for note in caught.value.__notes__)
    assert any("answered (none)" in note for note in caught.value.__notes__)


@pytest.mark.medium
def test_termination_output_limit_is_not_a_divergence_verdict() -> None:
    """A program that prints hits the limit; a silent one still answers."""
    outcomes = set()
    for name in languages(answer_mode="termination"):
        source = esolangs.generate(name, "01")
        try:
            answer = _evaluate(name, source, inputs=1, isolated=True, max_output=0)
        except esolangs.ExecutionCapError as error:
            outcomes.add(str(error).split(":")[0])
        else:
            assert answer == "01"
            outcomes.add("answer")
            decisions = [
                source.evaluate([bit], limits=esolangs.ExecutionLimits(max_steps=1000))
                for bit in (0, 1)
            ]
            assert [result.answer for result in decisions] == ["0", "1"]
            assert {result.termination.halts for result in decisions} == {False, True}
            with pytest.raises(esolangs.ExecutionCapError) as stopped:
                source.evaluate([1], limits=esolangs.ExecutionLimits(max_steps=0))
            assert stopped.value.bound == "max_steps"
            assert stopped.value.observation is not None
    # Which termination languages print moves with the registry; each one
    # either answers or names the limit, never a divergence.
    assert "answer" in outcomes
    assert all(o == "answer" or "output limit" in o for o in outcomes), outcomes


@pytest.mark.parametrize("limit", [-1, True, 1.0])
def test_evaluation_rejects_invalid_output_limit_before_loading(
    limit, tmp_path
) -> None:
    with pytest.raises(esolangs.ArgumentError, match="max_output"):
        _evaluate(
            REFERENCE, tmp_path / "missing", inputs=1, isolated=True, max_output=limit
        )


def test_evaluation_output_limit_requires_isolation() -> None:
    with pytest.raises(esolangs.ArgumentError, match="isolated=True"):
        _evaluate(REFERENCE, "", inputs=1, max_output=1)


@pytest.mark.medium
@pytest.mark.parametrize("name", _kinds())
def test_streaming_executes_the_expected_table(name) -> None:
    table = probe_table(name)
    program = esolangs.generate(name, table)
    assert (
        "".join(_iter_evaluate(name, program, inputs=len(table).bit_length() - 1))
        == table
    )


def test_row_budget_refuses_before_loading() -> None:
    class Unreadable(StringIO):
        def read(self, *_args):
            pytest.fail("source must not load when the table exceeds its budget")

    with pytest.raises(esolangs.InterpreterLimitError, match="max_rows"):
        _evaluate(REFERENCE, Unreadable(), inputs=64)


@pytest.mark.parametrize("max_rows", [-1, True, 1.5])
def test_invalid_row_budgets(max_rows) -> None:
    with pytest.raises(esolangs.ArgumentError, match="max_rows"):
        _evaluate(REFERENCE, ",.", inputs=1, max_rows=max_rows)


def test_evaluation_rejects_width_mismatch_and_nonboolean_isolation() -> None:
    program = esolangs.generate(REFERENCE, "0110")
    with pytest.raises(esolangs.ArgumentError, match="has 2 inputs, but inputs=3"):
        _evaluate(REFERENCE, program, inputs=3)
    with pytest.raises(esolangs.ArgumentError, match="but inputs=3"):
        _evaluate(REFERENCE, replace(program, input_arity=10**5000), inputs=3)
    name = first(answer_mode="termination", boolean_generator=True)
    with pytest.raises(esolangs.ArgumentError, match="isolated must be"):
        _evaluate(name, esolangs.generate(name, "01"), inputs=1, isolated=1)


@pytest.mark.medium
def test_row_budget_can_be_raised_or_disabled() -> None:
    class Budget(int):
        def __lt__(self, other: object) -> bool:
            return True

    for limit in (2, Budget(2), None):
        assert _evaluate(REFERENCE, ",.", inputs=1, max_rows=limit) == "01"
    with pytest.raises(esolangs.InterpreterLimitError):
        _evaluate(REFERENCE, ",.", inputs=1, max_rows=1)


@pytest.mark.medium
@pytest.mark.parametrize("isolated", [False, True])
def test_total_deadline_interrupts_source_acquisition(isolated) -> None:
    release = threading.Event()
    finished = threading.Event()

    class Blocked(StringIO):
        def read(self, *_args):
            try:
                release.wait(2)
                return ",."
            finally:
                finished.set()

    try:
        with pytest.raises(esolangs.ExecutionTimeoutError):
            _evaluate(
                REFERENCE, Blocked(), inputs=1, isolated=isolated, total_timeout=0.05
            )
    finally:
        release.set()
        assert finished.wait(2)


@pytest.mark.medium
def test_deadline_includes_iterator_pauses(monkeypatch) -> None:
    prepare = evaluator.prepare_program
    preparations = []

    def count_preparation(*args, **kwargs):
        preparations.append(args[1])
        return prepare(*args, **kwargs)

    monkeypatch.setattr(evaluator, "prepare_program", count_preparation)
    assert _evaluate(REFERENCE, ",.", inputs=1) == "01"
    assert len(preparations) == 1
    clock = [0.0]
    monkeypatch.setattr(evaluator, "monotonic", lambda: clock[0])
    answers = _iter_evaluate(REFERENCE, ",.", inputs=1, total_timeout=5)
    assert next(answers) == "0"
    clock[0] = 6
    with pytest.raises(
        esolangs.ExecutionTimeoutError, match="total deadline"
    ) as caught:
        next(answers)
    assert "row 1 of 2" in " ".join(caught.value.__notes__)


@pytest.mark.medium
def test_deadline_clamps_each_row_and_expires_after_work(monkeypatch) -> None:
    clock = [0.0]
    bounds = []
    monkeypatch.setattr(evaluator, "monotonic", lambda: clock[0])

    def run(_name, _source, stdin, timeout, **_options):
        bounds.append(timeout)
        clock[0] += 3
        return esolangs.ExecutionResult(stdin, None, None, None)

    monkeypatch.setattr("tests.support.execution.run_observed", run)
    with pytest.raises(esolangs.ExecutionTimeoutError):
        _evaluate(REFERENCE, ",.", inputs=1, timeout=None, total_timeout=5)
    assert bounds == [5, 2]


@pytest.mark.medium
@pytest.mark.parametrize("isolated", [False, True])
def test_total_deadline_bounds_a_growing_machine(isolated) -> None:
    with pytest.raises(esolangs.ExecutionTimeoutError):
        _evaluate(
            REFERENCE,
            "+[>+]",
            inputs=1,
            timeout=None,
            total_timeout=0.1,
            isolated=isolated,
        )


@pytest.mark.medium
@pytest.mark.parametrize("isolated", [False, True])
def test_loading_errors_keep_their_public_type_under_a_deadline(isolated) -> None:
    with pytest.raises(esolangs.ProgramError):
        _evaluate(REFERENCE, b"\xff", inputs=1, isolated=isolated, total_timeout=5)


@pytest.mark.parametrize("budget", [0, True, float("inf")])
def test_invalid_total_deadlines(budget) -> None:
    with pytest.raises(esolangs.ArgumentError):
        _evaluate(REFERENCE, ",.", inputs=1, total_timeout=budget)


def test_isolated_evaluation_requires_at_least_one_finite_budget() -> None:
    with pytest.raises(esolangs.ArgumentError, match="finite timeout"):
        _evaluate(REFERENCE, ",.", inputs=1, timeout=None, isolated=True)


@pytest.mark.parametrize("mode", ["output", "termination"])
@pytest.mark.parametrize(
    "error_type", [esolangs.HaltError, esolangs.ExecutionTimeoutError]
)
def test_execution_failure_never_becomes_an_answer(
    monkeypatch, mode, error_type
) -> None:
    name = first(boolean_generator=True, answer_mode=mode)
    program = esolangs.generate(name, "01")
    error = error_type("contract failure control")

    def fail(*_args, **_kwargs):
        raise error

    monkeypatch.setattr(esolangs, "run", fail)
    monkeypatch.setattr("tests.support.execution.run_observed", fail)
    monkeypatch.setattr("esolangs.runtime._termination._halt_or_cycle_result", fail)
    with pytest.raises(error_type) as caught:
        _evaluate(name, program, inputs=1)
    assert caught.value is error
