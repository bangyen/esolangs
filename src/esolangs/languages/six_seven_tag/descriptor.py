"""Runtime and compiler capabilities for 67tag."""

from esolangs.languages.six_seven_tag.lifecycle import CAPABILITIES
from esolangs.registry._contracts import DECIMAL, BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

PAIR = ("0", "1")


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import GenerationRequest
    from esolangs.generation.template import TemplateLayout
    from esolangs.generation.wrap import TokenWrapper
    from esolangs.registry._backend import (
        BooleanBackend,
        Shape,
        SourceLayout,
        TemplateSpec,
    )
    from esolangs.registry._operations import OperationRef

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, TemplateLayout](
            "esolangs.languages.six_seven_tag.generator", "six_seven_tag_request"
        ),
        # A break may fall anywhere but inside a literal.
        layout=SourceLayout(wrap=TokenWrapper(r"\d+|[\s\S]")),
        # A full tree: every table of one arity renders to about one length.
        shape=Shape.LOOKUP,
        template=TemplateSpec(pair=PAIR),
    )


LANGUAGE = LanguageDeclaration(
    "67tag",
    RuntimeSpec(
        "six_seven_tag",
        reads_stdin=False,
        completion_entrypoint="_execute",
        category="queue_based",
        foreign="error",
        machine_preparation="prepare_machine",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_mode="dump",
        answer_pattern=rf"\AQueue: ([01])\nPointer: {DECIMAL}\nSkip: {DECIMAL}\Z",
        answer_values=("0", "1"),
        note="67tag has no I/O: inputs fill the starting queue and the answer "
        "is the queue at a repeated pass boundary, on the Queue: line, 0 (false) "
        "or 1 (true)",
    ),
    example=Example(expected="Queue: 0\nPointer: 0\nSkip: 0"),
)
