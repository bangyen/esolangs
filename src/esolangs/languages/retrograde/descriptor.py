"""Runtime and compiler capabilities for Retrograde."""

from esolangs.languages.retrograde.lifecycle import CAPABILITIES
from esolangs.registry._contracts import DECIMAL, BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

PAIR = ("\\", "/")


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import GenerationRequest
    from esolangs.generation.template import TemplateLayout
    from esolangs.generation.wrap import wrap_chars
    from esolangs.registry._backend import (
        BooleanBackend,
        Shape,
        SourceLayout,
        TemplateSpec,
    )
    from esolangs.registry._operations import OperationRef

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, TemplateLayout](
            "esolangs.languages.retrograde.generator", "retrograde_request"
        ),
        layout=SourceLayout(
            wrap=wrap_chars,
        ),
        template=TemplateSpec(pair=PAIR),
        # Ships a stored table where shorter, which shares no repeated block.
        shape=Shape.REDUCING,
    )


LANGUAGE = LanguageDeclaration(
    "Retrograde",
    RuntimeSpec(
        "retrograde",
        reads_stdin=False,
        foreign="error",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        category="tape_based",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_mode="dump",
        answer_pattern=(
            rf"\ATape: (?:{DECIMAL} )*\[([01])\](?: {DECIMAL})*"
            r"\nDirection: (?:forward|reverse)\Z"
        ),
        note="Inputs are ordered one-instruction setters; the final tape is "
        "dumped with the current cell in brackets, and that cell is the "
        "answer; the direction of execution follows it.",
    ),
    example=Example(expected="Tape: [0]\nDirection: forward"),
)
