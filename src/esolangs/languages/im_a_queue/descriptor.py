"""Runtime and compiler capabilities for im a queue."""

from esolangs.languages.im_a_queue.lifecycle import CAPABILITIES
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
            "esolangs.languages.im_a_queue.generator", "im_a_queue_request"
        ),
        # Safe anywhere: whitespace is stripped before parsing.
        layout=SourceLayout(
            # Whitespace is ignored; an instruction ``1x``/``0x`` stays on one line.
            wrap=TokenWrapper(r"[01][\s\S]|[\s\S]"),
        ),
        # No branch: the marker's place in the queue picks the word.
        shape=Shape.LOOKUP,
        template=TemplateSpec(pair=PAIR),
    )


LANGUAGE = LanguageDeclaration(
    "im a queue",
    RuntimeSpec(
        "im_a_queue",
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
        note="im a queue has no I/O: each input is the bit one 1x enqueues; "
        "a halt means 0, a repeated state 1",
    ),
    # A halt answers 0 and prints nothing.
    example=Example(expected=""),
)
