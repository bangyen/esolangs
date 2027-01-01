"""Runtime and compiler capabilities for Jumpless Language."""

from esolangs.languages.jumpless_language.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import GenerationRequest
    from esolangs.registry._backend import BooleanBackend, Shape
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.jumpless_language.generator",
            "jumpless_language_request",
        ),
        layout_width=False,
        no_wrap="a line is an instruction; a break renumbers every one after it",
        # No branch: the table is cells, indexed by arithmetic, not a tree.
        shape=Shape.LOOKUP,
    )


LANGUAGE = LanguageDeclaration(
    "Jumpless Language",
    RuntimeSpec(
        "jumpless_language",
        category="register_based",
        foreign="error",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        input_shape="char_stream",
        note="Characters 0/1 encode inputs; Input reads each one.",
    ),
)
