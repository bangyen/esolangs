"""Runtime and compiler capabilities for Minsky Swap."""

from esolangs.languages.minsky_swap.lifecycle import CAPABILITIES
from esolangs.registry._contracts import DECIMAL, BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import BalanceRequest, GenerationRequest
    from esolangs.generation.template import TemplateLayout
    from esolangs.registry._backend import BooleanBackend, Shape, TemplateSpec
    from esolangs.registry._functions import FunctionRef
    from esolangs.registry._operations import OperationRef

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, TemplateLayout](
            "esolangs.languages.minsky_swap.generator", "minsky_swap_request"
        ),
        layout_width=True,
        same_layout=FunctionRef(
            "esolangs.languages.minsky_swap.generator",
            "_same_layout",
            ("template", "plain", "_layout"),
        ),
        # Each input adds its weight; a ``~`` cascade picks one of two leaves.
        shape=Shape.LOOKUP,
        balance=OperationRef[BalanceRequest, TemplateLayout](
            "esolangs.languages.minsky_swap.generator", "minsky_swap_balance_request"
        ),
        no_wrap="only line 1 is code; line 2 gives its numeric jump distances",
        template=TemplateSpec(
            setters=FunctionRef(
                "esolangs.languages.minsky_swap.generator",
                "minsky_swap_setters",
                ("template", "n"),
            )
        ),
    )


LANGUAGE = LanguageDeclaration(
    "Minsky Swap",
    RuntimeSpec(
        "minsky_swap",
        reads_stdin=False,
        category="register_based",
        foreign="comment",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_mode="dump",
        answer_pattern=rf"\ARegister 1: {DECIMAL}\nRegister 2: \[([01])\]\Z",
        answer_values=("0", "1"),
        note="Minsky Swap has no output instruction and dumps its "
        "registers at halt, the one under the register pointer bracketed; "
        "the answer is the second one, where every program ends the pointer",
    ),
    example=Example(expected="Register 1: 0\nRegister 2: [0]"),
)
