"""Runtime and compiler capabilities for Thing of Shock."""

from esolangs.languages.thing_of_shock.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

PAIR = ("0", "1")


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import BalanceRequest, GenerationRequest
    from esolangs.generation.template import TemplateLayout
    from esolangs.registry._backend import BooleanBackend, SourceLayout, TemplateSpec
    from esolangs.registry._operations import OperationRef

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, TemplateLayout](
            "esolangs.languages.thing_of_shock.generator", "thing_of_shock_request"
        ),
        layout=SourceLayout(
            no_wrap="a line is one edge, counter or read command",
            balance=OperationRef[BalanceRequest, TemplateLayout](
                "esolangs.languages.thing_of_shock.generator",
                "thing_of_shock_balance_request",
            ),
        ),
        template=TemplateSpec(pair=PAIR),
    )


LANGUAGE = LanguageDeclaration(
    "Thing of Shock",
    RuntimeSpec(
        "thing_of_shock",
        reads_stdin=False,
        category="other",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        note="Inputs are starting counters; the answer is one node's counter "
        "read at tick 4m+3.",
    ),
)
