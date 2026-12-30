"""Runtime and compiler capabilities for Trill Gag."""

from esolangs.languages.trill_gag.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

PAIR = ("0", "4")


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
            "esolangs.languages.trill_gag.generator", "trill_gag_request"
        ),
        # A break may fall anywhere but inside a number.
        layout=SourceLayout(wrap=TokenWrapper(r"\d+|[\s\S]")),
        # A stored table: every table of one arity renders to about one length.
        shape=Shape.LOOKUP,
        template=TemplateSpec(pair=PAIR),
    )


LANGUAGE = LanguageDeclaration(
    "Trill Gag",
    RuntimeSpec(
        "trill_gag",
        reads_stdin=False,
        completion_entrypoint="_execute",
        category="queue_based",
        machine_preparation="prepare_machine",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    example=Example(expected="Queue: 0 0 0 0 4"),
    contract=BooleanContract(
        answer_mode="dump",
        answer_pattern=r"\AQueue: (0 0 0 0 4|1 0 0 0 4)\Z",
        answer_values=("0 0 0 0 4", "1 0 0 0 4"),
        note="Trill Gag has no I/O: inputs are queue items and the answer "
        "is the queue at a repeated lap boundary, on its Queue: line, "
        "0 0 0 0 4 (false) or 1 0 0 0 4 (true)",
    ),
)
