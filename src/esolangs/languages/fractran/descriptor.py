"""Runtime and compiler capabilities for FRACTRAN."""

from esolangs.languages.fractran.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

PAIR = ("0", "1")


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import BalanceRequest, GenerationRequest
    from esolangs.generation.template import TemplateLayout
    from esolangs.generation.wrap import wrap_space_delimited
    from esolangs.registry._backend import (
        BooleanBackend,
        ConstructedLayout,
        TemplateSpec,
    )
    from esolangs.registry._functions import FunctionRef
    from esolangs.registry._operations import OperationRef

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, TemplateLayout](
            "esolangs.languages.fractran.generator", "fractran_request"
        ),
        layout=ConstructedLayout(
            same_layout=FunctionRef(
                "esolangs.generation.helpers",
                "same_token_layout",
                ("template", "plain", "_layout"),
            ),
            wrap=wrap_space_delimited,
            balance=OperationRef[BalanceRequest, TemplateLayout](
                "esolangs.languages.fractran.generator", "fractran_balance_request"
            ),
        ),
        # Whitespace- or comma-separated tokens, and a break inside one would
        # change a number.
        template=TemplateSpec(pair=PAIR),
    )


LANGUAGE = LanguageDeclaration(
    "FRACTRAN",
    RuntimeSpec(
        "fractran",
        reads_stdin=False,
        foreign="error",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        category="register_based",
        empty_program="a FRACTRAN program needs a starting value",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_mode="dump",
        answer_values=("1", "2"),
        note="FRACTRAN has neither input nor output: the inputs are the "
        "exponents in the starting product, and the answer "
        "is the value the run stops on -- 1 for a zero and 2 for a one",
    ),
    example=Example(expected="1"),
)
