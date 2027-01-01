"""Runtime and compiler capabilities for Vertical bar."""

from esolangs.languages.vertical_bar.lifecycle import CAPABILITIES
from esolangs.registry._contracts import DECIMAL, BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

#: An input is a write of its bit.
PAIR = ("0", "1")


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
            "esolangs.languages.vertical_bar.generator", "vertical_bar_request"
        ),
        layout=SourceLayout(
            no_wrap="a newline adds a row to the grid",
            balance=OperationRef[BalanceRequest, TemplateLayout](
                "esolangs.languages.vertical_bar.generator",
                "vertical_bar_balance_request",
            ),
        ),
        # Not a tree: a table on the tape, read at the inputs' weighted offset.
        shape=Shape.LOOKUP,
        template=TemplateSpec(pair=PAIR),
    )


LANGUAGE = LanguageDeclaration(
    "Vertical bar",
    RuntimeSpec(
        "vertical_bar",
        reads_stdin=False,
        category="grid_based",
        # The counter starts "on the top-right corner of the grid", which an
        # empty grid does not have: the page gives no run for it.
        empty_program="an empty grid",
        foreign="error",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_mode="dump",
        answer_pattern=(
            rf"\ATape: (?:{DECIMAL} )*\[([01])\](?: {DECIMAL})*"
            rf"\nCounter: {DECIMAL} {DECIMAL}\nDirection: (?:right|down|left|up)\Z"
        ),
        answer_values=("0", "1"),
        note="| has no output and no halt: at a repeated configuration the "
        "tape prints on its Tape: line, then the program counter and its "
        "direction, and the answer is the bracketed cell under the pointer",
    ),
    example=Example(expected="Tape: [0]\nCounter: 0 8\nDirection: right"),
)
