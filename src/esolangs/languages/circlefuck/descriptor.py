"""Runtime and compiler capabilities for Circlefuck."""

from esolangs.languages.circlefuck.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

#: An escape is one cell: its digits cannot be split.
_TOKEN = r"\\(?:\d{3}|.)|."


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import GenerationRequest
    from esolangs.generation.wrap import TokenWrapper
    from esolangs.registry._backend import BooleanBackend, Shape, SourceLayout
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.circlefuck.generator", "circlefuck_request"
        ),
        layout=SourceLayout(
            wrap=TokenWrapper(_TOKEN),
        ),
        # A sum, not a tree: a lookup over the essential inputs only.
        shape=Shape.LOOKUP,
    )


LANGUAGE = LanguageDeclaration(
    "Circlefuck",
    RuntimeSpec(
        "circlefuck",
        foreign="comment",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        category="tape_based",
        eof="its input command is a no-op at EOF, as the spec says",
        empty_program="Circlefuck program cannot be empty",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        input_shape="char_stream",
    ),
)
