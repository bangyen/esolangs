"""Runtime and compiler capabilities for Bruijndejx."""

from esolangs.languages.bruijndejx.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

#: An index past 9 has two digits; every name is one letter.
_TOKEN = r"[0-9]+|[\s\S]"


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import GenerationRequest
    from esolangs.generation.wrap import TokenWrapper
    from esolangs.registry._backend import BooleanBackend, Shape, SourceLayout
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.bruijndejx.generator", "bruijndejx_request"
        ),
        layout=SourceLayout(
            wrap=TokenWrapper(_TOKEN),
        ),
        # A list of answers or of states.
        shape=Shape.REDUCING,
    )


LANGUAGE = LanguageDeclaration(
    "Bruijndejx",
    RuntimeSpec(
        "bruijndejx",
        category="other",
        foreign="error",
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
