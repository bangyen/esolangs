"""Runtime and compiler capabilities for 2D-Reverse."""

from esolangs.languages.two_d_reverse.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

#: An input's cell on the row heading east: a nop for 0, ``+`` (1, 0) for 1.
PAIR = (".", "+")
#: Not a command: ``$``, the default placeholder, starts the program.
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
            "esolangs.languages.two_d_reverse.generator", "two_d_reverse_request"
        ),
        layout=SourceLayout(
            no_wrap="every cell's row and column are part of the program",
            balance=OperationRef[BalanceRequest, TemplateLayout](
                "esolangs.languages.two_d_reverse.generator",
                "two_d_reverse_balance_request",
            ),
        ),
        # Not a tree: the table is written into memory and indexed.
        shape=Shape.LOOKUP,
        template=TemplateSpec(pair=PAIR, char=TEMPLATE_CHAR),
    )


#: One memory cell: its position and its two components.
_CELL = r"\(-?\d+,-?\d+\)=\(-?\d+,-?\d+\)"

LANGUAGE = LanguageDeclaration(
    "2D-Reverse",
    RuntimeSpec(
        "two_d_reverse",
        reads_stdin=False,
        category="grid_based",
        empty_program="a program needs exactly one $",
        foreign="error",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_mode="dump",
        answer_pattern=(
            rf"\AMemory 1: (?:{_CELL} )*\[\(-?\d+,-?\d+\)=\(([01]),0\)\](?: {_CELL})*"
            rf"\nMemory 2: (?:{_CELL} )*\[{_CELL}\](?: {_CELL})*"
            r"\nDirection: [ENWS]\Z"
        ),
        answer_values=("0", "1"),
        note="The page has no I/O; at halt both memory spaces are printed, "
        "every non-zero cell with each pointer's cell bracketed, and the "
        "horizontal value of the bracketed cell of memory 1 is the "
        "answer; the program pointer's direction comes last",
    ),
    example=Example(
        expected="Memory 1: [(-1,0)=(0,0)]\nMemory 2: [(-1,0)=(0,0)]\nDirection: W"
    ),
)
