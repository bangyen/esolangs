"""Runtime and compiler capabilities for 1-866-025-4037."""

from esolangs.languages.one_866_025_4037.lifecycle import CAPABILITIES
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
            "esolangs.languages.one_866_025_4037.generator",
            "one_866_025_4037_request",
        ),
        layout=SourceLayout(
            wrap=wrap_chars,
        ),
    )


LANGUAGE = LanguageDeclaration(
    "1-866-025-4037",
    RuntimeSpec(
        "one_866_025_4037",
        foreign="error",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        category="other",
        empty_program="a 1-866-025-4037 program needs at least one combinator",
        eof="? returns neither argument, so the run halts",
    ).with_native_plan(),
    id="one_866_025_4037",
    backend=DeferredBackend(_backend),
    contract=BooleanContract(input_shape="char_stream"),
)
