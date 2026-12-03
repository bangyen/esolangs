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


LANGUAGE = LanguageDeclaration(
    "2D-Reverse",
    RuntimeSpec(
        "two_d_reverse",
        reads_stdin=False,
        category="grid_based",
        empty_program="a program needs exactly one $",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_mode="dump",
        answer_pattern=r"\A([01]) 0\n",
        answer_values=("0", "1"),
        note="The page has no I/O; at halt the cells under memory pointers 1 "
        "and 2 are printed, and the first one's horizontal value is the answer",
    ),
    example=Example(expected="0 0\n0 0\n"),
)
