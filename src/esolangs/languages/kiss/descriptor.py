"""Runtime and compiler capabilities for Kiss."""

from esolangs.languages.kiss.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import GenerationRequest
    from esolangs.generation.wrap import TokenWrapper
    from esolangs.registry._backend import BooleanBackend, SourceLayout
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.kiss.generator", "kiss_request"
        ),
        layout=SourceLayout(
            # Whitespace is ignored; an innermost group like ``(KK)`` stays on one line.
            wrap=TokenWrapper(r"\([^()]*\)|[\s\S]"),
        ),
    )


LANGUAGE = LanguageDeclaration(
    "Kiss",
    RuntimeSpec(
        "kiss",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        category="other",
        empty_program="a Kiss program needs at least one combinator",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(input_shape="char_stream"),
)
