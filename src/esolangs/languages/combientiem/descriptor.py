"""Runtime and compiler capabilities for Combientièm."""

from esolangs.languages.combientiem.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

#: An input is the character the previous node rebound: ``a`` for 0, ``b`` for 1.
PAIR = ("a", "b")


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import BalanceRequest, GenerationRequest
    from esolangs.generation.template import TemplateLayout
    from esolangs.registry._backend import BooleanBackend, SourceLayout, TemplateSpec
    from esolangs.registry._operations import OperationRef

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, TemplateLayout](
            "esolangs.languages.combientiem.generator", "combientiem_request"
        ),
        layout=SourceLayout(
            no_wrap="a newline inside a definition is appended to it",
            balance=OperationRef[BalanceRequest, TemplateLayout](
                "esolangs.languages.combientiem.generator",
                "combientiem_balance_request",
            ),
        ),
        template=TemplateSpec(pair=PAIR),
    )


LANGUAGE = LanguageDeclaration(
    "Combientièm",
    RuntimeSpec(
        "combientiem",
        reads_stdin=False,
        category="other",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_mode="dump",
        answer_pattern=r"\A([01])\Z",
        answer_values=("0", "1"),
        note="The page has no I/O; the current definition is printed at exit, "
        "and the generated programs leave it 0 or 1",
    ),
    example=Example(expected="0"),
)
