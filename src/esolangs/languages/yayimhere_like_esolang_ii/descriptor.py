"""Runtime and Boolean backend for Yayimhere-like esolang II."""

from dataclasses import dataclass

from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    LanguageDeclaration,
)
from esolangs.runtime._capabilities import DebugSpec, MachineCapabilities
from esolangs.runtime._definition import RuntimeSpec


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import GenerationRequest
    from esolangs.generation.wrap import wrap_chars
    from esolangs.registry._backend import BooleanBackend, Shape, SourceLayout
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        layout=SourceLayout(wrap=wrap_chars),
        # A picker halves the stored pairs or codes; no input selects a branch.
        shape=Shape.LOOKUP,
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.yayimhere_like_esolang_ii.generator",
            "yayimhere_like_esolang_ii_request",
        ),
    )


@dataclass(frozen=True)
class _Declaration(LanguageDeclaration):
    _wiki_title = (
        'Yayimhere-like esolang II: the creature named "you are all destined '
        'for eternal damnation" (aka greg) strikes back!'
    )


LANGUAGE = _Declaration(
    "Yayimhere-like esolang II",
    RuntimeSpec(
        "yayimhere_like_esolang_ii",
        category="other",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=MachineCapabilities(
            debug=DebugSpec(ip="ip", ip_shape="opaque", views=("exit_code",)),
            eof_is_a_value=True,
        ),
        eof="repeats Church numeral 257",
        empty_program="expected one expression",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(alphabet=("0", "1"), input_shape="char_stream"),
)
