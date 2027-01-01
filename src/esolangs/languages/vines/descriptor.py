"""Runtime and compiler capabilities for Vines."""

from esolangs.languages.vines.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

#: An input is a seed: 0 or 1.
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
            "esolangs.languages.vines.generator", "vines_request"
        ),
        layout=SourceLayout(
            no_wrap="a newline adds a row every vine climbs through",
            balance=OperationRef[BalanceRequest, TemplateLayout](
                "esolangs.languages.vines.generator", "vines_balance_request"
            ),
        ),
        # Not a tree: a table in memory, read at the inputs' hex address.
        shape=Shape.LOOKUP,
        template=TemplateSpec(pair=PAIR),
    )


LANGUAGE = LanguageDeclaration(
    "Vines",
    RuntimeSpec(
        "vines",
        reads_stdin=False,
        category="grid_based",
        foreign="cell",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        empty_program="a Vines program needs a ground line",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_mode="dump",
        answer_pattern=r"(?m)^Memory:(?: [0-9A-F])* ([01])\Z",
        answer_values=("0", "1"),
        note="Vines reports only through its memory plane, printed at the "
        "halt on the Memory: line one hex digit a cell; the answer is the "
        "last cell",
    ),
    # The one memory of every program: 97 cells of 0, then the answer.
    example=Example(expected="Memory:" + " 0" * 98),
)
