"""Runtime and compiler capabilities for StackFlow."""

from esolangs.languages.stackflow.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

#: An input's symbol on its stack: `0` pops stack 1, `1` pops stack 2.
PAIR = ("0", "1")


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import BalanceRequest, GenerationRequest
    from esolangs.generation.template import TemplateLayout
    from esolangs.registry._backend import BooleanBackend, SourceLayout, TemplateSpec
    from esolangs.registry._operations import OperationRef

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, TemplateLayout](
            "esolangs.languages.stackflow.generator", "stackflow_request"
        ),
        layout=SourceLayout(
            no_wrap="each line of a stack definition is fixed syntax",
            balance=OperationRef[BalanceRequest, TemplateLayout](
                "esolangs.languages.stackflow.generator",
                "stackflow_balance_request",
            ),
        ),
        template=TemplateSpec(pair=PAIR),
    )


LANGUAGE = LanguageDeclaration(
    "StackFlow",
    RuntimeSpec(
        "stackflow",
        reads_stdin=False,
        category="stack_based",
        empty_program="a program needs at least one stack",
        foreign="error",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_values=("0", "1"),
        note="The page has no input; the inputs are symbols on input stacks "
        "and the answer is pushed onto the output stack, which prints it",
    ),
    example=Example(expected="0"),
)
