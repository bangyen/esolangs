"""Runtime and compiler capabilities for kxgxyo."""

from esolangs.languages.kxgxyo.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import GenerationRequest
    from esolangs.generation.wrap import wrap_space_delimited
    from esolangs.registry._backend import BooleanBackend, SourceLayout
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.kxgxyo.generator", "kxgxyo_request"
        ),
        layout=SourceLayout(wrap=wrap_space_delimited),
    )


LANGUAGE = LanguageDeclaration(
    "kxgxyo",
    RuntimeSpec(
        "kxgxyo",
        category="stack_based",
        eof="pushes zero",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        # No subtraction: a byte 0 is the only zero a ``z`` test can see.
        alphabet=("\x00", "\x01"),
        input_shape="char_stream",
        note="Bytes 0/1 encode inputs; the program prints its answer, "
        "then spins in a loop that only an exact repeat ends.",
    ),
)
