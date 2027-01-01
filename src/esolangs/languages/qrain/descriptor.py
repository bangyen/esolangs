"""Runtime and compiler capabilities for Qrain."""

from esolangs.languages.qrain.lifecycle import CAPABILITIES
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
    from esolangs.registry._backend import BooleanBackend, Shape, SourceLayout
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.qrain.generator", "qrain_request"
        ),
        layout=SourceLayout(
            wrap=wrap_chars,
        ),
        # A strip or a word of answers and a state walk, no tree.
        shape=Shape.REDUCING,
    )


LANGUAGE = LanguageDeclaration(
    "Qrain",
    RuntimeSpec(
        "qrain",
        foreign="comment",
        commands="<>+-.,[]",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        category="queue_based",
        eof="EOF supplies byte 0",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(input_shape="char_stream"),
)
