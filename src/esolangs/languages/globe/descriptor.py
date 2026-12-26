"""Runtime and compiler capabilities for Globe."""

from esolangs.languages.globe.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

PAIR = ("A", "B")
#: Not ``$``, the halt state, nor ``@``, the width mark; generated programs
#: never read input.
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
            "esolangs.languages.globe.generator", "globe_request"
        ),
        layout=SourceLayout(
            no_wrap="the first line is the whole initial string; a rule is one line",
            balance=OperationRef[BalanceRequest, TemplateLayout](
                "esolangs.languages.globe.generator", "globe_balance_request"
            ),
        ),
        # Not a tree: one state halves the rows, and fewer inputs share out fewer `+`.
        shape=Shape.LOOKUP,
        template=TemplateSpec(pair=PAIR, char=TEMPLATE_CHAR),
    )


LANGUAGE = LanguageDeclaration(
    "Globe",
    RuntimeSpec(
        "globe",
        category="other",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        # "The initial string must be non-empty."
        empty_program="Globe's first line is the initial string, a space, a state",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        note="Inputs are A or B symbols in the initial string; the program "
        "prints the answer as '0' or '1'.",
    ),
)
