"""Runtime and compiler capabilities for Lorry."""

from esolangs.languages.lorry.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import GenerationRequest
    from esolangs.generation.wrap import wrap_chars
    from esolangs.registry._backend import BooleanBackend, Shape, SourceLayout
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.lorry.generator", "lorry_request"
        ),
        # Whitespace is ignored, so any break is safe.
        layout=SourceLayout(wrap=wrap_chars),
        # Not a tree: a chain of index decrements over the table.
        shape=Shape.LOOKUP,
    )


LANGUAGE = LanguageDeclaration(
    "Lorry",
    RuntimeSpec(
        "lorry",
        category="tape_based",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        eof="the whole input is read once as the initial depots; no read meets EOF",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        frame_stdin=True,
        answer_mode="dump",
        answer_pattern=r"^([01])(?: \d+)*\n?\Z",
        note="Lorry's inputs are its initial depots 1..n and its output the "
        "final depots; the generator leaves the answer in depot 1",
    ),
    example=Example(expected="0 0\n"),
)
