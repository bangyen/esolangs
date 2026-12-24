"""Runtime and compiler capabilities for Unary."""

from esolangs.exceptions import GeneratorCapError
from esolangs.languages.unary.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import (
    CompressedSourcePolicy,
    RuntimeSpec,
)

MAX_INPUTS = 9


def check_arity(inputs: int) -> None:
    """Each unrolled input read costs one of the available commands."""
    if inputs > MAX_INPUTS:
        raise GeneratorCapError("Unary unrolled construction: max-inputs=9")


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import GenerationRequest
    from esolangs.generation.wrap import wrap_chars
    from esolangs.registry._backend import BooleanBackend, SourceLayout
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.unary.generator", "unary_request"
        ),
        layout=SourceLayout(
            wrap=wrap_chars,
        ),
        max_inputs=MAX_INPUTS,
        arity_guard=check_arity,
        restrictions=(
            "raw export 32 Mi characters; generation 256 Mi characters; "
            "gzip 256 KiB; table-dependent caps"
        ),
    )


LANGUAGE = LanguageDeclaration(
    "Unary",
    RuntimeSpec(
        "unary",
        source_policy=CompressedSourcePolicy(),
        category="tape_based",
        eof="stores zero",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        input_shape="char_stream",
        answer_mode="termination",
        answer_values=("halts", "diverges"),
        note="Halt means 0, a fixed cycle means 1.",
    ),
    # AND is over the size cap; this copies the second input.
    example=Example(table="0101", bits=(1, 0), expected="", expected_compared=False),
)
