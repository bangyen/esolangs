"""Runtime and compiler capabilities for Sonata."""

from esolangs.languages.sonata.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import GenerationRequest
    from esolangs.registry._backend import BooleanBackend, Shape, SourceLayout
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.sonata.generator", "sonata_request"
        ),
        layout=SourceLayout(
            no_wrap="a newline ends a rule, and a rule cannot span two lines",
        ),
        # Not a tree: the table is a literal the row index strips.
        shape=Shape.LOOKUP,
    )


LANGUAGE = LanguageDeclaration(
    "Sonata",
    RuntimeSpec(
        "sonata",
        foreign="literal",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        category="program_based",
        eof="the input is the initial string, so an empty input is the empty string",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        frame_stdin=True,
        input_shape="char_stream",
        answer_mode="dump",
        # The whole final string is the answer, = and the bit at every n: a
        # bare bit cannot be one at n=1, where negation would have to rewrite
        # the input 1, the answer 1 itself.  Reading the last character read
        # an underfed run's untouched input as an answer (CI 52586622332).
        answer_pattern=r"\A=([01])\Z",
        note="Sonata's input is its initial string and its output the final "
        "one, = and the answer",
    ),
    example=Example(expected="=0"),
)
