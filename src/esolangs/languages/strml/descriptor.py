"""Runtime and compiler capabilities for StrML."""

from esolangs.languages.strml.lifecycle import CAPABILITIES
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
            "esolangs.languages.strml.generator", "strml_request"
        ),
        layout=SourceLayout(
            no_wrap="the first line is the base, and a newline in the Actions "
            "writes itself",
        ),
    )


LANGUAGE = LanguageDeclaration(
    "StrML",
    RuntimeSpec(
        "strml",
        category="other",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        eof="the whole input is the immutable input string; an index past it "
        "reads the null character",
        empty_program="a StrML program starts with its base line",
    ),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(input_shape="char_stream"),
)
