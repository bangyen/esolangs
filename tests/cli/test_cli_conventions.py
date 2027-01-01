"""What the CLI makes discoverable: examples, specs, usage and templates."""

import json
import pathlib
import re
import shlex
import sys
from dataclasses import replace
from importlib.resources import files
from io import StringIO
from pathlib import Path

import pytest

import esolangs
from esolangs import cli
from esolangs.cli.help import COMMANDS, USAGE, help_text
from esolangs.registry import LANGUAGES, Catalog, _table, wiki_url
from esolangs.registry._backend import BooleanBackend
from esolangs.runtime._capabilities import MachineCapabilities
from esolangs.runtime._definition import RuntimeSpec
from esolangs.runtime.memory import parse_integer
from tests.support.cli_support import (
    _failure,
    call_both,
    call_main,
    scoped_input_shape,
)
from tests.support.pick import first, one_where
from tests.support.reference import REFERENCE


def test_help_examples_follow_remaining_capabilities(monkeypatch, capsys) -> None:
    from esolangs.cli import help as help_module
    from esolangs.registry import LanguageDeclaration
    from esolangs.registry._backend import TemplateSpec
    from esolangs.registry._language import DeferredBackend

    def build(table):
        return table

    languages = {
        "Template Choice": LanguageDeclaration(
            "Template Choice",
            RuntimeSpec(
                "template_choice",
                foreign="comment",
                machine_preparation="prepare_machine",
                completion_entrypoint="_execute",
                capabilities=MachineCapabilities(),
            ),
            backend=BooleanBackend(
                entrypoint=build, template=TemplateSpec(pair=("0", "1"))
            ),
        ),
    }

    def examples() -> str:
        return help_module._capability_examples(Catalog(languages.values()))

    template = examples()
    assert shlex.split(template)[-2:] == ["Template Choice", "0110"]

    unreachable = replace(
        languages["Template Choice"], name="Raw\0Template", id="raw\0template"
    )
    assert help_module._capability_examples(Catalog([unreachable])) == ""

    name = "A {_TEMPLATE_EXAMPLE} Compiler"
    original = LANGUAGES[
        first(parameterized=True, source_kind="text", answer_mode="output")
    ]
    scoped = Catalog([replace(original, name=name, id="scoped_template")])
    with monkeypatch.context() as active:
        active.setattr(_table, "CATALOG", scoped)
        for invocation in (["generate", "--help"], ["help", "generate"]):
            page, diagnostic = _failure(invocation, capsys, code=0)
            assert not diagnostic
            command = shlex.split(
                next(
                    line
                    for line in page.splitlines()
                    if line.startswith("  esolangs generate --bits ")
                )
            )
            assert command == ["esolangs", "generate", "--bits", "10", name, "0110"]
            # Printed with a file terminator, which loading a file drops.
            program = call_main(command[1:], capsys)
            bound = scoped.bind(name)
            assert (
                bound.read_answer(bound.run(program.removesuffix("\n")).unwrap().output)
                == "1"
            )

    error = esolangs.ArgumentError("scoped generator backend is disabled")
    error.add_note("hint: enable its provider")

    def unavailable():
        raise error

    broken = replace(
        languages["Template Choice"],
        name="zzz Disabled",
        id="zzz_disabled",
        backend=DeferredBackend(unavailable),
    )
    with monkeypatch.context() as active:
        active.setattr(_table, "CATALOG", Catalog([*languages.values(), broken]))
        for invocation in (["generate", "--help"], ["help", "generate"]):
            with pytest.raises(SystemExit) as exited:
                call_main(invocation, capsys)
            assert exited.value.code == 0
            output = capsys.readouterr()
            assert not output.err
            assert template in output.out
        assert broken.name in json.loads(call_main(["list", "--json"], capsys))
        expected = "", "\n".join((str(error), *error.__notes__, ""))
        for flags in ([], ["--json"]):
            assert _failure(["list", "--details", *flags], capsys) == expected

        active.setattr(_table, "CATALOG", Catalog([broken]))
        for invocation in (["generate", "--help"], ["help", "generate"]):
            assert _failure(invocation, capsys) == expected
        output, diagnostic = _failure(["generate", broken.name], capsys)
        assert not output
        assert diagnostic.startswith("usage: esolangs generate ")
        assert diagnostic.endswith("missing <truth-table>\n")

    del languages["Template Choice"]
    assert examples() == ""
    # A cap below two inputs is not a runnable example.
    languages.clear()
    languages["Capped"] = LanguageDeclaration(
        "Capped",
        RuntimeSpec(
            "capped",
            foreign="comment",
            machine_preparation="prepare_machine",
            completion_entrypoint="_execute",
            capabilities=MachineCapabilities(),
        ),
        backend=BooleanBackend(entrypoint=build, max_inputs=1),
    )
    assert examples() == ""
    languages.clear()
    assert examples() == ""


def test_catalog_displays_keep_large_integer_caps(monkeypatch, capsys) -> None:
    threshold = sys.int_info.str_digits_check_threshold
    previous_limit = sys.get_int_max_str_digits()
    sys.set_int_max_str_digits(threshold)
    try:
        large = 1 << (threshold * 4)
        original = LANGUAGES[REFERENCE]
        scope = Catalog(
            [replace(original, backend=replace(original.backend, max_inputs=large))]
        )
        monkeypatch.setattr(_table, "CATALOG", scope)

        summary = f"<integer with {large.bit_length()} bits>"
        assert f"max-inputs={summary}" in call_main(["list", "--details"], capsys)
        rows = json.loads(
            call_main(["list", "--json", "--details"], capsys), parse_int=parse_integer
        )
        assert rows[0]["generator_max_inputs"] == large
    finally:
        sys.set_int_max_str_digits(previous_limit)


class TestExamplesShipWithThePackage:
    """They lived at the repository root, which left them out of the wheel."""

    def test_every_language_reports_one(self) -> None:
        """Every implemented language reports a committed program."""
        populated = [
            name
            for name in esolangs.list_languages()
            if esolangs.describe(name).examples
        ]
        assert set(populated) == {
            name
            for name in esolangs.list_languages()
            if esolangs.describe(name).boolean_generator
        }

    def test_every_reported_path_exists(self) -> None:
        """A path reported and absent is worse than none reported."""
        for name in esolangs.list_languages():
            for path in esolangs.describe(name).examples:
                assert not pathlib.Path(path).is_absolute(), (name, path)
                assert (files("esolangs") / path).is_file(), (name, path)

    def test_the_packaging_declares_them(self) -> None:
        """The other half: inside the package *and* listed as data."""
        config = (pathlib.Path(__file__).parents[2] / "pyproject.toml").read_text()
        declared = re.search(r"^esolangs = \[(.+?)\]", config, re.MULTILINE)
        assert declared, "no package-data entry for esolangs"
        patterns = declared.group(1)
        directory = pathlib.Path(esolangs.__file__).resolve().parent / "languages"
        for suffix in {
            path.suffix
            for path in directory.glob("*/*")
            if path.suffix in {".txt", ".png", ".gz"}
        }:
            assert f"languages/*/*{suffix}" in patterns
        assert "languages/EXAMPLES.md" in patterns


class TestWikiUrlsAreUsable:
    """The wiki slug must escape what a path cannot carry."""

    def test_non_ascii_is_escaped(self) -> None:
        """Raw bytes work in a browser and are refused by a strict client."""
        slug = wiki_url("Þorn").rsplit("/", 1)[1]
        assert slug == "%C3%9Eorn"
        for name in esolangs.list_languages():
            assert esolangs.describe(name).wiki_url == wiki_url(name)

    @pytest.mark.parametrize(
        "name",
        [
            name
            for name, lang in LANGUAGES.items()
            # A raw ``?`` would start the query, so it is escaped: not readable.
            if lang._wiki_title is None and set(name) & set("()*~ ") and "?" not in name
        ],
    )
    def test_the_readable_ones_stay_readable(self, name: str) -> None:
        """Parentheses and ``*`` are legal in a path and all answer 200."""
        assert esolangs.describe(name).wiki_url == (
            f"https://esolangs.org/wiki/{name.replace(' ', '_')}"
        )

    def test_every_url_is_a_valid_path(self) -> None:
        """No unescaped ``%`` or ``^`` anywhere in the language, which is the rule."""
        for name in esolangs.list_languages():
            url = str(esolangs.describe(name).wiki_url)
            slug = url.removeprefix("https://esolangs.org/wiki/")
            assert "^" not in slug, name
            assert re.fullmatch(r"[^%]*(%[0-9A-Fa-f]{2}[^%]*)*", slug), (name, slug)
            assert slug.isascii(), name

    def test_the_catalog_uses_the_same_builder(self) -> None:
        """The second copy of the slug logic is what made this ship twice."""
        catalog = (Path(__file__).parents[2] / "docs" / "languages.md").read_text()
        for name in esolangs.list_languages():
            assert f"({wiki_url(name)})" in catalog, name
            raw = f"https://esolangs.org/wiki/{name.replace(' ', '_')}"
            assert raw == wiki_url(name) or f"({raw})" not in catalog, name


class TestTheTopLevelUsageKeepsUp:
    """It had fallen behind five subcommands, in both directions."""

    @staticmethod
    def _entry(command: str) -> str:
        """The usage block's lines for ``command``, joined."""
        lines = USAGE.splitlines()
        for i, line in enumerate(lines):
            if line.strip().startswith(command + " ") or line.strip() == command:
                block = [line]
                for continuation in lines[i + 1 :]:
                    if not continuation.strip().startswith(("[", "<")):
                        break
                    block.append(continuation)
                return " ".join(block)
        raise AssertionError(f"{command} is not in the usage block at all")

    def test_every_command_is_listed(self) -> None:
        """A command absent from the summary is a command nobody finds."""
        assert not hasattr(cli, "HELP")
        for command in COMMANDS:
            assert self._entry(command)

    def test_commands_are_grouped_by_who_supplies_the_program(self) -> None:
        """The first-touch split, not a docs-only taxonomy."""
        generator = USAGE.index("Generate programs:")
        caller = USAGE.index("Run programs:")
        adapters = USAGE.index("Encode inputs and read answers:")
        catalog = USAGE.index("Catalog:")
        assert generator < caller < adapters < catalog
        assert generator < USAGE.index("generate ") < caller
        assert caller < USAGE.index("run ") < adapters
        assert adapters < USAGE.index("encode-inputs ") < catalog
        assert adapters < USAGE.index("read-answer ") < catalog
        assert catalog < USAGE.index("list ")
        assert catalog < USAGE.index("describe ")
        assert "Boolean measurement" not in USAGE

    def test_every_documented_flag_is_summarised(
        self, subtests: pytest.Subtests
    ) -> None:
        """Read off each subcommand's own usage line, so it cannot drift."""
        for command in sorted(COMMANDS):
            with subtests.test(command=command):
                head = help_text(command).split("\n\n")[0]
                if "[options]" in head:
                    continue
                flags = sorted(set(re.findall(r"--[a-z-]+", head)))
                entry = self._entry(command)
                missing = [flag for flag in flags if flag not in entry]
                assert not missing, f"{command} usage omits {missing}"


class TestDescribeHidesInputFieldsWithNoInput:
    """An input shape for a language that reads no stdin is noise."""

    def test_a_template_language_hides_them(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """And names the flag that supplies the bits instead."""
        out = call_main(["describe", first(parameterized=True)], capsys)
        assert "input_shape" not in out
        assert "generated programs embed the bits in source" in out
        assert "generate --bits" in out

    def test_a_reading_language_still_shows_them(
        self, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The fields are the point for the languages that have them."""
        name = first(reads_input=True, parameterized=False)
        shape = esolangs.describe(name).input_shape
        out = call_main(["describe", name], capsys)
        assert "input_shape" in out
        assert str(shape) in out
        # A shape no registered language reads yet is still shown.
        out = call_main(
            ["describe", scoped_input_shape(monkeypatch, "row_index")], capsys
        )
        assert "row_index" in out


@pytest.mark.parametrize(
    "language", one_where(lambda facts: bool(re.search(r"[*()]", facts.name)))
)
def test_describe_quotes_shell_metacharacters_in_its_spec_command(
    capsys, monkeypatch, tmp_path, language: str
) -> None:
    report = call_main(["describe", language], capsys)
    command = next(
        line.removeprefix("spec: ")
        for line in report.splitlines()
        if line.startswith("spec: ")
    )
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    tool, *args = lexer
    assert tool == "esolangs"
    assert args == ["describe", "--spec", language]
    assert call_main(args, capsys).strip() == esolangs.describe(language).spec.strip()

    class Writer:
        def __init__(self, codec) -> None:
            self.codec = codec
            self.sink = StringIO()

        def write(self, data):
            data.encode(self.codec)
            return self.sink.write(data)

        def flush(self):
            self.sink.flush()

    class Unspecified(Writer):
        encoding = None

    class AsciiStdout(Writer):
        encoding = "ascii"

    class Utf8Stdout(Writer):
        encoding = "utf-8"

    original = LANGUAGES[
        first(parameterized=True, source_kind="text", answer_mode="output")
    ]
    for name, id_, aliases in (
        ("-Scoped name", "scoped_name", ()),
        ("É Scoped name", "e_scoped_name", ()),
        ("--Scoped name", "--scoped_name", ()),
        ("Raw\0Scoped name", "raw_scoped_name", ()),
        ("Raw\0Scoped name", "raw\0id", ("raw_scoped_alias",)),
    ):
        local = replace(original, name=name, id=id_, aliases=aliases)
        scope = Catalog([local])
        bound = scope.bind(name)
        spelling = aliases[0] if aliases else id_
        with monkeypatch.context() as active:
            active.setattr(_table, "CATALOG", scope)
            if "\0" in name:
                text = call_main(["describe", spelling], capsys)
            elif name.isascii():
                text = call_main(["describe", "--", name], capsys)
            else:

                def copy_example(page):
                    return shlex.split(
                        next(
                            line
                            for line in page.splitlines()
                            if line.startswith("  esolangs generate --bits ")
                        )
                    )

                assert copy_example(help_text("generate", catalog=scope))[-2] == name
                for adapter, codec, expected in (
                    (AsciiStdout, "ascii", id_),
                    (Writer, "ascii", id_),
                    (Unspecified, "ascii", id_),
                    (Utf8Stdout, "utf-8", name),
                    (Writer, "utf-8", id_),
                ):
                    with active.context() as capture:
                        stdout = adapter(codec)
                        capture.setattr(sys, "stdout", stdout)
                        call_main(["describe", name], capsys)
                    text = stdout.sink.getvalue()
                    title, *lines = text.splitlines()
                    assert title == name.encode(codec, "backslashreplace").decode(codec)
                    spec = next(
                        line.removeprefix("spec: ")
                        for line in lines
                        if line.startswith("spec: ")
                    )
                    assert shlex.split(spec) == [
                        "esolangs",
                        "describe",
                        "--spec",
                        expected,
                    ]
                    assert (
                        call_main(shlex.split(spec)[1:], capsys).strip()
                        == bound.describe().spec
                    )
                    for invocation in (["generate", "--help"], ["help", "generate"]):
                        with active.context() as capture:
                            stdout = adapter(codec)
                            capture.setattr(sys, "stdout", stdout)
                            with pytest.raises(SystemExit) as caught:
                                call_main(invocation, capsys)
                        assert caught.value.code == 0
                        page = stdout.sink.getvalue()
                        example = copy_example(page)
                        assert example == [
                            "esolangs",
                            "generate",
                            "--bits",
                            "10",
                            expected,
                            "0110",
                        ]
                        program = call_main(example[1:], capsys)
                        assert (
                            bound.read_answer(
                                bound.run(program.removesuffix("\n")).unwrap().output
                            )
                            == "1"
                        )
            command = next(
                line for line in text.splitlines() if line.startswith("spec: ")
            )
            tool, *args = shlex.split(command.removeprefix("spec: "))
            assert tool == "esolangs"
            operand = ["--", spelling] if spelling.startswith("-") else [spelling]
            assert args == ["describe", "--spec", *operand]
            assert call_main(args, capsys).strip() == bound.describe().spec

            advice = next(
                line for line in text.splitlines() if line.startswith("input: ")
            )
            fill = advice[advice.index("esolangs generate ") :]
            tool, *args = shlex.split(
                fill.replace("<bits>", "1").replace("<table>", "01")
            )
            assert tool == "esolangs"
            assert args == ["generate", "--bits", "1", *operand, "01"]
            program = call_main(args, capsys)
            assert (
                bound.read_answer(bound.run(program.removesuffix("\n")).unwrap().output)
                == "1"
            )

            if aliases:
                _, empty = _failure(["read-answer", spelling], capsys, code=1)
                tokens = shlex.split(empty.split("output in: ", 1)[1])
                assert tokens == [
                    "esolangs",
                    "run",
                    spelling,
                    "prog.txt",
                    "|",
                    "esolangs",
                    "read-answer",
                    spelling,
                ]
                path = tmp_path / tokens[3]
                path.write_text(program)
                answer = call_main([*tokens[1:3], str(path)], capsys)
                assert call_main(tokens[6:], capsys, stdin=answer) == "1\n"

            if id_.startswith("-"):
                _, error = _failure(
                    ["generate", "--bits", "1", "--", "01", name], capsys
                )
                repair = shlex.split(error.split("first: ", 1)[1])
                assert repair == [tool, "generate", "--bits=1", *operand, "01"]
                assert call_main(repair[1:], capsys) == program
                _, split = _failure(["generate", "--", *name.split(), "01"], capsys)
                assert shlex.split(split.split("pass it as ", 1)[1]) == operand

    name = "Raw\0Scoped name"
    scope = Catalog([replace(original, name=name, id="raw\0id", aliases=())])
    monkeypatch.setattr(_table, "CATALOG", scope)
    text = call_main(["describe", name], capsys)
    assert "\0" not in text
    assert "esolangs describe --spec" not in text
    assert "Fill them with instantiate() in Python" in text
    assert json.loads(call_main(["describe", "--json", name], capsys))["name"] == name

    _, empty = _failure(["read-answer", name], capsys, code=1)
    assert (
        empty
        == "nothing on stdin to read an answer out of; pipe a program's output in\n"
    )
    for args in (
        ["describe", *name.split()],
        ["encode-inputs", name, "1"],
        ["generate", "01", name],
    ):
        _, diagnostic = _failure(args, capsys)
        assert "\0" not in diagnostic
        assert "esolangs generate" not in diagnostic
    _, advice = call_both(["generate", name, "01"], capsys)
    assert "fill them with instantiate() in Python" in advice

    bound = scope.bind(name)
    output = bound.run(bound.generate("01").fill([1])).unwrap().output
    assert call_main(["read-answer", name], capsys, stdin=output) == "1\n"


class TestVersion:
    def test_version_is_a_flag_not_an_unknown_command(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        with pytest.raises(SystemExit) as exc:
            call_main(["--version"], capsys)
        assert exc.value.code == 0
        assert esolangs.__version__ in capsys.readouterr().out
