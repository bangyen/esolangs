"""Runtime and compiler capabilities for Turing Code."""

from esolangs.languages.turing_code.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

PAIR = ("0", "1")
#: Not a digit, quote, comma or bracket of the tape list; generated
#: programs never read input.
TEMPLATE_CHAR = "?"


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import BalanceRequest, GenerationRequest
    from esolangs.generation.template import TemplateLayout
    from esolangs.registry._backend import (
        BooleanBackend,
        Shape,
        SourceLayout,
        TemplateSpec,
    )
    from esolangs.registry._operations import OperationRef

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, TemplateLayout](
            "esolangs.languages.turing_code.generator", "turing_code_request"
        ),
        layout=SourceLayout(
            no_wrap="a break inside a number, string or name{ is a different token",
            balance=OperationRef[BalanceRequest, TemplateLayout](
                "esolangs.languages.turing_code.generator",
                "turing_code_balance_request",
            ),
        ),
        template=TemplateSpec(pair=PAIR, char=TEMPLATE_CHAR),
        # Not a tree: the table lies on the tape, halved per input.
        shape=Shape.LOOKUP,
    )


LANGUAGE = LanguageDeclaration(
    "Turing Code",
    RuntimeSpec(
        "turing_code",
        category="tape_based",
        foreign="error",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        # "If you do not write one, the interpreter will report an error!"
        empty_program="Turing Code needs the !!DTM header first",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_mode="dump",
        answer_pattern=r"\A(\[1\]|\[2\])\Z",
        answer_values=("[1]", "[2]"),
        note="Inputs are tape cells 0 or 1; the halted tape prints [2] for "
        "one, [1] for zero: both nonzero, as the printed tape drops blank "
        "ends, and one width, as the inputs are",
    ),
    example=Example(expected="[1]"),
)
