"""Runtime and compiler capabilities for Cyclic tag."""

from esolangs.languages.cyclic_tag.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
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
            "esolangs.languages.cyclic_tag.generator", "cyclic_tag_request"
        ),
        layout=SourceLayout(
            wrap=wrap_chars,
        ),
        # A positional production walk, not a tree of callable residuals.
        shape=Shape.LOOKUP,
        template=TemplateSpec(pair=PAIR),
    )


LANGUAGE = LanguageDeclaration(
    "Cyclic tag",
    RuntimeSpec(
        "cyclic_tag",
        reads_stdin=False,
        completion_entrypoint="_execute",
        foreign="error",
        machine_preparation="prepare_machine",
        capabilities=CAPABILITIES,
        category="queue_based",
        empty_program="Cyclic tag requires productions,queue using bits and semicolons",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_mode="termination",
        answer_values=("halts", "diverges"),
        note="Inputs fill the initial queue; a halt means 0, a repeated state 1.",
    ),
    # A halt answers 0 and prints nothing.
    example=Example(expected=""),
)
