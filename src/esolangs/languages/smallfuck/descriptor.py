"""Runtime and compiler capabilities for Smallfuck."""

from esolangs.languages.smallfuck.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import BalanceRequest, GenerationRequest
    from esolangs.generation.wrap import wrap_chars
    from esolangs.registry._backend import (
        BooleanBackend,
        ConstructedLayout,
    )
    from esolangs.registry._functions import FunctionRef
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.smallfuck.generator", "smallfuck_request"
        ),
        layout=ConstructedLayout(
            same_layout=FunctionRef(
                "esolangs.languages.smallfuck.generator",
                "_same_layout",
                ("template", "plain", "_layout"),
            ),
            wrap=wrap_chars,
            balance=OperationRef[BalanceRequest, Program](
                "esolangs.languages.smallfuck.generator", "smallfuck_balance_request"
            ),
        ),
    )


LANGUAGE = LanguageDeclaration(
    "Smallfuck",
    RuntimeSpec(
        "smallfuck",
        category="tape_based",
        eof="the input is the initial tape, so an empty input leaves every cell 0",
        foreign="comment",
        commands="*<>[]",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    example=Example(expected="Tape: [0]" + " 0" * 19),
    contract=BooleanContract(
        input_shape="char_stream",
        answer_mode="dump",
        answer_pattern=r"\ATape:(?: [01])* \[([01])\](?: [01])*\Z",
        note="The page assumes the input is the initial tape and the output "
        "its final state: stdin's 0s and 1s set the first cells, and "
        "the program halts with the pointer on the answer",
    ),
)
