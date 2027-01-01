"""Runtime and compiler capabilities for Backstroke."""

from esolangs.languages.backstroke.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

#: An input's instruction body: ``[(0) 1]`` for 0, which moves nothing, and
#: ``[1 (0)]`` for 1, which moves itself over the next instruction, so the
#: pointer, following it, skips that one.
PAIR = ("(0) 1", "1 (0)")
#: Table entries: identities, inert when run, of one width; the bit is the
#: marked element's place.
ZERO, ONE = "[(0) 1]", "[0 (1)]"


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import BalanceRequest, GenerationRequest
    from esolangs.generation.template import TemplateLayout
    from esolangs.registry._backend import BooleanBackend, SourceLayout, TemplateSpec
    from esolangs.registry._operations import OperationRef

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, TemplateLayout](
            "esolangs.languages.backstroke.generator", "backstroke_request"
        ),
        layout=SourceLayout(
            no_wrap="a break inside an index splits the number",
            balance=OperationRef[BalanceRequest, TemplateLayout](
                "esolangs.languages.backstroke.generator",
                "backstroke_balance_request",
            ),
        ),
        template=TemplateSpec(pair=PAIR),
    )


#: One instruction: a permutation array, its current element parenthesized.
_INSTRUCTION = r"\[(?:\d+ )*\(\d+\)(?: \d+)*\]"

LANGUAGE = LanguageDeclaration(
    "Backstroke",
    RuntimeSpec(
        "backstroke",
        reads_stdin=False,
        category="other",
        foreign="error",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_mode="dump",
        answer_pattern=(
            rf"\AInstructions: (?:{_INSTRUCTION} )*(\[\(0\) 1\]|\[0 \(1\)\])"
            r" \[\(0\)\] \[1 \(0\)\] \[\[\(0\)\]\]\Z"
        ),
        answer_values=("[(0) 1]", "[0 (1)]"),
        note="The page has no I/O; at exit the instructions print on the "
        "Instructions: line, the pointer's one bracketed; a last [1 (0)] "
        "takes the pointer past the end, and the instruction just before "
        "it, [(0) 1] or [0 (1)], is the answer",
    ),
    example=Example(
        expected="Instructions: [(0) 1] [0 (1)] [2 (1) 0] [3 4 (0) 1 2] [1 2 (0)] "
        "[1 (0)] [(0) 1] [2 (1) 0] [(0) 1] [(0)] [1 (0)] [[(0)]]"
    ),
)
