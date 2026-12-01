"""Runtime and compiler capabilities for pd.NA."""

from esolangs.languages.pd_na.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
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
            "esolangs.languages.pd_na.generator", "pd_na_request"
        ),
        layout=SourceLayout(
            no_wrap="a break between a command and its two hex digits drops them",
        ),
    )


LANGUAGE = LanguageDeclaration(
    "Pd.NA",
    RuntimeSpec(
        "pd_na",
        category="tape_based",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        eof="``,`` at EOF stores NA",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(input_shape="char_stream"),
)
