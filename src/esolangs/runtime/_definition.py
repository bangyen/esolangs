"""Runtime declarations independent of generators, examples and certification."""

from __future__ import annotations

from dataclasses import dataclass, field, fields, replace
from enum import StrEnum
from reprlib import recursive_repr
from typing import TYPE_CHECKING, ClassVar, Literal

if TYPE_CHECKING:
    from esolangs.runtime._capabilities import MachineCapabilities


class SourceKind(StrEnum):
    """The representation an interpreter consumes."""

    TEXT = "text"
    RASTER = "raster"


class SourceLoader(StrEnum):
    """Declared container decoding and file-newline policy."""

    TEXT = "text"
    VERBATIM = "verbatim"
    COMPRESSED = "compressed"
    RASTER = "raster"


@dataclass(frozen=True, slots=True)
class TextSourcePolicy:
    """Lossless UTF-8 text; explicit native adapters trim or append one terminator."""

    kind: ClassVar[SourceKind] = SourceKind.TEXT
    loader: ClassVar[SourceLoader] = SourceLoader.TEXT
    split: ClassVar[bool] = False
    compressed: ClassVar[bool] = False
    file_newline: ClassVar[bool] = True


@dataclass(frozen=True, slots=True)
class LineSourcePolicy(TextSourcePolicy):
    """Decoded text is passed to the interpreter as source lines."""

    split: ClassVar[bool] = True


@dataclass(frozen=True, slots=True)
class VerbatimSourcePolicy(TextSourcePolicy):
    """Preserve every source newline when importing and exporting files."""

    loader: ClassVar[SourceLoader] = SourceLoader.VERBATIM
    file_newline: ClassVar[bool] = False


@dataclass(frozen=True, slots=True)
class CompressedSourcePolicy(TextSourcePolicy):
    """Preserve compressed text storage and use gzip for native exports."""

    loader: ClassVar[SourceLoader] = SourceLoader.COMPRESSED
    compressed: ClassVar[bool] = True


@dataclass(frozen=True, slots=True)
class RasterSourcePolicy:
    """Decode native PNG files into pixels for a raster interpreter."""

    kind: ClassVar[SourceKind] = SourceKind.RASTER
    loader: ClassVar[SourceLoader] = SourceLoader.RASTER
    split: ClassVar[bool] = False
    compressed: ClassVar[bool] = False
    file_newline: ClassVar[bool] = True


type SourcePolicy = (
    TextSourcePolicy
    | LineSourcePolicy
    | VerbatimSourcePolicy
    | CompressedSourcePolicy
    | RasterSourcePolicy
)


@dataclass(frozen=True, slots=True)
class _NativePlan:
    """The execution hooks supported by the same prepared source."""

    interpreter: str | None
    prepare: str
    execute: str


_FOREIGN = frozenset({"comment", "error", "cell", "literal"})


@dataclass(frozen=True)
class RuntimeSpec:
    """Interpreter, source representation and runtime traits."""

    interpreter: str | None = None
    source_policy: SourcePolicy = field(default_factory=TextSourcePolicy, kw_only=True)
    random: bool = False
    #: Seed for reproducible stepping; ordinary runs retain real randomness.
    reproducible_seed: int = 0
    #: What an exhausted read does instead of raising EOFError.
    eof: str = ""
    underfed_raises: bool = False
    #: Whether any program can read stdin. The CLI acquires stdin only if true.
    reads_stdin: bool = field(default=True, kw_only=True)
    #: Error raised when the specification rejects an empty program.
    empty_program: str = ""
    category: str = "other"
    #: Optional standalone runner for runtimes with separate legacy hooks.
    completion_entrypoint: str | None = field(default=None, kw_only=True)
    #: What a character outside the page's commands does: "comment" (no
    #: effect and no step, docs/limitations.md), "error" (an EsolangError when
    #: loaded or reached), "cell" (occupies a position and does nothing
    #: there) or "literal" (the page makes it data).  Checked by
    #: tests/interpreters/test_foreign_characters.py.
    foreign: Literal["comment", "error", "cell", "literal"] = field(kw_only=True)
    #: The page's one-character commands, where a comment language's commands
    #: are characters; generated programs hold nothing else but whitespace.
    commands: str = field(default="", kw_only=True)
    #: Typed preparation hook in the interpreter module.
    machine_preparation: str = field(kw_only=True)

    #: Explicit machine traits and optional debug surface.
    capabilities: MachineCapabilities = field(kw_only=True)

    native_plan: _NativePlan | None = field(default=None, kw_only=True, repr=False)

    def with_native_plan(self) -> RuntimeSpec:
        """Declare that preparation also implements this standalone runner."""
        if self.completion_entrypoint is None:
            raise ValueError("a paired plan needs a standalone runner")
        return replace(
            self,
            native_plan=_NativePlan(
                self.interpreter,
                self.machine_preparation,
                self.completion_entrypoint,
            ),
        )

    @property
    def uses_native_plan(self) -> bool:
        """Whether the original pair of execution hooks is still selected."""
        plan = self.native_plan
        return plan is not None and (
            plan.interpreter == self.interpreter
            and plan.prepare == self.machine_preparation
            and plan.execute == self.completion_entrypoint
        )

    @recursive_repr()
    def __repr__(self) -> str:
        from esolangs.runtime.memory import repr_record

        return repr_record(self, fields(RuntimeSpec))

    def __post_init__(self) -> None:
        """Require lifecycle declarations and valid runtime defaults."""
        if type(self.source_policy) not in (
            TextSourcePolicy,
            LineSourcePolicy,
            VerbatimSourcePolicy,
            CompressedSourcePolicy,
            RasterSourcePolicy,
        ):
            raise ValueError("source must use a declared policy")
        if self.capabilities is None:
            raise TypeError("runtime capabilities must be declared")
        if self.foreign not in _FOREIGN:
            raise ValueError(f"runtime foreign must be one of {sorted(_FOREIGN)}")
        if type(self.commands) is not str or (
            self.commands and self.foreign != "comment"
        ):
            raise ValueError("runtime commands is a string, for comment languages")
        for name in ("machine_preparation", "completion_entrypoint"):
            value = getattr(self, name)
            if name == "completion_entrypoint" and value is None:
                continue
            if (
                not issubclass(type(value), str)
                or not (identifier := str.__str__(value)).isidentifier()
            ):
                raise ValueError(f"runtime {name} must name a declared entry point")
            if type(value) is not str:
                object.__setattr__(self, name, identifier)
        interpreter = self.interpreter
        if interpreter is not None:
            if not issubclass(type(interpreter), str):
                raise ValueError("runtime interpreter must be a string or None")
            if type(interpreter) is not str:
                object.__setattr__(self, "interpreter", str.__str__(interpreter))
        seed = self.reproducible_seed
        if type(seed) is bool or not issubclass(type(seed), int):
            from esolangs.exceptions import ArgumentError
            from esolangs.runtime._validate import _argument_repr

            raise ArgumentError(
                f"reproducible_seed must be an integer, got {_argument_repr(seed)}"
            )
        if type(seed) is not int:
            object.__setattr__(self, "reproducible_seed", int.__int__(seed))

    @property
    def split(self) -> bool:
        """Return the source policy's split."""
        return self.source_policy.split

    @property
    def source_kind(self) -> SourceKind:
        """Return the source policy's source kind."""
        return self.source_policy.kind

    @property
    def compressed_source(self) -> bool:
        """Return the source policy's compressed source."""
        return self.source_policy.compressed

    @property
    def source_loader(self) -> SourceLoader:
        """Return the source policy's source loader."""
        return self.source_policy.loader

    @property
    def file_newline(self) -> bool:
        """Return the source policy's file newline."""
        return self.source_policy.file_newline
