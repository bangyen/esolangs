"""Runtime and compiler capabilities for Smallfuck."""

from esolangs.languages.smallfuck.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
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
    from esolangs.generation.wrap import wrap_chars
    from esolangs.registry._backend import (
        BooleanBackend,
        ConstructedLayout,
        TemplateSpec,
    )
    from esolangs.registry._functions import FunctionRef
    from esolangs.registry._operations import OperationRef

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, TemplateLayout](
            "esolangs.languages.smallfuck.generator", "smallfuck_request"
        ),
        layout=ConstructedLayout(
            same_layout=FunctionRef(
                "esolangs.languages.smallfuck.generator",
                "_same_layout",
                ("template", "plain", "_layout"),
            ),
            wrap=wrap_chars,
            balance=OperationRef[BalanceRequest, TemplateLayout](
                "esolangs.languages.smallfuck.generator", "smallfuck_balance_request"
            ),
        ),
        template=TemplateSpec(pair=("x", "*")),
    )


LANGUAGE = LanguageDeclaration(
    "Smallfuck",
    RuntimeSpec(
        "smallfuck",
        reads_stdin=False,
        category="tape_based",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    example=Example(expected="Tape: [0] 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0"),
    contract=BooleanContract(
        answer_mode="dump",
        answer_pattern=r"\ATape:[ 01]*\[([01])\]",
        note="Smallfuck defines no I/O; this implementation prints the final "
        "tape, the cell under the pointer in brackets, and the program halts "
        "with the pointer on the answer",
    ),
)
