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
    from esolangs.registry._backend import BooleanBackend, SourceLayout
    from esolangs.registry._functions import FunctionRef
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.kxgxyo.generator", "kxgxyo_request"
        ),
        layout=SourceLayout(
            wrap=FunctionRef(
                "esolangs.languages.kxgxyo.wrapping", "_kxgxyo", ("program", "width")
            ),
            wrap_balance=FunctionRef(
                "esolangs.languages.kxgxyo.wrapping", "_balance_kxgxyo", ("program",)
            ),
        ),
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
        # A byte 0 is a zero a ``z`` test sees with no arithmetic.
        alphabet=("\x00", "\x01"),
        input_shape="char_stream",
        note="Bytes 0/1 encode inputs; the program prints its answer, "
        "then spins in a loop that only an exact repeat ends.",
    ),
)
