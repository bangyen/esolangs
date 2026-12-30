"""Runtime and compiler capabilities for INTERCAL."""

from esolangs.languages.intercal.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

PAIR = ("0", "1")


TEMPLATE_CHAR = "@"


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import BalanceRequest, GenerationRequest
    from esolangs.registry._backend import (
        BooleanBackend,
        ConstructedLayout,
        Shape,
    )
    from esolangs.registry._functions import FunctionRef
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.intercal.generator", "intercal_request"
        ),
        layout=ConstructedLayout(
            same_layout=FunctionRef(
                "esolangs.languages.intercal.generator",
                "_same_layout",
                ("template", "plain", "_layout"),
            ),
            balance=OperationRef[BalanceRequest, Program](
                "esolangs.languages.intercal.generator", "intercal_balance_request"
            ),
        ),
        # Every sixteen answers are a literal, whatever they say.
        shape=Shape.LOOKUP,
    )


LANGUAGE = LanguageDeclaration(
    "INTERCAL",
    RuntimeSpec(
        "intercal",
        category="variable_based",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        random=True,
        empty_program="INTERCAL program is insufficiently or excessively polite (E099)",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        # "WRITE IN (input, using digits spelled out as words)": a line a bit.
        alphabet=("ZERO", "ONE"),
        answer_pattern=r"^(I|V)\n$",
        answer_values=("I", "V"),
        note="INTERCAL READ OUT prints #0$'a'$#1, 1 or 5: I for 0, V for 1",
    ),
    example=Example(expected="I\n"),
)
