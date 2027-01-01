"""Runtime and compiler capabilities for Bitwise Cyclic Tag."""

from esolangs.languages.bitwise_cyclic_tag.lifecycle import CAPABILITIES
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
            "esolangs.languages.bitwise_cyclic_tag.generator",
            "bitwise_cyclic_tag_request",
        ),
        layout=SourceLayout(
            # Whitespace is ignored; a ``1x`` pair, parsed from the left, stays
            # on one line.
            wrap=TokenWrapper(r"1[\s\S]|[\s\S]"),
        ),
        # A positional walk, not a tree of callable residuals.
        shape=Shape.LOOKUP,
        # Safe anywhere: every space and newline is stripped before parsing.
        template=TemplateSpec(pair=PAIR),
    )


LANGUAGE = LanguageDeclaration(
    "Bitwise Cyclic Tag",
    RuntimeSpec(
        "bitwise_cyclic_tag",
        reads_stdin=False,
        category="queue_based",
        foreign="error",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_mode="termination",
        answer_values=("halts", "diverges"),
        note="Bitwise Cyclic Tag has no I/O vocabulary at all: the inputs "
        "are bits of the initial data-string; a halt means 0, a repeated "
        "state 1",
    ),
    # A halt answers 0 and prints nothing.
    example=Example(expected=""),
)
