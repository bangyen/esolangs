"""Runtime and compiler capabilities for Eval."""

from esolangs.languages.eval.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import GenerationRequest
    from esolangs.generation.template import TemplateLayout
    from esolangs.generation.wrap import _eval
    from esolangs.registry._backend import (
        BooleanBackend,
        Shape,
        SourceLayout,
        TemplateSpec,
    )
    from esolangs.registry._operations import OperationRef

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, TemplateLayout](
            "esolangs.languages.eval.generator", "eval_request"
        ),
        layout=SourceLayout(
            wrap=_eval,
        ),
        template=TemplateSpec(pair=("0", "`")),
        # Ships a stored table where shorter, which shares no repeated block.
        shape=Shape.REDUCING,
    )


LANGUAGE = LanguageDeclaration(
    "Eval",
    RuntimeSpec(
        "eval",
        reads_stdin=False,
        foreign="comment",
        commands="0`^+-=;~*?!.\"'",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        category="stack_based",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(),
)
