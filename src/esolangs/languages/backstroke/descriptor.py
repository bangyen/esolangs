"""Runtime and compiler capabilities for Backstroke."""

from esolangs.languages.backstroke.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

#: An input's permutation inside ``[(0) ...]``: identity for 0, a swap of
#: the next two instructions for 1.
PAIR = ("1 2", "2 1")
#: Table entries: identities, inert when run.
ZERO, ONE = "[(0) 1]", "[(0) 1 2]"


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import BalanceRequest, GenerationRequest
    from esolangs.generation.template import TemplateLayout
    from esolangs.registry._backend import BooleanBackend, SourceLayout, TemplateSpec
    from esolangs.registry._operations import OperationRef

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, TemplateLayout](
            "esolangs.languages.backstroke.generator", "backstroke_request"
        ),
        layout=SourceLayout(
            no_wrap="a break inside brackets splits an instruction",
            balance=OperationRef[BalanceRequest, TemplateLayout](
                "esolangs.languages.backstroke.generator",
                "backstroke_balance_request",
            ),
        ),
        template=TemplateSpec(pair=PAIR),
    )


LANGUAGE = LanguageDeclaration(
    "Backstroke",
    RuntimeSpec(
        "backstroke",
        reads_stdin=False,
        category="other",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_mode="dump",
        answer_pattern=r"(\[\(0\) 1(?: 2)?\])(?: \[\(0\) 1(?: 2)?\])*\n?\Z",
        answer_values=("[(0) 1]", "[(0) 1 2]"),
        note="The page has no I/O; the final instructions are printed at exit, "
        "and the first of their trailing run of [(0) 1] and [(0) 1 2] entries "
        "is the answer",
    ),
    example=Example(
        expected="[(0) 1 2] [1 5 6 (0) 2 3 4] [1 (0) 2 3 4] [(0) 2 1] [1 (0)] "
        "[(0) 1] [1 2 (0)] [(0) 1] [(0) 1] [(0) 1 2]\n"
    ),
)
