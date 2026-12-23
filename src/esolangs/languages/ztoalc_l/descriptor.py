"""Runtime and compiler capabilities for ZTOALC L."""

from esolangs.languages.ztoalc_l.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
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
            "esolangs.languages.ztoalc_l.generator", "ztoalc_l_request"
        ),
        layout=SourceLayout(
            no_wrap="a line's number is its address on the Collatz walk",
        ),
        # Not a tree: both sweeps' lines are fixed by n, so an ignored input
        # saves nothing (19,865 chars with or without one at n=6).
        shape=Shape.LOOKUP,
    )


LANGUAGE = LanguageDeclaration(
    "ZTOALC L",
    RuntimeSpec(
        "ztoalc_l",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        category="other",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(input_shape="char_stream"),
)
