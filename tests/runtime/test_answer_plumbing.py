"""The plumbing between a truth table and the answer bit a program prints."""

from __future__ import annotations

import pathlib
from importlib.resources import files

import pytest

import esolangs
import esolangs.debugger as debugger_api
from esolangs import serialization
from tests.support.evaluation import _evaluate
from tests.support.execution import run_observed
from tests.support.generator_support import evaluate_generated, probe_table
from tests.support.pick import first, languages
from tests.support.reference import REFERENCE

ROOT = pathlib.Path(__file__).parents[2]


README = (ROOT / "README.md").read_text()


USAGE_DOC = ROOT / "docs" / "usage.md"


#: The bit vector ``docs/usage.md``'s stdin table is rendered for; it has to
#: match the generator's ``_SAMPLE_BITS`` or the table cannot be compared.
_SAMPLE_BITS = [1, 0, 1]

#: Two template languages, for a template's checks and a foreign one.
TEMPLATED, OTHER_TEMPLATED = languages(parameterized=True)[-2:]


class TestTheProseMatchesTheData:
    """Three documents named the shapes; one of the four names was wrong."""

    def test_the_reference_table_is_the_encoders_own_output(self) -> None:
        """The positive half, as data: every cell is what ``encode_inputs`` returns."""
        table = USAGE_DOC.read_text().split("<!-- INPUT-SHAPES:START -->")[1]
        rows = {}
        for line in table.splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) == 4 and cells[0] in esolangs.list_languages():
                rows[cells[0]] = (cells[1], cells[3])

        expected = {}
        for name in esolangs.list_languages():
            record = esolangs.describe(name)
            if not record.reads_input:
                continue
            shape = record.input_shape
            alphabet = tuple(record.input_encoding)
            if shape == "char_stream" and alphabet == ("0", "1"):
                continue
            stdin = esolangs.encode_inputs(name, _SAMPLE_BITS)
            expected[name] = (f"`{shape}`", f"`{stdin!r}`")

        assert rows == expected


class TestATemplateKnowsWhoseItIs:
    """Filling one as the wrong language ran, and answered a different row."""

    def test_a_foreign_template_is_refused(self) -> None:
        """A mismatched setter silently answered 0."""
        template = esolangs.generate(TEMPLATED, "0110")
        with pytest.raises(esolangs.TemplateError, match="belongs to"):
            esolangs.Language(OTHER_TEMPLATED).instantiate(template, [0, 1])

    def test_the_name_is_resolved_before_it_is_compared(self) -> None:
        """A case variant is the same language, not a mismatch."""
        template = esolangs.generate(TEMPLATED.lower(), "0110")
        assert esolangs.Language(TEMPLATED.upper()).instantiate(template, [0, 1])


class TestATemplateCarriesItsSetters:
    def test_unequal_widths_are_refused(self) -> None:
        with pytest.raises(ValueError, match="differ in width"):
            esolangs.TemplateArtifact(
                "$",
                TEMPLATED,
                esolangs.TemplateBindings(setters=[("x", "xx")]),
                spans=((0, 1),),
            )

    def test_runs_that_do_not_fit_the_setters_are_refused(self) -> None:
        with pytest.raises(ValueError, match="invalid template span"):
            esolangs.TemplateArtifact(
                "a$b$$",
                TEMPLATED,
                esolangs.TemplateBindings(setters=[("aa", "bb"), ("c", "d")]),
                spans=((1, 2), (3, 4)),
            )
        with pytest.raises(ValueError, match="unbound placeholder"):
            esolangs.TemplateArtifact(
                "a$$b$",
                TEMPLATED,
                esolangs.TemplateBindings(setters=[("aa", "bb")]),
                spans=((1, 3),),
            )
        with pytest.raises(ValueError, match="one span per input"):
            esolangs.TemplateArtifact(
                "a$$b",
                TEMPLATED,
                esolangs.TemplateBindings(setters=[("aa", "bb"), ("c", "d")]),
                spans=((1, 3),),
            )

    def test_a_fill_with_the_wrong_number_of_bits_is_refused(self) -> None:
        from esolangs._bindings import fill_runs

        with pytest.raises(ValueError, match="expected 2 bits"):
            fill_runs("$$", "$", (("a", "b"), ("c", "d")), [1])

    def test_standalone_bindings_validate_source_and_spans(self) -> None:
        bindings = esolangs.TemplateBindings(setters=(("+", "-"),))
        assert bindings.fill("a$b", [1], spans=[(1, 2)]) == "a-b"
        with pytest.raises(TypeError, match="spans"):
            bindings.fill("a$b", [1])
        for source, spans in (("a$b", None), ("abc", ((1, 2),)), ("a$b", ())):
            with pytest.raises(esolangs.TemplateError):
                bindings.fill(source, [1], spans=spans)

    def test_template_freezes_text_and_tuple_subclasses(self) -> None:
        class Text(str):
            __hash__ = None

            def __str__(self):
                return "other"

            def __len__(self):
                return 2

        class Span(tuple):
            __hash__ = None

            def __iter__(self):
                return iter((1, 2))

        bindings = esolangs.TemplateBindings(
            char=Text("$"), setters=((Text("+"), Text("-")),)
        )
        spans = (Span((0, 1)),)
        template = esolangs.TemplateArtifact(
            Text("$"), TEMPLATED, bindings, spans=spans
        )
        plain = esolangs.TemplateArtifact(
            "$",
            TEMPLATED,
            esolangs.TemplateBindings(setters=(("+", "-"),)),
            spans=((0, 1),),
        )
        assert template == plain
        assert hash(template) == hash(plain)
        assert template.fill([1]).source == "-"
        assert bindings.fill(Text("$"), [0], spans=spans) == "+"
        with pytest.raises(esolangs.TemplateError, match="differ in width"):
            esolangs.TemplateBindings(setters=((Text("ab"), Text("c")),))

    def test_a_zero_width_setter_has_an_empty_run(self) -> None:
        """An input spelled as nothing on both branches fills to nothing."""
        from esolangs._bindings import fill_runs, runs

        pairs = (("", ""), ("xx", "yy"), ("", ""))
        assert runs("a$$b", "$", pairs) == [(0, 0), (1, 3), (3, 3)]
        assert fill_runs("a$$b", "$", pairs, [1, 0, 1]) == "axxb"
        assert fill_runs("a$$b", "$", pairs, [0, 1, 0]) == "ayyb"

    def test_adjacent_inputs_need_no_separator(self) -> None:
        template = esolangs.TemplateArtifact(
            "a$$$b",
            TEMPLATED,
            esolangs.TemplateBindings(setters=[("xx", "yy"), ("p", "q")]),
            spans=((1, 3), (3, 4)),
        )
        assert template.fill([1, 0]).source == "ayypb"
        assert template.fill([0, 1]).source == "axxqb"

    def test_portable_templates_retain_their_setters(self) -> None:
        for name in languages(parameterized=True):
            template = esolangs.generate(name, "0011")
            restored = serialization.from_json(
                name, serialization.to_json(name, template)
            )
            assert esolangs.Language(name).instantiate(restored, [1, 0]) == (
                esolangs.Language(name).instantiate(template, [1, 0])
            ), name
            assert _evaluate(name, restored, inputs=2) == "0011"
            with pytest.raises(esolangs.TemplateError, match="TemplateArtifact"):
                esolangs.Language(name).instantiate(restored.source, [1, 0])
            with pytest.raises(esolangs.TemplateError, match="is not the template"):
                esolangs.Language(name).instantiate(
                    restored, [1, 0], truth_table="0001"
                )

    def test_the_setters_survive_a_width_and_a_pickle(self) -> None:
        import pickle

        template = esolangs.generate(TEMPLATED, "0110", width=20)
        assert template.bindings == esolangs.generate(TEMPLATED, "0110").bindings
        copied = pickle.loads(pickle.dumps(template))
        assert copied.bindings == template.bindings
        assert copied.source == template.source


class TestAProgramKnowsWhoseItIs:
    def test_a_foreign_program_is_refused_by_run(self) -> None:
        program = esolangs.generate(REFERENCE, "0110")
        with pytest.raises(esolangs.ProgramError, match="generated for brainfuck"):
            esolangs.run(TEMPLATED, program).unwrap()

    def test_a_foreign_program_is_refused_by_make_vm(self) -> None:
        program = esolangs.generate(REFERENCE, "0110")
        with pytest.raises(esolangs.ProgramError, match="generated for brainfuck"):
            debugger_api.make_vm(TEMPLATED, program, stdin="")

    def test_a_filled_template_carries_its_language(self) -> None:
        template = esolangs.generate(TEMPLATED, "0110")
        program = esolangs.Language(TEMPLATED).instantiate(template, [0, 1])
        assert getattr(program, "language", None) == TEMPLATED
        with pytest.raises(esolangs.ProgramError, match=f"generated for {TEMPLATED}"):
            esolangs.run(REFERENCE, program).unwrap()

    def test_the_name_is_resolved_before_it_is_compared(self) -> None:
        program = esolangs.generate("BRAINFUCK", "0110")
        assert (
            esolangs.run(
                REFERENCE, program, stdin=esolangs.encode_inputs(REFERENCE, [0, 1])
            )
            .unwrap()
            .output
        )

    def test_a_plain_string_is_accepted_unchecked(self) -> None:
        program = esolangs.generate(REFERENCE, "0110").source
        assert getattr(program, "language", None) is None
        assert (
            esolangs.run(
                REFERENCE, program, stdin=esolangs.encode_inputs(REFERENCE, [0, 1])
            )
            .unwrap()
            .output
        )

    def test_a_width_keeps_the_tag(self) -> None:
        program = esolangs.generate(REFERENCE, "0110", width=20)
        assert getattr(program, "language", None) == REFERENCE


class TestExamplePathsWorkFromAnywhere:
    """The recipe this package advertises worked from one directory."""

    def test_they_are_package_relative(self) -> None:
        """Absolute paths froze the install location into ``describe()``."""
        for name in esolangs.list_languages():
            for example in esolangs.describe(name).examples:
                assert example.startswith(f"languages/{esolangs.describe(name).id}/"), (
                    name,
                    example,
                )

    def test_the_advertised_recipe_runs_from_another_directory(
        self, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The advertised package resource executes after changing directory."""
        example = files("esolangs") / esolangs.describe(REFERENCE).examples[0]
        monkeypatch.chdir(tmp_path)
        assert run_observed(REFERENCE, example, stdin="1\n0\n", timeout=20).output


class TestWhatHappensWhenAProgramIsUnderfed:
    """``run`` promised an exception for every language.  Most give it."""

    TABLE = "10010110"  # n = 3
    #: More than one: on XOR alone Piet's and Fish's underfed output was
    #: unreadable, so they passed undeclared; ``10000000`` fed ``01`` reads 1.
    PROBES = (("10010110", (1, 0)), ("10000000", (0, 1)))

    def _underfed(
        self, name: str, probe: tuple[str, tuple[int, ...]] = (TABLE, (1, 0))
    ) -> tuple[str, int]:
        """Return ``(outcome, reads past the end)`` for ``name`` fed a bit short.

        The outcome is ``raised`` (InputExhaustedError), ``answered``,
        ``unreadable`` (a halt with no answer), or the name of the other
        error the run ended on.  Every error carries the run's input
        counters, so the reads past the end are known whatever happened.
        """
        table = probe_table(name, probe[0])
        program = esolangs.generate(name, table)
        n = len(table).bit_length() - 1
        short = esolangs.encode_inputs(name, list(probe[1][: n - 1])) if n > 1 else ""
        failure: esolangs.EsolangError | None = None
        try:
            # 3 s, not 10: the slowest probe that halts takes 0.47 s (Malbolge).
            # Globe reads EOF as a value and loops, which cost 2 x 10 s; its
            # timeout still reports the reads past the end.
            result = run_observed(name, program, stdin=short, timeout=3)
        except esolangs.EsolangError as error:
            failure = error
            observed = error.observation
        else:
            observed = result
        assert observed is not None, f"{name}: {failure!r} carries no input counters"
        past_end = observed.input_past_end
        assert past_end is not None, f"{name}: the run did not count its reads"
        if isinstance(failure, esolangs.InputExhaustedError):
            return "raised", past_end
        if failure is not None:
            return type(failure).__name__, past_end
        if esolangs.describe(name).answer_mode == "termination":
            # A halt is the answer, with no output to read: Unary's EOF zero
            # passed as "unreadable" while it answered another row.
            return "answered", past_end
        try:
            esolangs.read_answer(name, observed.output)
        except esolangs.EsolangError:
            return "unreadable", past_end
        return "answered", past_end

    @staticmethod
    def _disagrees(outcome: str, past_end: int, *, declared: bool) -> str | None:
        """Why one underfed run contradicts the flag, or None.

        A run that read past the end tested the flag.  A declared language
        took a value there, whatever the program then did with it.  An
        undeclared one raised, or its one read past the end took nothing
        (it ended the run, or did nothing and the run went on) and no
        answer came: a second read past the end, or an answer, means the
        end gave it something.  A run that never read past the end took its
        input whole (Smallfuck's tape, Sonata's string), so the missing bit
        is a value exactly when it still answers.
        """
        if past_end:
            if declared:
                return (
                    "declares eof_is_a_value but raised"
                    if outcome == "raised"
                    else None
                )
            if outcome == "raised" or (past_end == 1 and outcome != "answered"):
                return None
            return (
                f"does not declare eof_is_a_value but read past the end "
                f"{past_end} times and {outcome}"
            )
        if declared != (outcome == "answered"):
            return f"eof_is_a_value is {declared} but, reading no EOF, it {outcome}"
        return None

    @pytest.mark.medium
    def test_only_the_declared_languages_answer_an_underfed_program(self) -> None:
        """The census, as a sweep: the flag and the behaviour must agree."""
        mismatched = []
        checked = 0
        for name in esolangs.list_languages():
            facts = esolangs.describe(name)
            if not facts.boolean_generator:
                continue
            if facts.parameterized:
                continue  # no stdin to underfeed
            if facts.input_shape == "char_stream_cyclic":
                # Underfeeding a one-line language gives it a *shorter
                # string*, not a read past an end, so there is no EOF to
                # declare and nothing that could detect it.  Exempted by
                # its shape rather than by its name.
                continue
            if facts.input_shape == "row_digits":
                # The row is one integer: ``1 0`` encodes as ``110``, a whole
                # token, so the read never reaches EOF.
                continue
            declared = bool(facts.eof_is_a_value)
            for probe in self.PROBES:
                outcome, past_end = self._underfed(name, probe)
                checked += 1
                why = self._disagrees(outcome, past_end, declared=declared)
                if why is not None:
                    mismatched.append(f"{name} ({probe[0]}): {why}")
        assert not mismatched, "\n".join(mismatched)
        # Every generator reading stdin is in the census (94 runs on 2027-01-01).
        assert checked > 80

    def test_a_disagreement_is_named_both_ways(self) -> None:
        """The rule itself, on each kind of run it judges."""
        agree = self._disagrees
        assert agree("answered", 1, declared=True) is None
        assert (
            agree("HaltError", 1, declared=True) is None
        )  # took the value, then halted
        assert agree("raised", 1, declared=True) is not None
        assert agree("raised", 1, declared=False) is None
        assert agree("unreadable", 1, declared=False) is None  # the read ended the run
        assert agree("answered", 1, declared=False) is not None
        assert (
            agree("unreadable", 7, declared=False) is not None
        )  # read on past the end
        assert agree("HaltError", 1, declared=False) is None  # the read did nothing
        assert agree("ExecutionTimeoutError", 9, declared=False) is not None
        assert agree("answered", 0, declared=True) is None
        assert agree("unreadable", 0, declared=True) is not None
        assert agree("unreadable", 0, declared=False) is None
        assert agree("answered", 0, declared=False) is not None

    def test_the_trait_is_reported_by_describe(self) -> None:
        """A caller must be able to learn this without underfeeding one."""
        assert languages(eof_is_a_value=True)
        assert languages(eof_is_a_value=False)


class TestInstantiateCanCheckProvenance:
    """Explicit bindings still permit an optional truth-table check."""

    def test_a_hand_written_template_is_refused_given_the_table(self) -> None:
        """`"hello $$"` filled to `'hello [<'` and ran to nothing."""
        original = esolangs.generate(TEMPLATED, "01")
        bindings = original.bindings
        source = "hello " + bindings.char * sum(
            len(zero) for zero, _ in bindings.setters
        )
        handwritten = esolangs.TemplateArtifact(
            source, TEMPLATED, bindings, spans=((len("hello "), len(source)),)
        )
        with pytest.raises(esolangs.TemplateError, match="is not the template"):
            esolangs.Language(TEMPLATED).instantiate(handwritten, [1], truth_table="01")
        forged = esolangs.TemplateArtifact(
            original.source,
            TEMPLATED,
            esolangs.TemplateBindings(
                char=bindings.char,
                setters=tuple((one, zero) for zero, one in bindings.setters),
            ),
            spans=original.spans,
        )
        with pytest.raises(esolangs.TemplateError, match="is not the template"):
            esolangs.Language(TEMPLATED).instantiate(forged, [1], truth_table="01")


class TestSnapshotSaysItIsOpaque:
    """Its positions are not a schema and cannot be."""

    def test_the_docstring_says_so(self) -> None:
        """A reader asked what the fields were; there are no fields."""
        from esolangs.runtime._vm_protocol import _StepMachine

        doc = _StepMachine.snapshot.__doc__
        assert doc is not None
        assert "Opaque" in doc


class TestTheApiNameListsCannotDriftAgain:
    """Three rounds running, a reader found a public name in neither list."""

    @staticmethod
    def _public_callables() -> set[str]:
        """The exported names that are functions a caller would call."""
        import inspect

        return {
            name
            for name in esolangs.__all__
            if inspect.isfunction(getattr(esolangs, name))
        }

    def test_the_api_reference_lists_every_public_name(self) -> None:
        """All of ``__all__``, as a list: it once held only the functions."""
        listed = USAGE_DOC.read_text().split("<!-- PUBLIC-API:START -->", 1)[1]
        listed = listed.split("<!-- PUBLIC-API:END -->", 1)[0]
        entries = {
            line.split("`")[1].removeprefix("esolangs.").split("(")[0]
            for line in listed.splitlines()
            if line.startswith("- `esolangs.")
        }
        assert entries == set(esolangs.__all__)

    def test_the_module_docstring_names_every_public_function(self) -> None:
        """Same for the thing ``help(esolangs)`` shows first."""
        doc = esolangs.__doc__ or ""
        missing = sorted(n for n in self._public_callables() if n not in doc)
        assert not missing, f"esolangs.__doc__ omits: {missing}"


class TestTheDebuggerMirrorsSnapshot:
    """Reaching through ``.vm`` is what the mirrors exist to avoid."""

    def test_it_matches_the_wrapped_machine(self) -> None:
        """And is the thing a caller most wants: a repeated state."""
        program = esolangs.generate(REFERENCE, "0110")
        stdin = esolangs.encode_inputs(REFERENCE, [0, 1], truth_table="0110")
        debugger = debugger_api.make_debugger(REFERENCE, program, stdin=stdin)
        assert debugger.snapshot() == debugger.vm.snapshot()
        before = debugger.snapshot()
        debugger.step()
        assert debugger.snapshot() != before


class TestWidthEffects:
    def test_all_three_effects_are_represented(self) -> None:
        """A guard over a field with one value in practice guards nothing."""
        counts: dict[str, int] = {}
        for name in esolangs.list_languages():
            effect = str(esolangs.describe(name).width_effect)
            counts[effect] = counts.get(effect, 0) + 1
        assert set(counts) == {"none", "wrap", "layout"}
        assert min(counts.values()) > 1, counts
        assert sum(counts.values()) == len(esolangs.list_languages())


class TestEvaluateTakesAWidth:
    """Checking a wrapped program meant reimplementing the loop."""

    @pytest.mark.parametrize("effect", ["wrap", "layout", "none"])
    def test_it_works_for_each_width_effect(self, effect: str) -> None:
        """Width effects remain explicit for text and raster generators."""
        name = first(boolean_generator=True, width_effect=effect)
        assert evaluate_generated(name, "0110", timeout=30, width=25) == "0110"

    def test_a_template_language_gets_the_width_too(self) -> None:
        """``evaluate`` applies the width once, and the rows still answer."""
        assert evaluate_generated(TEMPLATED, "0110", timeout=30, width=40) == "0110"

    def test_the_width_actually_reaches_the_program(self) -> None:
        """Otherwise this would pass with the argument thrown away."""
        wide = esolangs.generate(REFERENCE, "10010110")
        narrow = esolangs.generate(REFERENCE, "10010110", width=30)
        assert "\n" not in wide.source  # the unwrapped default is one line
        assert "\n" in narrow.source
        assert max(len(line) for line in narrow.source.splitlines()) <= 30
        assert evaluate_generated(REFERENCE, "10010110", width=30) == "10010110"
