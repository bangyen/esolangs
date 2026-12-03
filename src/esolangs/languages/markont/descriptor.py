"""Runtime and compiler capabilities for Markont."""

from esolangs.languages.markont.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

#: An input is the copy count of a BUY at 9 on its symbol.
PAIR = ("0", "1")


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import BalanceRequest, GenerationRequest
    from esolangs.generation.template import TemplateLayout
    from esolangs.registry._backend import BooleanBackend, SourceLayout, TemplateSpec
    from esolangs.registry._operations import OperationRef

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, TemplateLayout](
            "esolangs.languages.markont.generator", "markont_request"
        ),
        layout=SourceLayout(
            no_wrap="a break inside a token splits it",
            balance=OperationRef[BalanceRequest, TemplateLayout](
                "esolangs.languages.markont.generator", "markont_balance_request"
            ),
        ),
        template=TemplateSpec(pair=PAIR),
    )


LANGUAGE = LanguageDeclaration(
    "Markont",
    RuntimeSpec(
        "markont",
        reads_stdin=False,
        category="other",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_mode="dump",
        answer_pattern=r"(?m)^O ([01])$",
        answer_values=("0", "1"),
        note="The page has no I/O; every last trade price is printed at exit, "
        "and the generated programs leave O's at 0 or 1",
    ),
    example=Example(expected="C 1\nA 5\nB 5\nD 0\nE 1\nF 0\nO 0\n"),
)
