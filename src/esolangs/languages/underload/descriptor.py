"""Runtime and compiler capabilities for Underload."""

from esolangs.languages.underload.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec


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
            "esolangs.languages.underload.generator", "underload_request"
        ),
        layout=ConstructedLayout(
            same_layout=FunctionRef(
                "esolangs.languages.underload.generator",
                "_same_layout",
                ("template", "plain", "_layout"),
            ),
            balance=OperationRef[BalanceRequest, TemplateLayout](
                "esolangs.languages.underload.generator", "underload_balance_request"
            ),
            no_wrap="a break inside a pushed element changes the string it contains",
        ),
        template=TemplateSpec(
            setters=FunctionRef(
                "esolangs.languages.underload.generator",
                "underload_setters",
                ("template", "n"),
            )
        ),
        # Dense tables take the drop list over the essential inputs; the
        # carried tree only wins on structured ones.
        shape=Shape.REDUCING,
    )


LANGUAGE = LanguageDeclaration(
    "Underload",
    RuntimeSpec(
        "underload",
        reads_stdin=False,
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        category="stack_based",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(),
)
