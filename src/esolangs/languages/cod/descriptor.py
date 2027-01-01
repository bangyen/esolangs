"""Runtime and compiler capabilities for COD."""

from esolangs.languages.cod.lifecycle import CAPABILITIES
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import GenerationRequest
    from esolangs.registry._backend import BooleanBackend, SourceLayout
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.cod.generator", "cod_request"
        ),
        layout=SourceLayout(
            no_wrap="a newline adds a grid row and moves every vertical path",
            grid=True,
        ),
    )


LANGUAGE = LanguageDeclaration(
    "COD",
    RuntimeSpec(
        "cod",
        category="grid_based",
        foreign="error",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
)
