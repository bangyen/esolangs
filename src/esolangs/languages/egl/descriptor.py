"""Runtime and compiler capabilities for EGL."""

from esolangs.languages.egl.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import BalanceRequest, GenerationRequest
    from esolangs.registry._backend import BooleanBackend, ConstructedLayout, Shape
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.egl.generator", "egl_request"
        ),
        layout=ConstructedLayout(
            balance=OperationRef[BalanceRequest, Program](
                "esolangs.languages.egl.generator", "egl_balance_request"
            ),
        ),
        # Not a tree: the table painted on grid cells, walked to by weighted guards.
        shape=Shape.LOOKUP,
    )


LANGUAGE = LanguageDeclaration(
    "EGL",
    RuntimeSpec(
        "egl",
        foreign="comment",
        commands="0123456789,:><^v_|%+-x=#()",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        category="grid_based",
        empty_program="EGL program must begin with 'width,height:'",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        input_shape="char_stream",
    ),
)
