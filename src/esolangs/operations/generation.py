"""Generate explicit program artifacts."""

from collections.abc import Callable
from dataclasses import replace
from typing import cast

from esolangs._dialect import DialectSchema, Scalar
from esolangs.artifacts import (
    Artifact,
    ProgramArtifact,
    TemplateArtifact,
    bind_catalog,
)
from esolangs.compressed import CompressedText, _freeze_compressed
from esolangs.exceptions import (
    ArgumentError,
    GeneratorCapError,
    ProgramError,
)
from esolangs.generation._template_layout import (
    _balance_template,
    _structured_template,
    _template_bindings,
    _wrap_template_layout,
)
from esolangs.generation._template_replay import TemplateProbes
from esolangs.generation.grid import grid_width
from esolangs.generation.helpers import check_table_text
from esolangs.generation.reflow import _layout_compressed, balance_program, wrap_program
from esolangs.generation.requests import (
    BalanceRequest,
    GeneratedProgram,
    GenerationRequest,
    Options,
    call_backend,
)
from esolangs.generation.template import TemplateLayout
from esolangs.raster import Raster
from esolangs.registry import (
    SourceKind,
)
from esolangs.registry._backend import BooleanBackend
from esolangs.registry._catalog import Catalog
from esolangs.runtime._validate import (
    _has_backing_type,
    check_flag,
    check_scale,
    check_width,
)
from esolangs.runtime.source_hints import with_hint
from esolangs.settings import (
    DialectSettings,
    _settings_for,
    dialect_options,
)


def generate(
    language: str,
    truth_table: str,
    *,
    width: int | None = None,
    balance: bool = False,
    scale: int | None = None,
    settings: DialectSettings | None = None,
    catalog: "Catalog | None" = None,
) -> Artifact:
    """Return an immutable artifact that computes ``truth_table``.

    Generators that read stdin return a ``ProgramArtifact``. Generators that
    embed inputs in source return a ``TemplateArtifact`` with one placeholder
    run per input. Each run uses ``$`` or the language's marker and has the
    same length as its replacement. Use ``template.fill(bits)`` or
    ``Language(language).instantiate(template, bits)`` before calling ``run``.
    Artifacts retain the language, source and settings, plus the raster
    scale when applicable.

    Args:
        truth_table: Binary string of length ``2**n``, MSB first.
        width: A layout request (``describe(language).width_effect``):
            it does nothing where newlines are semantic, or where the default
            already fits and sets its inputs as the layout does, and a token
            longer than the width still overruns it.
            A template wraps with each run kept whole, so every row breaks in
            the same places.
        balance: Pick the supported layout fitting the smallest on-screen
            square: text minimizes max(columns, 2 * rows), a character cell
            being about twice as tall as wide, then source length, then
            width.  A raster minimizes max(width, height) in pixels, then
            pixel area, then width.  Excludes ``width``.
        scale: Replicate pixels after layout for runtimes supporting raster
            scaling. None and 1 keep the native size.
        settings: Dialect choices from ``describe(language).dialect_settings``.

    Raises:
        UnknownLanguageError: ``language`` is not registered.
        TruthTableError: ``truth_table`` is not a binary string of length
            ``2**n``.
        ArgumentError: The language has no Boolean generator (``esolangs list
            --details`` marks it ``int``), or an option is invalid or combined
            with one it excludes (``balance`` with ``width``, a scale above 1
            for a runtime that does not support raster scaling).
        GeneratorCapError: The table exceeds the generator's cap
            (``describe(language).generator_max_inputs`` and
            ``.generator_restrictions``).
        ProgramError: The backend returned an incompatible source type.
    """
    from esolangs.registry._catalog import get_catalog

    catalog = get_catalog(catalog)
    options = dialect_options(language, settings, catalog=catalog)
    resolved = catalog.resolve(language)
    artifact = _generate_checked(
        resolved,
        truth_table,
        options,
        settings,
        width=width,
        balance=balance,
        scale=scale,
        catalog=catalog,
    )
    return bind_catalog(artifact, catalog)


def _generate_checked(
    resolved: str,
    truth_table: str,
    options: dict[str, Scalar],
    settings: DialectSettings | None,
    *,
    width: int | None,
    balance: bool,
    scale: int | None,
    catalog: Catalog,
) -> Artifact:
    """Generate after explicit choices have been validated once."""
    settings = _generation_settings(resolved, options, settings, catalog=catalog)
    artifact = _generate(
        resolved,
        truth_table,
        options,
        settings,
        width=width,
        balance=balance,
        scale=scale,
        catalog=catalog,
    )
    if isinstance(artifact, TemplateArtifact):
        return replace(artifact, generation_width=width, generation_balance=balance)
    return artifact


def _generation_settings(
    name: str,
    options: dict[str, Scalar],
    settings: DialectSettings | None,
    *,
    catalog: Catalog,
) -> DialectSettings | None:
    """Retain all choices used to generate the source, validating added defaults."""
    schema = catalog.languages[name].runtime.dialect_schema
    if schema is not None and (choices := schema.defaults | options) != options:
        return _settings_for(name, choices, catalog=catalog)
    return settings


def _generate(
    resolved: str,
    truth_table: str,
    options: dict[str, Scalar],
    settings: DialectSettings | None,
    *,
    width: int | None = None,
    balance: bool = False,
    scale: int | None = None,
    catalog: Catalog,
    probes: TemplateProbes | None = None,
) -> Artifact:
    """Render with validated dialect choices, including during layout probes."""
    lang = catalog.languages[resolved]
    schema = lang.runtime.dialect_schema
    check_flag(balance, "balance")
    if scale is not None:
        scale = check_scale(scale)
    if scale not in (None, 1):
        if lang.runtime.source_kind is not SourceKind.RASTER:
            raise with_hint(
                ArgumentError("scale is only supported for raster generators"),
                "omit scale for text languages; apply it only to raster source",
            )
        if not lang.runtime.capabilities.supports_scale:
            raise with_hint(
                ArgumentError(f"{resolved} does not support raster scaling"),
                "omit scale or use scale=1 to keep the native size",
            )
        artifact = cast(
            ProgramArtifact[Raster],
            _generate(
                resolved,
                truth_table,
                options,
                settings,
                width=width,
                balance=balance,
                catalog=catalog,
                probes=probes,
            ),
        )
        # Materialize the base so upscaled() checks the pixel limit now, not
        # at the first pickle, dump or run.
        base = artifact.source
        _ = base.rows
        assert scale is not None
        return replace(artifact, source=base.upscaled(scale), scale=scale)
    if balance and width is not None:
        raise with_hint(
            ArgumentError("balance and width are mutually exclusive"),
            (
                "omit width when balance=True, or disable "
                "balance when choosing a fixed width"
            ),
        )
    backend = lang.backend
    if backend is None:
        # The language reads input but cannot meet the generator's size contract.
        raise ArgumentError(
            f"{resolved} has no boolean generator under this repository's "
            f"generator contracts. `esolangs list --details` marks it 'int'"
        )
    truth_table = check_table_text(truth_table)
    if balance and not backend.balances_natively:
        return _generate_balanced(
            resolved, truth_table, options, settings, catalog=catalog, probes=probes
        )
    width = check_width(width)
    request = GenerationRequest(
        truth_table, None, _backend_options(schema, options), balance=balance
    )
    inputs = request.truth_table.arity
    backend.check_arity(resolved, inputs)

    def pairs(program: GeneratedProgram) -> object:
        if backend.template is None or not _has_backing_type(program, TemplateLayout):
            return None
        return _template_bindings(program, lang.id, resolved, inputs, catalog, probes)

    generated, request, wrap_width = _build(backend, request, width, probes, pairs)
    if _has_backing_type(generated, TemplateLayout):
        if backend.template is None or lang.runtime.source_kind is SourceKind.RASTER:
            raise ProgramError(
                f"{resolved}'s generator returned an undeclared template"
            )
        generation_width = request.width
        if wrap_width is not None and backend.layout.wrap is not None:
            generated = _wrap_template_layout(
                generated,
                wrap_width,
                backend.layout.wrap,
                name=resolved,
                char=backend.template.char,
            )
            generation_width = wrap_width
        return _structured_template(
            generated,
            lang.id,
            resolved,
            inputs,
            settings,
            catalog,
            probes=probes,
            generation_width=generation_width,
        )
    if lang.runtime.source_kind is SourceKind.RASTER:
        if not _has_backing_type(generated, Raster):
            raise ProgramError(f"{resolved}'s generator did not return a Raster")
        return ProgramArtifact(
            generated,
            resolved,
            settings=settings,
            scale=1 if lang.runtime.capabilities.supports_scale else None,
            input_arity=inputs,
        )
    if backend.template is not None:
        raise ProgramError(f"{resolved}'s template generator did not return slots")
    if _has_backing_type(generated, CompressedText):
        return ProgramArtifact(
            _layout_compressed(generated, lang.id, wrap_width, catalog=catalog),
            resolved,
            settings=settings,
            input_arity=inputs,
        )
    if not _has_backing_type(generated, str):
        raise ProgramError(f"{resolved}'s generator did not return text")
    text = str.__str__(generated)
    program = wrap_program(text, lang.id, wrap_width, catalog=catalog)
    return ProgramArtifact(program, resolved, settings=settings, input_arity=inputs)


def _build(
    backend: BooleanBackend,
    request: GenerationRequest,
    width: int | None,
    probes: TemplateProbes | None,
    pairs: Callable[[GeneratedProgram], object],
) -> tuple[GeneratedProgram, GenerationRequest, int | None]:
    """Return the program, the request it answers and the width left to wrap to.

    The default is the answer where it fits, or where a layout made for the
    width is no narrower: that one may be longer.  A default whose inputs are
    set otherwise than the layout's gives way, so a width has one pair for every
    table (Minsky Swap: ``**``/``++`` where it is unrolled).
    """

    def build(request: GenerationRequest) -> GeneratedProgram:
        if probes is None:
            return call_backend(backend.generate, request)
        return probes.generate(backend.generate, request)

    if width is None or not backend.layout.constructs_width:
        program = build(request)
        fits = width is not None and _columns(program) <= width
        return program, request, None if fits else width
    try:
        default = build(request)
    except GeneratorCapError:
        # A renderer may take a table only at an explicit width.
        default = None
    fits = default is not None and _columns(default) <= width
    if fits and not _has_backing_type(default, TemplateLayout):
        assert default is not None
        return default, request, None
    laid_out = replace(request, width=width)
    program = build(laid_out)
    if (
        default is not None
        and (fits or _columns(program) >= _columns(default))
        and pairs(default) == pairs(program)
    ):
        return default, request, None
    return program, laid_out, None


def _columns(program: GeneratedProgram) -> int:
    """Return the length of a generated program's widest row, 0 for no program."""
    if _has_backing_type(program, CompressedText):
        # Streamed: the plain text may be past its cap.
        widest = row = 0
        for chunk in program.chunks():
            first, *rest = chunk.split("\n")
            row += len(first)
            for piece in rest:
                widest, row = max(widest, row), len(piece)
        return max(widest, row)
    if _has_backing_type(program, Raster):
        return program.dimensions[0]
    # A malformed template has no columns; the caller's checks name what is wrong.
    text = program.source if _has_backing_type(program, TemplateLayout) else program
    return grid_width(text) if _has_backing_type(text, str) else 0


def _backend_options(
    schema: DialectSchema | None, options: dict[str, Scalar]
) -> Options:
    """Return complete choices for the selected backend request."""
    return Options(
        tuple(((schema.defaults if schema is not None else {}) | options).items())
    )


def _generate_balanced(
    name: str,
    truth_table: str,
    options: dict[str, Scalar],
    settings: DialectSettings | None,
    *,
    catalog: Catalog,
    probes: TemplateProbes | None = None,
) -> Artifact:
    """Return ``generate(..., balance=True)``: the default, rebuilt squarest."""
    default = _generate(
        name, truth_table, options, settings, catalog=catalog, probes=probes
    )
    source = default.source
    inputs = len(truth_table).bit_length() - 1
    lang = catalog.languages[name]
    backend = lang.backend
    assert backend is not None  # the default was generated above
    balancer = backend.layout.balance
    choices = _backend_options(lang.runtime.dialect_schema, options)
    if isinstance(source, CompressedText):
        assert isinstance(default, ProgramArtifact)
        if balancer is None:
            balanced = _layout_compressed(
                source, lang.id, balance=True, catalog=catalog
            )
        else:
            result = call_backend(
                balancer,
                BalanceRequest(truth_table, source, choices),
            )
            if _has_backing_type(result, CompressedText):
                balanced = _freeze_compressed(result)._inherit_limits(source.limits)  # noqa: SLF001
            elif _has_backing_type(result, str) and not lang.runtime.compressed_source:
                balanced_text = str.__str__(result)
                if len(balanced_text) == len(source):
                    offset = 0
                    for chunk in source.chunks():
                        if not balanced_text.startswith(chunk, offset):
                            break
                        offset += len(chunk)
                    else:
                        return default
                balanced = CompressedText.from_chunks(
                    (balanced_text,), limits=source.limits
                )
            else:
                raise ProgramError(f"{name}'s balancer did not return CompressedText")
        return replace(default, source=balanced)
    if isinstance(source, Raster):
        assert isinstance(default, ProgramArtifact)
        if balancer is None:
            return default
        result = call_backend(
            balancer,
            BalanceRequest(truth_table, source, choices),
        )
        if not _has_backing_type(result, Raster):
            raise ProgramError(f"{name}'s balancer did not return a Raster")
        return replace(default, source=result)
    if balancer is not None:
        balance_source: GeneratedProgram = source
        if isinstance(default, TemplateArtifact):
            balance_source = TemplateLayout(
                default.source, default.spans, default.bindings.setters
            )
        text = call_backend(
            balancer,
            BalanceRequest(truth_table, balance_source, choices),
        )
        if _has_backing_type(text, TemplateLayout) and isinstance(
            default, TemplateArtifact
        ):
            return _structured_template(
                text,
                lang.id,
                name,
                default.bindings.inputs,
                settings,
                catalog,
                probes=probes,
            )
        if isinstance(default, TemplateArtifact):
            raise ProgramError(f"{name}'s template balancer did not return slots")
        if not _has_backing_type(text, str):
            raise ProgramError(f"{name}'s balancer did not return text")
        return ProgramArtifact(text, name, settings=settings, input_arity=inputs)
    if isinstance(default, TemplateArtifact):
        return _balance_template(
            default,
            name,
            wrapper=None
            if backend.layout.wrap_balance is not None
            else backend.layout.wrap,
        )
    return ProgramArtifact(
        balance_program(source, lang.id, catalog=catalog),
        name,
        settings=settings,
        input_arity=inputs,
    )
