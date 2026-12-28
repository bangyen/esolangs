"""Runtime and compiler capabilities for !dragon!eater!67!loves!eating!children!."""

from esolangs.languages.dragon_eater_67_loves_eating_children.lifecycle import (
    CAPABILITIES,
)
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

#: An input's setter on ``M = [E]``: ``,`` empties it for 0, ``.`` keeps it.
PAIR = (",", ".")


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
            "esolangs.languages.dragon_eater_67_loves_eating_children.generator",
            "dragon_eater_67_loves_eating_children_request",
        ),
        layout=SourceLayout(wrap=wrap_chars),
        template=TemplateSpec(pair=PAIR),
        # Ships a stored table where shorter, which shares no repeated block.
        shape=Shape.REDUCING,
    )


LANGUAGE = LanguageDeclaration(
    "!dragon!eater!67!loves!eating!children!",
    RuntimeSpec(
        "dragon_eater_67_loves_eating_children",
        reads_stdin=False,
        category="queue_based",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_mode="dump",
        answer_pattern=r"\A\[(\[\]|\[\[)",
        answer_values=("[[", "[]"),
        note="The page has no I/O; the start queue is dumped at halt, and "
        "its front queue is empty ([[]...) for one, non-empty ([[[...) "
        "for zero",
    ),
    example=Example(expected="[[[][]][]]"),
)
