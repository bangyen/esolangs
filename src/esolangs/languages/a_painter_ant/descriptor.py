"""Runtime and compiler capabilities for A Painter Ant."""

from esolangs.languages.a_painter_ant.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

PAIR = ("n", "N")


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
            "esolangs.languages.a_painter_ant.generator", "a_painter_ant_request"
        ),
        layout=SourceLayout(
            wrap=wrap_chars,
        ),
        # Not a tree: a scan or a corridor of answers, walked by the inputs' weights.
        shape=Shape.LOOKUP,
        template=TemplateSpec(pair=PAIR),
    )


LANGUAGE = LanguageDeclaration(
    "A Painter Ant",
    RuntimeSpec(
        "a_painter_ant",
        reads_stdin=False,
        completion_entrypoint="_execute",
        category="grid_based",
        machine_preparation="prepare_machine",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_mode="dump",
        answer_pattern=r"\AGrid:\n(?:[ 01]*\n)*[ 01]*\[([01])\][ 01]*(?:\n[ 01]*)*"
        r"\nPointer: 0\Z",
        answer_values=("0", "1"),
        note="A Painter Ant has no output: it paints a grid and the answer "
        "is the colour of the cell the ant rests on, bracketed in the "
        "grid: '[0]' (black) or '[1]' (white)",
    ),
    example=Example(
        expected="Grid:\n 0 0 0 1\n 1 1 1 0\n 0 0 1[0]\n 0 0 0 1\nPointer: 0"
    ),
)
