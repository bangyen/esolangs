"""Runtime and compiler capabilities for Lorry."""

from esolangs.languages.lorry.lifecycle import CAPABILITIES
from esolangs.registry._contracts import DECIMAL, BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import GenerationRequest
    from esolangs.registry._backend import BooleanBackend, Shape, SourceLayout
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.lorry.generator", "lorry_request"
        ),
        layout=SourceLayout(
            no_wrap="a program is a string of > < + - [ ] only; a break is an error"
        ),
        # Not a tree: a chain of index decrements over the table.
        shape=Shape.LOOKUP,
    )


LANGUAGE = LanguageDeclaration(
    "Lorry",
    RuntimeSpec(
        "lorry",
        category="tape_based",
        foreign="error",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        eof="the whole input is read once as the initial depots; no read meets EOF",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        frame_stdin=True,
        answer_mode="dump",
        answer_pattern=rf"\A([01])(?: {DECIMAL})*\Z",
        note="Lorry's inputs are its initial depots 1..n and its output the "
        "final depots; the generator leaves the answer in depot 1",
    ),
    example=Example(expected="0 0"),
)
