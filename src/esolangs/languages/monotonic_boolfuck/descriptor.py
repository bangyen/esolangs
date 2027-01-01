"""Runtime and compiler capabilities for Monotonic Boolfuck."""

from esolangs.languages.monotonic_boolfuck.lifecycle import CAPABILITIES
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
            "esolangs.languages.monotonic_boolfuck.generator",
            "monotonic_boolfuck_request",
        ),
        layout=SourceLayout(
            wrap=wrap_chars,
        ),
        # Ships a stored table where shorter, which shares no repeated block.
        shape=Shape.REDUCING,
    )


LANGUAGE = LanguageDeclaration(
    "Monotonic Boolfuck",
    RuntimeSpec(
        "monotonic_boolfuck",
        category="tape_based",
        eof="EOF supplies zero bits",
        foreign="comment",
        commands="1<>[],;",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(input_shape="char_stream"),
)
