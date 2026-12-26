"""Runtime and compiler capabilities for Dimensional."""

from esolangs.languages.dimensional.lifecycle import CAPABILITIES
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import BalanceRequest, GenerationRequest
    from esolangs.generation.wrap import _dimensional
    from esolangs.registry._backend import BooleanBackend, ConstructedLayout, Shape
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.dimensional.generator", "dimensional_request"
        ),
        layout=ConstructedLayout(
            wrap=_dimensional,
            balance=OperationRef[BalanceRequest, Program](
                "esolangs.languages.dimensional.generator",
                "dimensional_balance_request",
            ),
        ),
        # Its tree inlines both children, so nothing is shared; ignored inputs
        # are dropped before any route.
        shape=Shape.REDUCING,
    )


LANGUAGE = LanguageDeclaration(
    "Dimensional",
    RuntimeSpec(
        "dimensional",
        category="tape_based",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
)
