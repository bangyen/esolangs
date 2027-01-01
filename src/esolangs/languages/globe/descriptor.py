"""Runtime and compiler capabilities for Globe."""

from esolangs.languages.globe.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import BalanceRequest, GenerationRequest
    from esolangs.registry._backend import BooleanBackend, Shape, SourceLayout
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.globe.generator", "globe_request"
        ),
        layout=SourceLayout(
            no_wrap="the first line is the whole initial string; a rule is one line",
            balance=OperationRef[BalanceRequest, Program](
                "esolangs.languages.globe.generator", "globe_balance_request"
            ),
        ),
        # Not a tree: one state halves the rows, and fewer inputs share out fewer `+`.
        shape=Shape.LOOKUP,
    )


LANGUAGE = LanguageDeclaration(
    "Globe",
    RuntimeSpec(
        "globe",
        category="other",
        foreign="error",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        # "unless the read failed due to end-of-file"
        eof="? at end of input neither skips later uses nor swaps the next step",
        # "The initial string must be non-empty."
        empty_program="Globe's first line is the initial string, a space, a state",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        # Forced: ? skips and swaps only "if the read did not fail due to
        # end-of-file", so the last input shows only by the byte after it.
        input_shape="char_stream",
        terminator="\n",
        answer_pattern=r"\A([01])\Z",
        note='The program reads each input with ?, which "reads one byte '
        'from input", then a newline after the last, and prints the answer '
        "as '0' or '1'.",
    ),
)
