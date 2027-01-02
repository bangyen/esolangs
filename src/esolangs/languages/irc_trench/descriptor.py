"""Runtime and compiler capabilities for IRC trench."""

from esolangs.languages.irc_trench.lifecycle import CAPABILITIES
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
            "esolangs.languages.irc_trench.generator", "irc_trench_request"
        ),
        layout=SourceLayout(
            layout_balance=True,
            no_wrap="the layers walk a grid; a break moves cells",
            grid=True,
        ),
        # Branch-free: the table, and one ``^`` run per essential input.
        shape=Shape.LOOKUP,
    )


LANGUAGE = LanguageDeclaration(
    "Would you rather read IRC logs while dying in a trench or die in a trench "
    "while reading IRC logs?",
    RuntimeSpec(
        "irc_trench",
        category="grid_based",
        foreign="cell",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        eof="? pushes 0",
    ).with_native_plan(),
    id="irc_trench",
    backend=DeferredBackend(_backend),
    contract=BooleanContract(input_shape="char_stream"),
)
