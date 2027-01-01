"""Runtime and compiler capabilities for _@/"."""

from dataclasses import dataclass

from esolangs.languages.at_slash_quote.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    LanguageDeclaration,
)
from esolangs.runtime._definition import LineSourcePolicy, RuntimeSpec


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import GenerationRequest
    from esolangs.registry._backend import BooleanBackend, Shape, SourceLayout
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.at_slash_quote.generator", "at_slash_quote_request"
        ),
        layout=SourceLayout(
            no_wrap="a row is a tile row and the table is indexed by column",
            grid=True,
        ),
        # Not a tree: the data pointer walks to one table cell.
        shape=Shape.LOOKUP,
    )


@dataclass(frozen=True)
class _Declaration(LanguageDeclaration):
    # A title cannot start with an underscore; the page displays one.
    _wiki_title = '@/"'


LANGUAGE = _Declaration(
    '_@/"',
    RuntimeSpec(
        "at_slash_quote",
        category="grid_based",
        foreign="cell",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        random=True,
        source_policy=LineSourcePolicy(),
        empty_program='_@/" program cannot be empty',
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(input_shape="char_stream"),
    id="at_slash_quote",
)
