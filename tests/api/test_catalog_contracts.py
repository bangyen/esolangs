"""Shared listing and specification contracts."""

import copy
import json
import random
import re
from dataclasses import replace
from pathlib import Path
from unicodedata import normalize

import pytest

import esolangs
import esolangs.registry
from esolangs.registry import (
    LANGUAGES,
    example_stems,
    render_template,
    template_char,
    template_setters,
    wiki_url,
)
from esolangs.runtime._execution import interpreter_module
from esolangs.runtime.memory import parse_integer
from esolangs.vm import machine_traits
from tests.support.answer_pairs import answer_tokens, pair_problems
from tests.support.cli_support import call_main
from tests.support.pick import first
from tests.support.reference import REFERENCE


class _PretendsToBe:
    def __init__(self, kind: type) -> None:
        self.kind = kind

    @property
    def __class__(self) -> type:
        return self.kind


def test_catalog_aliases_use_the_same_normalization_as_lookup() -> None:
    original = LANGUAGES[REFERENCE]
    scoped = esolangs.registry.Catalog([replace(original, aliases=("  scoped-bf  ",))])
    assert scoped.resolve("SCOPED-BF") == REFERENCE
    other = replace(original, name="other", id="other", aliases=("scoped-bf",))
    with pytest.raises(esolangs.ArgumentError, match="one owner"):
        scoped.with_language(other)
    for alias in (None, " ", _PretendsToBe(str)):
        with pytest.raises(esolangs.ArgumentError, match="nonblank strings"):
            esolangs.registry.Catalog([replace(original, aliases=(alias,))])


def test_only_alias_changes_keep_examples_and_proof_bounds() -> None:
    original = LANGUAGES[REFERENCE]
    expected = esolangs.describe(REFERENCE)
    assert expected.examples
    assert expected.generator_scaling
    alias = "Scoped Reference"
    aliased = replace(original, aliases=(alias,))
    scoped = esolangs.registry.Catalog([aliased]).bind(alias)
    assert scoped.describe() == expected

    no_backend = esolangs.registry.Catalog([replace(aliased, backend=None)]).bind(alias)
    facts = no_backend.describe()
    assert facts.examples == ()
    assert facts.generator_scaling is None


def test_custom_emitter_does_not_inherit_shipped_evidence() -> None:
    class Emitter:
        __hash__ = None

        def __eq__(self, other):
            raise AssertionError("compared the custom emitter")

        def __call__(self, _request):
            return "+."

    original = LANGUAGES[REFERENCE]
    backend = replace(original.backend, entrypoint=Emitter())
    scoped = esolangs.registry.Catalog([replace(original, backend=backend)]).bind(
        REFERENCE
    )
    facts = scoped.describe()
    assert facts.examples == ()
    assert facts.generator_scaling is None
    artifact = scoped.generate("01")
    assert scoped.run(artifact, stdin="1").unwrap().output == "\x01"


def test_catalog_identifiers_cannot_be_shadowed_by_aliases() -> None:
    original = LANGUAGES[REFERENCE]
    owner = replace(original, name="Private owner", id="private_owner")
    other = replace(original, name="Another", id="another", aliases=("PRIVATE_OWNER",))
    scoped = esolangs.registry.Catalog([owner])
    assert scoped.resolve("private_owner") == owner.name
    with pytest.raises(esolangs.ArgumentError, match="one owner"):
        scoped.with_language(other)


def test_catalog_freezes_declaration_spellings_before_indexing() -> None:
    class WrappedText(str):
        __hash__ = None

        def strip(self, _chars=None):
            raise AssertionError("declaration called the string wrapper")

    class WrappedAliases(tuple):
        def __iter__(self):
            raise AssertionError("declaration called the alias tuple wrapper")

    original = LANGUAGES[REFERENCE]
    record = replace(
        original,
        name=WrappedText("Private interpreter"),
        id=WrappedText("private_interpreter"),
        aliases=WrappedAliases((WrappedText("PRIVATE-ALIAS"),)),
    )
    for scoped in (
        esolangs.registry.Catalog([record]),
        esolangs.registry.Catalog([]).with_language(record),
    ):
        assert scoped.resolve("private_interpreter") == "Private interpreter"
        assert scoped.bind("private-alias").run("+.").unwrap().output == "\x01"


def test_machine_traits_return_an_independent_snapshot() -> None:
    catalog = esolangs.registry.Catalog([LANGUAGES[REFERENCE]])
    api = catalog.bind(REFERENCE)
    vm = api.make_vm("+")
    snapshot = machine_traits(api.name, catalog=catalog)
    snapshot["self_halts"] = not vm.self_halts
    assert machine_traits(api.name, catalog=catalog)["self_halts"] == vm.self_halts
    assert api.describe().self_halts == vm.self_halts


def test_metadata_validates_inputs_without_hashing_them() -> None:
    class WrappedName(str):
        __hash__ = None

    class UnhashableCatalog(esolangs.registry.Catalog):
        __hash__ = None

    catalog = UnhashableCatalog([LANGUAGES[REFERENCE]])
    name = WrappedName(REFERENCE)
    api = catalog.bind(name)
    assert (
        machine_traits(name, catalog=catalog)["self_halts"] == api.describe().self_halts
    )
    assert example_stems(catalog=catalog)[LANGUAGES[REFERENCE].id]
    with pytest.raises(esolangs.ArgumentError, match="catalog must be a Catalog"):
        example_stems(catalog=[])


def test_template_metadata_uses_the_backing_identifier() -> None:
    class WrappedIdentifier(str):
        __hash__ = None

        def __format__(self, _specifier):
            raise AssertionError("formatted the identifier wrapper")

    identifier = WrappedIdentifier(LANGUAGES[REFERENCE].id)
    assert template_char(identifier) is None
    with pytest.raises(esolangs.TemplateError, match="reads its inputs"):
        render_template(identifier, "", 1)
    with pytest.raises(esolangs.TemplateError, match="unknown language"):
        template_setters(identifier, "", 1)
    for bad in ([], _PretendsToBe(str)):
        with pytest.raises(esolangs.ArgumentError, match="identifier must be a string"):
            template_char(bad)


def test_bad_declaration_fields_raise_public_errors() -> None:
    declaration = LANGUAGES[REFERENCE]
    for bad in (42, _PretendsToBe(str)):
        with pytest.raises(esolangs.ArgumentError, match="nonblank strings"):
            replace(declaration, name=bad, id="")
    with pytest.raises(esolangs.ArgumentError, match="identifiers must be nonempty"):
        replace(declaration, id=_PretendsToBe(str))
    with pytest.raises(esolangs.ArgumentError, match="aliases must be immutable"):
        replace(declaration, aliases=_PretendsToBe(tuple))

    runtime = declaration.runtime
    for bad in (object(), _PretendsToBe(type(runtime))):
        with pytest.raises(
            esolangs.ArgumentError, match="runtime must be a RuntimeSpec"
        ):
            replace(declaration, runtime=bad)

    for bad in (object(), _PretendsToBe(type(runtime.capabilities))):
        with pytest.raises(TypeError, match="capabilities must be declared"):
            replace(declaration, runtime=replace(runtime, capabilities=bad))

    for bad in (object(), _PretendsToBe(type(declaration.contract))):
        with pytest.raises(
            esolangs.ArgumentError, match="contract must be a BooleanContract"
        ):
            replace(declaration, contract=bad)

    catalog = esolangs.registry.Catalog([])
    for bad in (object(), _PretendsToBe(esolangs.registry.LanguageDeclaration)):
        with pytest.raises(esolangs.ArgumentError, match="LanguageDeclaration records"):
            esolangs.registry.Catalog([bad])
        with pytest.raises(esolangs.ArgumentError, match="LanguageDeclaration records"):
            catalog.with_language(bad)


@pytest.mark.parametrize("identifier", ["", "private_interpreter"])
def test_catalog_rejects_names_that_cannot_form_a_utf8_url(identifier: str) -> None:
    with pytest.raises(esolangs.ArgumentError, match=r"language names.*UTF-8"):
        replace(LANGUAGES[REFERENCE], name="Private\ud800", id=identifier)


def test_unicode_catalog_name_round_trips_and_forms_a_wiki_url() -> None:
    record = replace(LANGUAGES[REFERENCE], name="Private \N{SNAKE}", id="")
    api = esolangs.registry.Catalog([record]).bind(record.id)
    assert api.describe().wiki_url.endswith("/Private_%F0%9F%90%8D")
    program = api.generate("01")
    restored = api.from_json(api.to_json(program))
    assert restored == program
    assert [restored.evaluate([bit], catalog=api.catalog).answer for bit in (0, 1)] == [
        "0",
        "1",
    ]

    original = LANGUAGES[REFERENCE]
    alias = "Maître"
    renamed_alias = normalize("NFD", alias.upper())
    for name in ("Café noir", "Cafe\u0301 noir", "Άλφα", "≠"):
        alternate = normalize("NFD", name)
        if alternate == name:
            alternate = normalize("NFC", name)
        declaration = replace(
            original, name=name, id="private_script", aliases=(alias,)
        )
        catalog = esolangs.registry.Catalog([declaration])
        assert catalog.resolve(name) == name
        scoped = catalog.bind(alternate.upper())
        assert catalog.resolve(renamed_alias) == scoped.name == name
        with pytest.raises(esolangs.ArgumentError, match="one owner"):
            catalog.with_language(
                replace(declaration, name=alternate, id="other", aliases=())
            )
        stable = scoped.generate("01", settings=scoped.settings())
        attached = replace(stable, language=alternate)
        assert stable == attached
        document = json.loads(scoped.to_json(stable))
        assert document["language"] == name
        document["language"] = alternate
        restored = scoped.from_json(json.dumps(document))
        assert restored == stable
        assert (
            "".join(
                restored.evaluate([b], catalog=scoped.catalog).answer for b in (0, 1)
            )
            == "01"
        )
        if " " in name:
            lexical = alternate.replace(" ", "-")
            assert (
                scoped.from_json(json.dumps(document | {"language": lexical})) == stable
            )
        for foreign in (renamed_alias, alternate + "+"):
            with pytest.raises(esolangs.ProgramError, match="program language must be"):
                scoped.from_json(json.dumps(document | {"language": foreign}))
        if name == "Άλφα":
            with pytest.raises(esolangs.UnknownLanguageError):
                catalog.resolve(alternate + "\u0323")


def test_wiki_urls_use_utf8_backing_text() -> None:
    class WrappedName(str):
        def replace(self, *_args):
            raise AssertionError("called the language name wrapper")

    assert wiki_url(WrappedName("Private \N{SNAKE}")).endswith("/Private_%F0%9F%90%8D")
    with pytest.raises(esolangs.ArgumentError, match="names must be valid UTF-8"):
        wiki_url("Private\ud800")
    with pytest.raises(esolangs.ArgumentError, match="name must be a string"):
        wiki_url(_PretendsToBe(str))


def test_boolean_text_arguments_use_string_storage() -> None:
    class WrappedText(str):
        __hash__ = None

        def __iter__(self):
            raise AssertionError("truth table subclass was iterated")

        def strip(self, _chars=None):
            raise AssertionError("string subclass was stripped")

    api = esolangs.Language(REFERENCE)
    bound = api.catalog.bind(WrappedText(REFERENCE))
    assert type(bound.name) is str
    fake = _PretendsToBe(str)
    with pytest.raises(esolangs.ArgumentError, match="name must be a string"):
        esolangs.Language(fake)
    with pytest.raises(esolangs.TruthTableError, match="truth table must be a string"):
        bound.generate(fake)
    with pytest.raises(esolangs.TruthTableError, match="truth table must be a string"):
        bound.encode_inputs([1], truth_table=fake)
    with pytest.raises(esolangs.ArgumentError, match="output must be a string"):
        bound.read_answer(fake)
    table = WrappedText("01")
    assert bound.encode_inputs([1], truth_table=table) == "1"
    assert bound.read_answer(WrappedText("1\n")) == "1"
    for balance in (False, True):
        program = bound.generate(table, balance=balance)
        assert program == api.generate("01", balance=balance)
        for bit in (0, 1):
            assert program.evaluate([bit], catalog=bound.catalog).answer == str(bit)


@pytest.mark.parametrize("sequence_type", [list, tuple])
def test_boolean_rows_use_the_sequence_contents(sequence_type: type) -> None:
    class WrappedRow(sequence_type):
        def __iter__(self):
            return iter((1,))

        def __len__(self):
            return 1

    api = esolangs.Language(REFERENCE)
    row = WrappedRow([0])
    assert api.encode_inputs(row) == "0"
    assert api.generate("01").evaluate(row, catalog=api.catalog).answer == "0"
    with pytest.raises(esolangs.ArgumentError, match="must not be empty"):
        api.encode_inputs(WrappedRow())


def test_boolean_adapters_use_stdin_contract_without_a_generator() -> None:
    original = LANGUAGES[REFERENCE]
    api = esolangs.registry.Catalog([replace(original, backend=None)]).bind(REFERENCE)
    facts = api.describe()
    assert not facts.boolean_generator
    assert facts.reads_input
    assert (facts.input_shape, facts.input_encoding) == ("char_stream", ("0", "1"))
    with pytest.raises(esolangs.ArgumentError, match="no boolean generator"):
        api.generate("01")
    program = api.from_source(",.")
    assert api.encode_inputs([1]) == "1"
    assert program.evaluate([1], catalog=api.catalog).answer == "1"


def test_read_answer_uses_the_first_group_of_the_last_match() -> None:
    class Symbols(tuple):
        def __len__(self) -> int:
            raise AssertionError("checked the symbols' overridden length")

        def __iter__(self):
            raise AssertionError("iterated the symbols' override")

    original = LANGUAGES[REFERENCE]
    symbols = Symbols(("0", "1"))
    contract = replace(
        original.contract,
        alphabet=symbols,
        answer_values=symbols,
        answer_pattern=r"([01])([ab])",
    )
    scoped = esolangs.registry.Catalog([replace(original, contract=contract)])
    assert scoped.bind(REFERENCE).read_answer("0a, 1b") == "1"
    assert scoped.bind(REFERENCE).encode_inputs([1]) == "1"
    for bad in (_PretendsToBe(tuple), (_PretendsToBe(str), "1")):
        contract = replace(original.contract, alphabet=bad, answer_values=bad)
        bound = esolangs.registry.Catalog([replace(original, contract=contract)]).bind(
            REFERENCE
        )
        with pytest.raises(esolangs.ProgramError, match="invalid answer encoding"):
            bound.read_answer("1")
        with pytest.raises(esolangs.ProgramError, match="invalid input encoding"):
            bound.encode_inputs([1])


@pytest.mark.parametrize(
    ("pattern", "output", "values", "expected"),
    [
        (
            re.compile(
                r"(?m)^ answer : .*? ([01]) $  # final field",
                re.ASCII | re.IGNORECASE | re.DOTALL | re.VERBOSE,
            ),
            "ANSWER: continued\n1\nANSWER: next\n0\ntrailer",
            ("0", "1"),
            "0",
        ),
        (re.compile(r"\w\Z"), "no suffix answer", ("q", "r"), "1"),
    ],
)
def test_compiled_answer_pattern_keeps_its_semantics_in_json(
    monkeypatch, capsys, pattern, output, values, expected
) -> None:
    from esolangs.registry import _table

    original = LANGUAGES[REFERENCE]
    contract = replace(original.contract, answer_pattern=pattern, answer_values=values)
    catalog = esolangs.registry.Catalog([replace(original, contract=contract)])
    bound = catalog.bind(REFERENCE)
    rendered = bound.describe().answer_pattern
    assert isinstance(rendered, str)
    assert rendered
    rebuilt = re.compile(rendered)
    assert rebuilt.flags == pattern.flags
    assert rebuilt.findall(output) == pattern.findall(output)
    assert bound.read_answer(output) == expected

    monkeypatch.setattr(_table, "CATALOG", catalog)
    shown = json.loads(call_main(["describe", "--json", REFERENCE], capsys))
    assert shown["answer_pattern"] == rendered
    assert (
        call_main(["read-answer", REFERENCE], capsys, stdin=output) == expected + "\n"
    )


def test_row_number_encodes_a_large_positive_input() -> None:
    original = LANGUAGES[REFERENCE]
    contract = replace(original.contract, input_shape="row_number")
    scope = esolangs.registry.Catalog([replace(original, contract=contract)])
    stdin = scope.bind(REFERENCE).encode_inputs([1] * 15000)
    assert parse_integer(stdin.strip()) == 1 << 15000
    for declaration in LANGUAGES.values():
        contract = declaration.contract
        if (
            declaration.has_backend
            and contract.input_shape == "char_stream"
            and contract.ignores_whitespace
            and contract.alphabet == ("0", "1")
        ):
            _check_stream_encoding_respects_the_declared_input_parser(declaration)


def _check_stream_encoding_respects_the_declared_input_parser(original) -> None:
    name = original.name
    artifact = esolangs.Language(name).generate("01")

    def scoped(symbols):
        contract = replace(original.contract, alphabet=symbols)
        return esolangs.registry.Catalog([replace(original, contract=contract)]).bind(
            name
        )

    cases = [(("0", " 0"), "ambiguous")]
    if original.contract.input_sets:
        cases.append((("0", "\n1"), "newline ends the input set"))
    for alphabet, message in cases:
        invalid = scoped(alphabet)
        with pytest.raises(esolangs.ProgramError, match=message):
            invalid.encode_inputs([1])
        with pytest.raises(esolangs.ProgramError, match=message):
            artifact.evaluate([1], catalog=invalid.catalog)

    padded = scoped((" 0", "\t1"))
    for bit, encoded in enumerate((" 0", "\t1")):
        assert padded.encode_inputs([bit]) == encoded
        assert artifact.evaluate([bit], catalog=padded.catalog).answer == str(bit)


def test_read_answer_reports_a_malformed_catalog_pattern() -> None:
    original = LANGUAGES[REFERENCE]
    for pattern in ("wat(", _PretendsToBe(str), _PretendsToBe(re.Pattern)):
        contract = replace(original.contract, answer_pattern=pattern)
        bound = esolangs.registry.Catalog([replace(original, contract=contract)]).bind(
            REFERENCE
        )
        with pytest.raises(esolangs.ProgramError, match="invalid answer pattern"):
            bound.read_answer("1")
        if type(pattern) is not str:
            with pytest.raises(esolangs.ProgramError, match="invalid answer pattern"):
                bound.describe()


def test_scoped_description_uses_the_declared_runtime() -> None:
    original = LANGUAGES[REFERENCE]
    local = replace(
        original,
        name="Scoped runtime",
        id="scoped_runtime",
        runtime=replace(original.runtime, category="custom"),
    )
    scoped = esolangs.registry.Catalog([local]).bind(local.name)
    assert scoped.describe().state_model == "other"
    assert scoped.describe().spec == esolangs.describe(REFERENCE).spec
    assert scoped.run("+.").unwrap().output == "\x01"


def test_foreign_artifact_errors_agree_across_transports(tmp_path: Path) -> None:
    owner = esolangs.Language(first(source_kind="raster"))
    original = owner.catalog.languages[owner.name]
    local = replace(original, name="Private scope", id="private_scope")
    scoped = esolangs.registry.Catalog([local]).bind(local.name)
    program = scoped.generate("01", scale=2)
    path = tmp_path / "scoped.png"
    scoped.to_file(program, path)
    document = scoped.to_json(program)
    assert scoped.from_json(document) == program
    assert scoped.from_file(path).source == program.source
    for operation in (
        lambda: owner.run(program).unwrap(),
        lambda: owner.prepare(program),
        lambda: owner.make_vm(program),
        lambda: owner.make_debugger(program),
        lambda: owner.to_file(program, tmp_path / "copy.png"),
        lambda: owner.to_json(program),
        lambda: owner.run(path).unwrap(),
        lambda: owner.from_file(path),
        lambda: owner.from_json(document),
    ):
        with pytest.raises(esolangs.ProgramError):
            operation()
    with pytest.raises(esolangs.UnknownLanguageError):
        esolangs.run(scoped.name, program).unwrap()

    ordinary = owner.generate("01")
    owner.to_file(ordinary, path)
    for foreign_name, identifier in (
        (owner.name + "++", ""),
        ("++" + owner.name, "distinct_language"),
    ):
        distinct = replace(original, name=foreign_name, id=identifier, aliases=())
        foreign = esolangs.registry.Catalog([distinct]).bind(foreign_name)
        for operation in (
            lambda foreign=foreign, ordinary=ordinary: foreign.prepare(ordinary),
            lambda foreign=foreign, ordinary=ordinary: foreign.from_json(
                owner.to_json(ordinary)
            ),
            lambda foreign=foreign: foreign.from_file(path),
        ):
            with pytest.raises(esolangs.ProgramError):
                operation()

    for stored, requested in (
        ("Cafe noir", "Café noir"),
        ("Private!+", "Private+!"),
    ):
        claimed = replace(original, name=requested, id="distinct_language", aliases=())
        foreign = esolangs.registry.Catalog([claimed]).bind(requested)
        retained = esolangs.ProgramArtifact(ordinary.source, stored)
        with pytest.raises(esolangs.ProgramError):
            foreign.prepare(retained)

    local = replace(original, name=owner.name.swapcase())
    scoped = esolangs.registry.Catalog([local]).bind(local.name)
    program = scoped.generate("01", scale=2)
    scoped.to_file(program, path)
    document = scoped.to_json(program)
    assert json.loads(document)["language"] == scoped.name != owner.name
    assert scoped.from_json(document) == program
    prepared = owner.prepare(program)
    restored = owner.from_json(document)
    assert restored == prepared.artifact == owner.from_file(path)
    assert (restored.scale, restored.input_arity) == (2, 1)
    assert json.loads(owner.to_json(restored))["language"] == owner.name
    for bit in (0, 1):
        assert (
            prepared.evaluate([bit]).answer
            == restored.evaluate([bit], catalog=owner.catalog).answer
            == str(bit)
        )

    name = "Private\x1b[2J\nscope"
    local = replace(original, name=name, id="private_scope")
    scoped = esolangs.registry.Catalog([local]).bind(name)
    program = scoped.generate("01", scale=2)
    assert (
        scoped.from_json(scoped.to_json(program))
        .evaluate([1], catalog=scoped.catalog)
        .answer
        == "1"
    )

    foreign = owner.generate("01", scale=2)
    label = r"Private\x1b[2J\nscope"
    with pytest.raises(esolangs.ProgramError) as artifact:
        scoped.prepare(foreign)
    with pytest.raises(esolangs.ProgramError) as portable:
        scoped.from_json(owner.to_json(foreign))
    assert label in str(artifact.value)
    expected = f"invalid portable program: program language must be {label}"
    assert str(portable.value) == expected


def test_template_with_an_unregistered_owner_raises_template_error() -> None:
    owner = esolangs.Language(first(parameterized=True))
    original = owner.catalog.languages[owner.name]
    local = replace(original, name="Private\x1b[2J\ntemplate", id="private_template")
    scoped = esolangs.registry.Catalog([local]).bind(local.name)
    template = scoped.generate("01")
    assert scoped.instantiate(template, [1]) == template.fill([1])
    result = template.evaluate([1], catalog=scoped.catalog)
    assert result == template.evaluate([1])
    assert result.answer == "1"
    with pytest.raises(esolangs.TemplateError, match="belongs to"):
        owner.instantiate(template, [1])

    document = scoped.to_json(template)
    restored = scoped.from_json(document)
    assert restored == template
    assert restored.evaluate([1]).answer == "1"
    receiver = esolangs.registry.Catalog([replace(local, backend=None)]).bind(
        local.name
    )
    expected = r"Private\x1b[2J\ntemplate does not support input templates"
    for transfer, prefix in (
        (lambda: receiver.from_json(document), "invalid portable program: "),
        (lambda: receiver.to_json(template), ""),
    ):
        with pytest.raises(esolangs.ProgramError) as failure:
            transfer()
        assert str(failure.value) == prefix + expected


def test_program_artifact_evaluation_can_select_a_scoped_contract() -> None:
    original = LANGUAGES[REFERENCE]
    swapped = replace(original.contract, answer_values=("1", "0"))
    scoped = esolangs.registry.Catalog([replace(original, contract=swapped)]).bind(
        REFERENCE
    )
    program = scoped.generate("01")
    assert (
        program.evaluate([1], catalog=esolangs.Language(REFERENCE).catalog).answer
        == "1"
    )
    result = program.evaluate([1])
    assert result == program.evaluate([1], catalog=scoped.catalog)
    assert result.answer == "0"
    # The scope survives the copy hooks; only dataclasses.replace has none.
    clones = [copy.copy(program), copy.deepcopy(program)]
    if hasattr(copy, "replace"):  # Python 3.13+
        clones.append(copy.replace(program, input_arity=1))
    for clone in clones:
        assert clone.evaluate([1]).answer == "0"


#: What a spec must not show: a private name, a raw Sphinx role, a repo path.
_MAINTAINER = re.compile(
    r"(?<![\w`.])`*_[a-z]\w*"
    r"|:(?:class|func|meth|mod|attr|exc|data|obj):`"
    r"|\b(?:src|tests)/[\w/.]+"
)


class TestMessagesNameTheThingThatIsWrong:
    """Shared public contract."""

    def test_the_details_legend_is_printed_with_the_details(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """It lived in `list --help` only, so the columns arrived unexplained."""
        out = call_main(["list", "--details"], capsys)
        assert out.splitlines()[0].strip().startswith("language")
        assert "gen=generator" in out.splitlines()[0]


class TestCapabilityListing:
    """Shared public contract."""

    def test_the_plain_listing_is_unchanged(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Scripts parse it, so the default output stays bare names."""
        names = call_main(["list"], capsys).split()
        assert REFERENCE in names


def test_answer_values_are_equal_width() -> None:
    """Both answer tokens are one width, so the output's shape hides the bit."""
    from esolangs.operations.boolean_io import _answer_codec

    unequal = []
    for name, lang in LANGUAGES.items():
        try:
            _answer_codec(name, lang.contract)
        except esolangs.ProgramError as error:
            unequal.append(str(error))
    assert not unequal, unequal
    # Positive control: an unequal pair is rejected before any run, with a
    # text or a compiled pattern.
    original = LANGUAGES[REFERENCE]
    unequal_pairs = ((("0", "10"), r"(\S+)"), (("[]", "[1]"), re.compile("(.*)")))
    for values, pattern in unequal_pairs:
        contract = replace(
            original.contract, answer_values=values, answer_pattern=pattern
        )
        bound = esolangs.registry.Catalog([replace(original, contract=contract)]).bind(
            REFERENCE
        )
        with pytest.raises(esolangs.ProgramError, match="differ in width"):
            bound.read_answer(values[1])


def _tables(n: int) -> list[str]:
    """Every table at n <= 2; above, both constants, one fixed random table and
    the twelve benchmark shapes, so a route chosen by a table's shape (a
    constant, a lookup, a symmetric table) prints its token here too.
    """
    from scripts.plain_audit import benchmark

    if n <= 2:
        return [format(k, f"0{1 << n}b") for k in range(1 << (1 << n))]
    size = 1 << n
    rand = format(random.Random(n).getrandbits(size) | 1, f"0{size}b")
    return list(dict.fromkeys(["0" * size, "1" * size, rand, *benchmark(n).values()]))


@pytest.mark.slow
def test_every_answer_is_one_fixed_pair(monkeypatch: pytest.MonkeyPatch) -> None:
    """The captured token is one of one fixed pair at every input and every n.

    Real runs of generated programs at n=1..5: every table at n <= 2; above,
    both constants, a fixed random table and the twelve benchmark shapes
    (docs/limitations.md).
    """
    problems = []
    for name in esolangs.list_languages():
        facts = esolangs.describe(name)
        if not facts.boolean_generator or facts.answer_mode == "termination":
            continue
        programs = [
            (n, esolangs.generate(name, table))
            for n in range(1, 6)
            for table in _tables(n)
        ]
        problems += pair_problems(name, answer_tokens(monkeypatch, name, programs))
    assert not problems, problems
    # A third token beside the pair is refused, as a two-value check alone
    # would not (the language's own tests hold its format-specific control).
    pair = list(LANGUAGES[REFERENCE].contract.answer_values)
    assert pair_problems(REFERENCE, [*pair, "=" + pair[0]])


class TestEveryDumpSaysWhereTheAnswerIs:
    """Shared public contract."""

    def test_a_dump_has_a_pattern_or_a_note(self) -> None:
        """Either a regex that finds the answer, or prose that locates it."""
        silent = [
            name
            for name in esolangs.list_languages()
            if esolangs.describe(name).answer_mode == "dump"
            and not esolangs.describe(name).answer_pattern
            and not esolangs.describe(name).answer_convention
        ]
        assert not silent, (
            f"dump languages that never say where the answer is: {silent}"
        )


class TestTheSpecIsReachable:
    """Shared public contract."""

    def test_every_language_has_one(self) -> None:
        """The claim the feature rests on: there is something to show."""
        for name in esolangs.list_languages():
            assert len(esolangs.describe(name).spec) > 200, name

    def test_no_spec_shows_maintainer_detail(self) -> None:
        """Implementation notes are comments beside the code they explain."""
        leaks = {
            name: _MAINTAINER.findall(esolangs.describe(name).spec)
            for name in esolangs.list_languages()
        }
        leaks = {name: found for name, found in leaks.items() if found}
        assert not leaks, (
            f"a spec is its interpreter's and generator's module docstrings; "
            f"move these into comments beside the code they explain "
            f"(docs/CONTRIBUTING.md), or reword a language token that only "
            f"looks private (`_name`, a Sphinx role, a repo path): {leaks}"
        )

    def test_roles_render_and_the_leak_check_fires(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Positive control: a public role renders; a private name is caught."""
        module = interpreter_module(REFERENCE)
        monkeypatch.setattr(
            module,
            "__doc__",
            "Raises :class:`~esolangs.exceptions.HaltError`; :func:`_advance`.",
        )
        spec = esolangs.describe(REFERENCE).spec
        assert spec == "Raises ``HaltError``; ``_advance``."
        assert _MAINTAINER.findall(spec) == ["``_advance"]


class TestSpecAbortsRatherThanReturningNothing:
    """Shared public contract."""

    def test_it_raises_when_there_is_no_docstring(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Simulated by emptying one, since the test run is not under -OO."""
        module = interpreter_module(REFERENCE)
        monkeypatch.setattr(module, "__doc__", None)
        with pytest.raises(esolangs.ProgramError, match="-OO"):
            esolangs.describe(REFERENCE)

    def test_it_still_returns_the_text_normally(self) -> None:
        """The abort must not have eaten the ordinary path."""
        assert esolangs.describe(REFERENCE).spec.startswith("Interpreter for")
