"""Runtime and compiler capabilities for Bruijndejx."""

from esolangs.languages.bruijndejx.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

#: Past 51 shared residuals, from eleven inputs, a name has two characters.
_TOKEN = r"[A-Za-z_][A-Za-z_0-9']*|[\s\S]"


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import GenerationRequest
    from esolangs.generation.wrap import TokenWrapper
    from esolangs.registry._backend import BooleanBackend, SourceLayout
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.bruijndejx.generator", "bruijndejx_request"
        ),
        layout=SourceLayout(
            wrap=TokenWrapper(_TOKEN),
        ),
    )


LANGUAGE = LanguageDeclaration(
    "Bruijndejx",
    RuntimeSpec(
        "bruijndejx",
        category="other",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        eof="? continues with its third argument",
        empty_program="a program needs a declaration to run",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        input_shape="char_stream",
    ),
)
