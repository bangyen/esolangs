"""Runtime and compiler capabilities for INTERCAL."""

from esolangs.languages.intercal.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

PAIR = ("0", "1")


TEMPLATE_CHAR = "@"


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import BalanceRequest, GenerationRequest
    from esolangs.generation.template import TemplateLayout
    from esolangs.registry._backend import (
        BooleanBackend,
        ConstructedLayout,
        Shape,
        TemplateSpec,
    )
    from esolangs.registry._functions import FunctionRef
    from esolangs.registry._operations import OperationRef

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, TemplateLayout](
            "esolangs.languages.intercal.generator", "intercal_request"
        ),
        layout=ConstructedLayout(
            same_layout=FunctionRef(
                "esolangs.languages.intercal.generator",
                "_same_layout",
                ("template", "plain", "_layout"),
            ),
            balance=OperationRef[BalanceRequest, TemplateLayout](
                "esolangs.languages.intercal.generator", "intercal_balance_request"
            ),
        ),
        template=TemplateSpec(pair=PAIR, char=TEMPLATE_CHAR),
        # Every sixteen answers are a literal, whatever they say.
        shape=Shape.LOOKUP,
    )


LANGUAGE = LanguageDeclaration(
    "INTERCAL",
    RuntimeSpec(
        "intercal",
        category="variable_based",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        random=True,
        empty_program="INTERCAL program is insufficiently or excessively polite (E099)",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_pattern=r"^(IV|VI)\n$",
        answer_values=("IV", "VI"),
        note="INTERCAL READ OUT prints the answer mingled with #2: IV for 0, VI for 1",
    ),
    example=Example(expected="IV\n"),
)
