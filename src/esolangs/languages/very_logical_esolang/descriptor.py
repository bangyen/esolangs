"""Runtime and compiler capabilities for Very logical esolang."""

from esolangs.languages.very_logical_esolang.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import GenerationRequest
    from esolangs.generation.wrap import wrap_chars
    from esolangs.registry._backend import BooleanBackend, SourceLayout
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.very_logical_esolang.generator",
            "very_logical_esolang_request",
        ),
        layout=SourceLayout(wrap=wrap_chars),
    )


LANGUAGE = LanguageDeclaration(
    "Very logical esolang",
    RuntimeSpec(
        "very_logical_esolang",
        foreign="error",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        eof="? x y continues as I",
        category="other",
        empty_program="a Very logical esolang program needs at least one combinator",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(input_shape="char_stream"),
)
