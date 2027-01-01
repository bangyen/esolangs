"""Source-shape conventions the interpreters share, swept over the tree."""

import ast
import importlib
import inspect
import pathlib
import re
import runpy

import pytest

from esolangs.exceptions import HaltError
from esolangs.registry import LANGUAGES, resolve
from esolangs.runtime.io import IO, ScriptedIO
from esolangs.vm import machine_traits
from tests.interpreters.spec_sections import (
    PUBLIC_ERRORS,
    SECTIONS,
    error_entries,
    headers,
)

# The interpreter tree, anchored to this file rather than the working
# directory, so the sweep finds the same modules wherever pytest was
# started from.
_INTERPRETERS = pathlib.Path(__file__).resolve().parents[2] / ("src/esolangs")


def _native_io_owners() -> dict[pathlib.Path, str]:
    """Scope each native shell to its declaration; instruction helpers stay pure."""
    return {
        pathlib.Path(
            inspect.getfile(
                importlib.import_module(f"esolangs.languages.{lang.id}.interpreter")
            )
        ): lang.runtime.completion_entrypoint
        for lang in LANGUAGES.values()
        if lang.runtime.interpreter
    }


#: A module's own ``REACHES_IO`` names the functions and methods that call
#: an IO effect outside the normal ``run``/``_Machine`` shells -- each a
#: documented decision, with its reason beside it.  Pinned in both
#: directions below, so the list cannot quietly grow or go stale, and it
#: leaves with its language.
_EXCEPTIONS = "REACHES_IO"


def _may_reach_io() -> frozenset[tuple[str, str]]:
    """Return every ``(module, function)`` a module lists in ``REACHES_IO``."""
    found: set[tuple[str, str]] = set()
    for path in _module_files():
        relative = path.relative_to(_INTERPRETERS).as_posix()
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            if (
                isinstance(node, ast.Assign)
                and any(
                    isinstance(t, ast.Name) and t.id == _EXCEPTIONS
                    for t in node.targets
                )
                and isinstance(node.value, ast.Call)
            ):
                for name in ast.literal_eval(node.value.args[0]):
                    found.add((relative, name))
    return frozenset(found)


def _io_surface() -> frozenset[str]:
    """Return the IO effect method names, read off the ``IO`` classes."""
    return frozenset(
        name
        for cls in (IO, ScriptedIO)
        for name, _ in inspect.getmembers(cls, callable)
        if not name.startswith("__") and name != "position"
    )


def _module_files() -> list[pathlib.Path]:
    """Return every interpreter module, read off the tree."""
    paths = []
    for language in LANGUAGES.values():
        if language.runtime.interpreter is None:
            continue
        module = importlib.import_module(
            f"esolangs.languages.{language.id}.interpreter"
        )
        paths.append(pathlib.Path(inspect.getfile(module)))
    return sorted(paths)


def _is_io_receiver(node: ast.expr) -> bool:
    """Whether ``node`` is the ``io`` object an effect is called through."""
    return (isinstance(node, ast.Name) and node.id == "io") or (
        isinstance(node, ast.Attribute) and node.attr == "io"
    )


def _io_calls(function: ast.FunctionDef, surface: frozenset[str]) -> list[str]:
    """Return the IO effect methods ``function`` calls through an IO receiver."""
    return sorted(
        {
            node.attr
            for node in ast.walk(function)
            if (
                isinstance(node, ast.Attribute)
                and node.attr in surface
                and _is_io_receiver(node.value)
            )
        }
    )


def _reaching_functions() -> dict[tuple[str, str], list[str]]:
    """Return every non-shell function or method that calls into ``IO``."""
    surface = _io_surface()
    owners = _native_io_owners()
    found: dict[tuple[str, str], list[str]] = {}
    for path in _module_files():
        relative = path.relative_to(_INTERPRETERS).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.FunctionDef):
                if node.name in ("run", owners.get(path)):
                    continue
                calls = _io_calls(node, surface)
                if calls:
                    found[(relative, node.name)] = calls
            elif isinstance(node, ast.ClassDef):
                if node.name == "_Machine":
                    continue
                for method in node.body:
                    if not isinstance(method, ast.FunctionDef):
                        continue
                    calls = _io_calls(method, surface)
                    if calls:
                        found[(relative, f"{node.name}.{method.name}")] = calls
    return found


class TestTheSweepCanSee:
    """The detector's own coverage, which the checks below take on trust."""

    def test_every_registered_interpreter_is_walked(self) -> None:
        """The glob reaches every module the registry names."""
        walked = {
            path.relative_to(_INTERPRETERS)
            .as_posix()
            .removesuffix("/__init__.py")
            .removesuffix(".py")
            for path in _module_files()
        }
        registered = {
            pathlib.Path(
                inspect.getfile(
                    importlib.import_module(f"esolangs.languages.{lang.id}.interpreter")
                )
            )
            .relative_to(_INTERPRETERS)
            .as_posix()
            .removesuffix("/__init__.py")
            .removesuffix(".py")
            for lang in LANGUAGES.values()
            if lang.runtime.interpreter
        }
        assert sorted(registered - walked) == []

    def test_the_io_surface_is_not_empty(self) -> None:
        """``IO`` still has effect methods under the names this reads."""
        surface = _io_surface()
        assert {"print_str", "print_char", "print_value", "input_str"} <= surface

    def test_native_shell_names_are_scoped_to_their_module(
        self, tmp_path, monkeypatch
    ) -> None:
        module = importlib.import_module(__name__)
        path = tmp_path / "interpreter.py"
        path.write_text(
            "def run(io): io.print_str('public')\n"
            "def _execute_program(io): io.print_str('native')\n"
            "def _execute(io): io.print_str('instruction')\n"
            "def _advance(io): io.input_char()\n"
        )
        monkeypatch.setattr(module, "_INTERPRETERS", tmp_path)
        monkeypatch.setattr(module, "_module_files", lambda: [path])
        monkeypatch.setattr(
            module, "_native_io_owners", lambda: {path: "_execute_program"}
        )
        assert _reaching_functions() == {
            ("interpreter.py", "_execute"): ["print_str"],
            ("interpreter.py", "_advance"): ["input_char"],
        }


class TestTransitionsDoNotReachIO:
    """The convention itself, pinned in both directions."""

    @pytest.mark.medium
    def test_no_unlisted_module_function_calls_io(self) -> None:
        """Only declared shells and pinned exceptions reach the ports."""
        unexpected = {
            where: calls
            for where, calls in _reaching_functions().items()
            if where not in _may_reach_io()
        }
        assert unexpected == {}

    def test_each_listed_exception_still_reaches_io(self) -> None:
        """The exception list is exact, so it cannot become a stale roster.

        One test over the whole list rather than a case per entry: the list
        is empty today, and an empty parameter set fails collection.
        """
        stale = _may_reach_io() - set(_reaching_functions())
        assert stale == frozenset()


#: A ``raise`` of a bare exception class, or one with no arguments at all.
_BARE_RAISE = re.compile(
    r"^\s*raise (HaltError|ValueError|ProgramError|EOFError)\s*(\(\s*\))?\s*$"
)


def _wordless_halts() -> dict[str, int]:
    """Count the bare raises in every interpreter, keyed by relative path."""
    found: dict[str, int] = {}
    for path in sorted(
        set((_INTERPRETERS / "interpreters").rglob("*.py")) | set(_module_files())
    ):
        hits = sum(
            bool(_BARE_RAISE.match(line))
            for line in path.read_text(encoding="utf-8").splitlines()
        )
        if hits:
            found[str(path.relative_to(_INTERPRETERS))] = hits
    return found


def test_a_bare_halt_still_says_something() -> None:
    """The floor under all of them, so none is ever silent again."""
    assert str(HaltError()) == HaltError.DEFAULT
    assert str(HaltError()).strip()
    # And a real message is not replaced by it.
    assert str(HaltError("the stack is empty")) == "the stack is empty"


def test_no_interpreter_halts_without_saying_why() -> None:
    """A bare ``raise HaltError`` reaches the user as an empty message."""
    found = _wordless_halts()
    assert not found, f"wordless halts: {found} -- give each a message"
    # Pin the regex against samples, so the guard above is not vacuous.
    assert _BARE_RAISE.match("    raise HaltError")
    assert _BARE_RAISE.match("        raise ValueError()")
    assert not _BARE_RAISE.match('    raise HaltError("division by zero")')


def _docstring_issues(path: pathlib.Path, language: str | None) -> list[str]:
    """Return documentation-convention violations for one interpreter."""
    source = path.read_text(encoding="utf-8")
    doc = ast.get_docstring(ast.parse(source)) or ""

    def compact(text: str) -> str:
        """Return a name in comparison form."""
        return re.sub(r"[^a-z0-9]", "", text.lower())

    issues = []
    if len(doc.splitlines()) < 3:
        issues.append("docstring is a bare stub")
    if language is not None and compact(language) not in compact(doc):
        issues.append(f"does not name the language ({language!r})")
    if re.search(r"\.input_(char|str|num)\b", source) and "EOF" not in doc:
        issues.append("reads input but does not document EOF")
    if "raise HaltError" in source and "HaltError" not in doc:
        issues.append("raises HaltError but does not document it")
    # The public name: the runtime turns an interpreter's ValueError into
    # ProgramError, which is what a caller catches.
    if "raise ValueError" in source and not {"ValueError", "ProgramError"} & set(
        re.findall(r"\w+", doc)
    ):
        issues.append("raises ValueError but does not document it")
    if re.search(r"^Implementation:$", doc, re.MULTILINE):
        issues.append("implementation notes belong in comments beside the code")
    if language is not None:
        files = (
            sorted(path.parent.glob("*.py")) if path.name == "__init__.py" else [path]
        )
        package = "\n".join(f.read_text(encoding="utf-8") for f in files)
        # A read at EOF raises unless the language supplies a value there or
        # catches EOFError: to halt (Suffolk), or to do nothing (a
        # ``suppress(EOFError)``, the spelling the linter asks for).
        eof_raises = (
            re.search(r"\.input_(char|str|num)\b", package) is not None
            and not machine_traits(language)["eof_is_a_value"]
            and "except EOFError" not in package
            and "suppress(EOFError)" not in package
        )
        issues += _spec_issues(doc, package, eof_raises=eof_raises)
    return issues


def _spec_issues(doc: str, package: str, *, eof_raises: bool = False) -> list[str]:
    """Return violations of the spec template (``runtime/_template.py``).

    ``package`` is the source of every module in the interpreter's package.
    """
    issues = []
    found = headers(doc)
    names = [name for _, name in found]
    if unknown := [name for name in names if name not in SECTIONS]:
        issues.append(f"sections outside the template: {unknown}")
    known = [name for name in names if name in SECTIONS]
    if known != sorted(set(known), key=SECTIONS.index):
        issues.append(f"sections out of order or repeated: {known}")
    lines = doc.splitlines()
    for i, name in found:
        if i + 1 >= len(lines) or not lines[i + 1].startswith("    "):
            issues.append(f"{name}: body is not indented")
    entries = error_entries(doc)
    if entries - PUBLIC_ERRORS:
        issues.append(f"Errors: names non-public {sorted(entries - PUBLIC_ERRORS)}")
    if "raise HaltError" in package and "HaltError" not in entries:
        issues.append("raises HaltError but Errors: does not list it")
    # A ValueError surfaces as ProgramError.  ArgumentError is still accepted:
    # it covered dialect settings, which run() validated first, until 3.0.0.
    if (
        "raise ValueError" in package
        and not {"ProgramError", "ArgumentError"} & entries
    ):
        issues.append("raises ValueError but Errors: does not list ProgramError")
    if eof_raises and "InputExhaustedError" not in entries:
        issues.append("a read at EOF raises but Errors: omits InputExhaustedError")
    if ".input_num" in package and "ArgumentError" not in entries:
        issues.append("reads numbers but Errors: omits ArgumentError")
    return issues


@pytest.mark.parametrize(
    ("doc", "package", "expected"),
    [
        ("A.\n\nNotes:\n    x", "", "outside the template"),
        ("A.\n\nErrors:\n    HaltError: x\n\nCommands:\n    x", "", "out of order"),
        ("A.\n\nErrors:\nHaltError: x", "", "not indented"),
        ("A.\n\nErrors:\n    ValueError: x", "", "non-public"),
        ("A.\n\nHaltError in prose.", "raise HaltError(x)", "HaltError but"),
        ("A.\n\nErrors:\n    HaltError: x", "raise ValueError(x)", "ProgramError"),
        (
            "A.\n\nErrors:\n    InputExhaustedError: x",
            "io.input_num()",
            "ArgumentError",
        ),
    ],
)
def test_the_spec_check_catches_each_violation(
    doc: str, package: str, expected: str
) -> None:
    """Positive control: each rule fires on a docstring that breaks it."""
    assert any(expected in issue for issue in _spec_issues(doc, package))


def test_the_spec_check_requires_input_exhausted_where_eof_raises() -> None:
    """Positive control for the EOF rule, which the caller decides."""
    issues = _spec_issues("A.\n\nEOF raises.", "", eof_raises=True)
    assert any("InputExhaustedError" in issue for issue in issues)


def test_the_spec_check_passes_the_template_shape() -> None:
    """Negative control: a conforming spec raises nothing."""
    doc = (
        "A.\n\nInput/output:\n    EOF reads 0.\n\nErrors:\n"
        "    ProgramError: x\n    HaltError: y\n    ArgumentError: z"
    )
    package = "raise ValueError\nraise HaltError\nio.input_num()"
    assert _spec_issues(doc, package) == []


@pytest.mark.medium
def test_interpreter_docstrings_follow_the_template() -> None:
    """Every registered interpreter is walked and documents its behavior."""
    names = {
        lang.runtime.interpreter: name
        for name, lang in LANGUAGES.items()
        if lang.runtime.interpreter
    }
    named_paths = {}
    for module, name in names.items():
        path = pathlib.Path(
            inspect.getfile(
                importlib.import_module(f"esolangs.languages.{module}.interpreter")
            )
        )
        assert path.is_file(), module
        named_paths[path] = name
    paths = sorted(set(_module_files()) | set(named_paths))
    failures = {
        path.relative_to(_INTERPRETERS).as_posix(): _docstring_issues(
            path, named_paths.get(path)
        )
        for path in paths
    }
    assert {path: issues for path, issues in failures.items() if issues} == {}


#: The modules an interpreter draws from; a generator's ``random`` is not one.
_RANDOM_SOURCES = {"random", "esolangs.runtime.randomness"}


def _draws_at_random(module: str) -> bool:
    """Whether the interpreter's own files import a randomness source."""
    path = pathlib.Path(
        inspect.getfile(
            importlib.import_module(f"esolangs.languages.{module}.interpreter")
        )
    )
    files = sorted(path.parent.glob("*.py")) if path.name == "__init__.py" else [path]
    for file in files:
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import) and any(
                alias.name in _RANDOM_SOURCES for alias in node.names
            ):
                return True
            if isinstance(node, ast.ImportFrom) and node.module in _RANDOM_SOURCES:
                return True
    return False


@pytest.mark.medium
def test_the_random_flag_matches_the_interpreter() -> None:
    """``random=`` is declared by hand; the interpreter's imports decide it."""
    drawing = {
        name
        for name, lang in LANGUAGES.items()
        if lang.runtime.interpreter and _draws_at_random(lang.runtime.interpreter)
    }
    flagged = {name for name, lang in LANGUAGES.items() if lang.runtime.random}
    assert drawing  # the import scan fires, so an empty diff is not vacuous
    assert {
        "drawing but not random=True": sorted(drawing - flagged),
        "random=True but never drawing": sorted(flagged - drawing),
    } == {"drawing but not random=True": [], "random=True but never drawing": []}


class TestEntryPointConventions:
    """The shared ``__main__`` body stays shared, and declares the right shape."""

    @staticmethod
    def _main_call(path: pathlib.Path) -> ast.Call:
        if path.name == "__init__.py":
            path = path.with_name("__main__.py")
        tree = ast.parse(path.read_text(encoding="utf-8"))
        blocks = [
            node
            for node in tree.body
            if isinstance(node, ast.If)
            and isinstance(node.test, ast.Compare)
            and isinstance(node.test.left, ast.Name)
            and node.test.left.id == "__name__"
        ]
        assert len(blocks) == 1, f"{path.name} has {len(blocks)} __main__ blocks"
        (statement,) = blocks[0].body
        assert isinstance(statement, ast.Expr)
        assert isinstance(statement.value, ast.Call)
        return statement.value

    @pytest.mark.parametrize(
        "path",
        _module_files(),
        ids=lambda path: path.relative_to(_INTERPRETERS).as_posix(),
    )
    def test_the_shape_matches_what_run_accepts(self, path: pathlib.Path) -> None:
        """``text`` goes to a ``str`` parameter, the line shapes to ``list[str]``."""
        if path.name == "__init__.py":
            for entry in (path.parent, path.with_name("__main__.py")):
                assert callable(runpy.run_path(str(entry))["run"])
        call = self._main_call(path)
        assert isinstance(call.func, ast.Name)
        kwargs = {keyword.arg: keyword.value for keyword in call.keywords}
        if call.func.id == "raster_script_main":
            owner, runner = call.args
            assert isinstance(owner, ast.Constant)
            assert isinstance(owner.value, str)
            assert LANGUAGES[owner.value].id == path.relative_to(_INTERPRETERS).parts[1]
            assert ast.unparse(runner) == "run"
            assert not kwargs
            wanted = {"Raster"}
        else:
            assert call.func.id == "script_main"
            assert [ast.unparse(arg) for arg in call.args] == ["run"]
            assert kwargs.keys() <= {"shape", "loader"}
            shape = ast.literal_eval(kwargs.get("shape", ast.Constant(value="text")))
            assert shape in ("text", "keep", "strip")
            owner = resolve(path.relative_to(_INTERPRETERS).parts[1])
            if LANGUAGES[owner].runtime.split:
                assert shape != "keep", f"{owner}: runtime strips line separators"
            loader = kwargs.get("loader")
            wanted = (
                {"str"}
                if loader is None
                else {
                    "raster_source": {"Raster"},
                    "text_source": {"str"},
                    "native_text_source": {"str"},
                    "compressed_text_source": {"str", "CompressedText"},
                }[ast.unparse(loader)]
            )
            if shape != "text":
                assert wanted == {"str"}
                wanted = {"list[str]"}

        tree = ast.parse(path.read_text(encoding="utf-8"))
        run = next(
            node
            for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name == "run"
        )
        annotation = run.args.args[0].annotation
        assert annotation is not None, f"{path.name}: run's source is unannotated"
        # Three interpreters accept either form, so membership rather than
        # equality: the shape has to be among what `run` takes, not the only
        # thing it takes.
        accepted = {part.strip() for part in ast.unparse(annotation).split("|")}
        assert wanted <= accepted, (
            f"{path.name}: script supplies {wanted} but run takes {accepted}"
        )
