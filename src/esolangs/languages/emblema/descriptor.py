"""Runtime and compiler capabilities for Emblema."""

from esolangs.languages.emblema.lifecycle import CAPABILITIES
from esolangs.registry._contracts import DECIMAL, BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

#: An input is one command, read while ``a = b``: ``!`` swaps the equal
#: registers and ``+`` puts the current one ahead (generator.py).
PAIR = ("!", "+")


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import BalanceRequest, GenerationRequest
    from esolangs.generation.template import TemplateLayout
    from esolangs.registry._backend import (
        BooleanBackend,
        Shape,
        SourceLayout,
        TemplateSpec,
    )
    from esolangs.registry._operations import OperationRef

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, TemplateLayout](
            "esolangs.languages.emblema.generator", "emblema_request"
        ),
        layout=SourceLayout(
            no_wrap="a newline ends a line; a break needs a fresh label",
            balance=OperationRef[BalanceRequest, TemplateLayout](
                "esolangs.languages.emblema.generator", "emblema_balance_request"
            ),
        ),
        template=TemplateSpec(pair=PAIR),
        # Ships a stored table where shorter, which shares no repeated block.
        shape=Shape.REDUCING,
    )


LANGUAGE = LanguageDeclaration(
    "Emblema",
    RuntimeSpec(
        "emblema",
        reads_stdin=False,
        category="register_based",
        foreign="error",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        empty_program="an Emblema program needs at least one line",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_mode="dump",
        answer_pattern=(
            rf"\ACounter a: (?:\[([01])\]\nCounter b: {DECIMAL}"
            rf"|{DECIMAL}\nCounter b: \[([01])\])\nRegister r: {DECIMAL}\Z"
        ),
        answer_values=("0", "1"),
        note="The page has no I/O; both counters print at the halt, the "
        "current one bracketed, then the repetition number r; the "
        "generated programs leave the current counter at the answer and "
        "the other at 0",
    ),
    example=Example(expected="Counter a: [0]\nCounter b: 0\nRegister r: 0"),
)
