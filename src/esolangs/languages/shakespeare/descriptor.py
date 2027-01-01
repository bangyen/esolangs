"""Runtime and compiler capabilities for Shakespeare."""

from esolangs.languages.shakespeare.lifecycle import CAPABILITIES
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import GenerationRequest
    from esolangs.registry._backend import BooleanBackend, Shape, SourceLayout
    from esolangs.registry._functions import FunctionRef
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.shakespeare.generator", "shakespeare_request"
        ),
        layout=SourceLayout(
            wrap=FunctionRef(
                "esolangs.languages.shakespeare.wrapping",
                "_shakespeare",
                ("program", "width"),
            ),
            wrap_balance=FunctionRef(
                "esolangs.languages.shakespeare.wrapping",
                "_balance_shakespeare",
                ("program",),
            ),
        ),
        shape=Shape.LOOKUP,
    )


LANGUAGE = LanguageDeclaration(
    "Shakespeare",
    RuntimeSpec(
        "shakespeare",
        foreign="error",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        category="stack_based",
        empty_program="Shakespeare line 1: empty play",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
)
