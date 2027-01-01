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

#: An input is a binary digit of a price.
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
        foreign="error",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_mode="dump",
        answer_pattern=r"(?m)^Price O: ([01])$",
        answer_values=("0", "1"),
        note="The page has no I/O; the whole state is printed at exit, the "
        "order book and then every last trade price, and the generated "
        "programs leave O's price at 0 or 1",
    ),
    example=Example(expected="Book: SELL 1 A MARKET\nPrice O: 0\nPrice A: 0"),
)
