"""Runtime and compiler capabilities for Thue."""

from esolangs.languages.thue.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import BalanceRequest, GenerationRequest
    from esolangs.registry._backend import BooleanBackend, ConstructedLayout, Shape
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    entrypoint = OperationRef[GenerationRequest, Program](
        "esolangs.languages.thue.generator", "thue_request"
    )
    return BooleanBackend(
        entrypoint=entrypoint,
        layout=ConstructedLayout(
            layout_balance=entrypoint,
            balance=OperationRef[BalanceRequest, Program](
                "esolangs.languages.thue.generator", "thue_balance_request"
            ),
            no_wrap=(
                "a newline ends a rule, and the state's own newlines are part of it"
            ),
        ),
        # Not a tree: the table is the state, and each read halves it.
        shape=Shape.LOOKUP,
    )


LANGUAGE = LanguageDeclaration(
    "Thue",
    RuntimeSpec(
        "thue",
        category="program_based",
        foreign="literal",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        random=True,
        empty_program=(
            "a Thue program needs a '::=' line with nothing but whitespace on "
            "either side, to separate its rules from its starting state"
        ),
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        note="Thue draws which rewrite to make, by spec, and the "
        "interpreter draws too; this program's rewrites never overlap and "
        "read one line at a time, so every order gives the same answer",
    ),
)
