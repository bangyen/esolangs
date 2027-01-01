"""Runtime and compiler capabilities for Caballo."""

from esolangs.languages.caballo.lifecycle import CAPABILITIES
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
            "esolangs.languages.caballo.generator", "caballo_request"
        ),
        layout=SourceLayout(
            # Whitespace is ignored, and a ``(...)`` group is code: any break is safe.
            wrap=wrap_chars,
        ),
        # Ships a stored table where shorter, which shares no repeated block.
        shape=Shape.REDUCING,
    )


LANGUAGE = LanguageDeclaration(
    "Caballo",
    RuntimeSpec(
        "caballo",
        category="stack_based",
        foreign="error",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        random=True,
        eof="the whole input is read once as the initial stack; no read meets EOF",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        frame_stdin=True,
        answer_mode="dump",
        answer_pattern=r"\A(\[1\]|\[2\])\Z",
        answer_values=("[1]", "[2]"),
        note="Caballo reads its inputs as the initial stack, the first on "
        "top, and prints the surviving stack: [2] for one, [1] for zero, "
        "both nonzero as the bottom zeros vanish",
    ),
    example=Example(expected="[1]"),
)
