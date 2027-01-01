"""Runtime and compiler capabilities for Back."""

from esolangs.languages.back.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import LineSourcePolicy, RuntimeSpec

PAIR = ("-", "+")


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import GenerationRequest
    from esolangs.generation.template import TemplateLayout
    from esolangs.registry._backend import (
        BooleanBackend,
        ConstructedLayout,
        TemplateSpec,
    )
    from esolangs.registry._operations import OperationRef

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, TemplateLayout](
            "esolangs.languages.back.generator", "back_request"
        ),
        layout=ConstructedLayout(
            layout_balance=True,
            no_wrap="the beam path and embedded input occupy fixed grid coordinates",
            grid=True,
        ),
        template=TemplateSpec(pair=PAIR),
    )


LANGUAGE = LanguageDeclaration(
    "Back",
    RuntimeSpec(
        "back",
        reads_stdin=False,
        category="tape_based",
        source_policy=LineSourcePolicy(),
        empty_program="Back program cannot be empty",
        foreign="cell",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_mode="dump",
        answer_pattern=(
            r"\ATape: (?:[01] )*\[([01])\](?: [01])*"
            r"\nDirection: (?:right|down|left|up)\Z"
        ),
        answer_values=("0", "1"),
        note="Back has no output instruction and dumps its tape at halt, the "
        "cell under the tape head bracketed; the program ends with the head "
        "on the answer and clears every other cell, so its dump takes two "
        "values",
    ),
    example=Example(expected="Tape: 0 0 [0]\nDirection: left"),
)
