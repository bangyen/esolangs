"""SLOW ACV MAMMALIAN through the shared API, CLI and machinery."""

import json
from dataclasses import replace
from pathlib import Path

import pytest

import esolangs
from esolangs import run, serialization
from esolangs.registry import Catalog, _table
from tests.support.cli_support import _failure, call_both, run_cli


@pytest.mark.medium
@pytest.mark.parametrize("word", ["comment", "seed"])
def test_mammalian_rejects_unknown_words_before_output(word) -> None:
    with pytest.raises(ValueError, match="unknown SLOW ACV MAMMALIAN command"):
        run(
            "SLOW ACV MAMMALIAN",
            f"PRONOUNCE {word}",
            limits=esolangs.ExecutionLimits(execution_timeout=1),
        ).unwrap()


def test_retained_choice_is_fixed_and_validated(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    language = esolangs.Language("SLOW ACV MAMMALIAN")
    settings = language.settings(leapfrog_resume="after")
    source = esolangs.ProgramArtifact(
        "SEED DIGEST PRONOUNCE", "SLOW ACV MAMMALIAN", settings=settings
    )
    assert run("SLOW ACV MAMMALIAN", source).unwrap().output == chr(1)
    # A choice the artifact retains is fixed.
    with pytest.raises(
        esolangs.ProgramError, match="leapfrog_resume='after', not 'at'"
    ):
        run(
            "SLOW ACV MAMMALIAN",
            source,
            settings=language.settings(leapfrog_resume="at"),
        ).unwrap()
    assert source.settings is settings
    with pytest.raises(esolangs.ArgumentError):
        run(
            "SLOW ACV MAMMALIAN",
            source,
            settings=language.settings(leapfrog_resume="during"),
        ).unwrap()
    with pytest.raises(esolangs.ArgumentError, match="DialectSettings"):
        run("SLOW ACV MAMMALIAN", source, settings={}).unwrap()

    declaration = language.catalog.languages[language.name]
    runtime = declaration.runtime
    error = esolangs.ArgumentError("local dialect forbids resuming at the target")
    error.add_note("hint: resume after it")

    def validate(**choices):
        if choices.get("leapfrog_resume") == "at":
            raise error
        runtime.dialect(**choices)

    scoped = replace(declaration, runtime=replace(runtime, dialect=validate))
    scope = Catalog([scoped]).bind(language.name)
    with pytest.raises(esolangs.ArgumentError) as refused:
        scope.settings(leapfrog_resume="at")
    assert refused.value is error
    row = "SEED ACCEPT DIGEST PRONOUNCE"

    class Unread:
        def read(self):
            pytest.fail("invalid effective settings consumed input")

    allowed = scope.settings(leapfrog_resume="after")
    assert scope.generate("01", settings=allowed).evaluate([1]).answer == "1"

    path = tmp_path / "program.txt"
    path.write_text(row)
    monkeypatch.setattr(_table, "CATALOG", scope.catalog)
    rejected = json.dumps({"leapfrog_resume": "at"})
    for options in (
        ["--set", "leapfrog_resume=at"],
        ["--settings", rejected],
        ["-s", rejected],
    ):
        for cmd, operand in (("run", str(path)), ("generate", "01")):
            output, diagnostic = _failure(
                [cmd, *options, language.name, operand], capsys
            )
            assert output == ""
            assert diagnostic.splitlines() == [str(error), *error.__notes__]

    generated, diagnostic = call_both(
        ["generate", "-s", json.dumps(allowed.options()), language.name, "01"], capsys
    )
    assert diagnostic == ""
    assert (
        scope.run(generated, stdin=scope.encode_inputs([1]), settings=allowed)
        .unwrap()
        .output
        == "1"
    )

    schema = runtime.dialect_schema
    assert schema is not None
    bad_defaults = esolangs.DialectSchema(
        language.name, schema.choices, schema.defaults | {"leapfrog_resume": "at"}
    )
    default_runtime = replace(scoped.runtime, dialect_schema=bad_defaults)
    default_scope = Catalog([replace(scoped, runtime=default_runtime)]).bind(
        language.name
    )
    stored = default_scope.from_json(
        default_scope.to_json(default_scope.from_file(path))
    )
    assert stored.settings is None
    for limits in (None, esolangs.ExecutionLimits(max_steps=10)):
        outcome = default_scope.run(stored, stdin=Unread(), limits=limits)
        assert outcome.status == "rejected"
        assert outcome.error is error
    for use in (
        lambda: default_scope.generate("01"),
        lambda: default_scope.prepare(stored),
        lambda: esolangs.PreparedProgram(stored, default_scope.catalog),
        lambda: default_scope.make_vm(stored, stdin=Unread()),
    ):
        with pytest.raises(esolangs.ArgumentError) as caught:
            use()
        assert caught.value is error

    override = default_scope.settings(leapfrog_resume="after")
    assert (
        default_scope.prepare(stored, settings=override)
        .run(stdin="\xff\n")
        .unwrap()
        .output
        == "\x01"
    )
    monkeypatch.setattr(_table, "CATALOG", default_scope.catalog)
    output, diagnostic = _failure(["run", language.name, str(path)], capsys)
    assert output == ""
    assert diagnostic.splitlines() == [str(error), *error.__notes__]


def test_large_integer_setting_is_rejected() -> None:
    document = json.loads(serialization.to_json("SLOW ACV MAMMALIAN", "SEED"))
    document["settings"] = {"leapfrog_resume": {"integer": hex(1 << 20_000)}}
    with pytest.raises(esolangs.ProgramError):
        serialization.from_json("SLOW ACV MAMMALIAN", json.dumps(document))


@pytest.mark.medium
def test_cli_repeated_set_uses_last_value(tmp_path) -> None:
    language = esolangs.Language("SLOW ACV MAMMALIAN")
    settings = language.settings(leapfrog_resume="at")
    artifact = language.generate("01", settings=settings)
    path = tmp_path / "program.txt"
    language.to_file(artifact, path, normalize=True)
    overrides = ["--set", "leapfrog_resume=during", "--set", "leapfrog_resume=at"]

    generated = run_cli("generate", *overrides, language.name, "01")
    assert generated.returncode == 0, generated.stderr
    assert generated.stdout.encode("utf-8") == path.read_bytes()
    stdin = language.encode_inputs([1])
    executed = run_cli("run", *overrides, language.name, str(path), stdin=stdin)
    assert executed.returncode == 0, executed.stderr
    assert executed.stdout == language.run(artifact, stdin=stdin).unwrap().output == "1"

    refused = run_cli("generate", *overrides[2:], *overrides[:2], language.name, "01")
    assert refused.returncode == 2
    assert not refused.stdout
    assert "leapfrog_resume" in refused.stderr
