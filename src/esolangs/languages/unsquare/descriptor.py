"""Runtime and compiler capabilities for Unsquare."""

from esolangs.languages.unsquare.lifecycle import CAPABILITIES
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
            "esolangs.languages.unsquare.generator", "unsquare_request"
        ),
        layout=SourceLayout(
            wrap=wrap_chars,
        ),
        # Ships a stored table where shorter, which shares no repeated block.
        shape=Shape.REDUCING,
    )


LANGUAGE = LanguageDeclaration(
    "Unsquare",
    RuntimeSpec(
        "unsquare",
        foreign="comment",
        commands="OIAS+-xPoi><",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        category="stack_based",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        input_shape="char_stream",
    ),
)
