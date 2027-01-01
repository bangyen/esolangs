"""Runtime and compiler capabilities for SendStuff."""

from esolangs.languages.sendstuff.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import BalanceRequest, GenerationRequest
    from esolangs.generation.wrap import TokenWrapper
    from esolangs.registry._backend import BooleanBackend, SourceLayout
    from esolangs.registry._operations import OperationRef
    from esolangs.runtime._program import Program

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, Program](
            "esolangs.languages.sendstuff.generator", "sendstuff_request"
        ),
        layout=SourceLayout(
            wrap=TokenWrapper(WORDS),
            balance=OperationRef[BalanceRequest, Program](
                "esolangs.languages.sendstuff.generator", "sendstuff_balance_request"
            ),
        ),
    )


#: A run of digits may come from several macros: no break falls between them, or
#: at either end of their bodies.  A place's letter (``a-l``, ``q-x``) spells
#: digits too.
WORDS = (
    r"@(?:S|p[0-9]+|[mn]?0*|R?[mn]?[a-lq-x])\([^()]*\)"
    r"|(?:[0-9%]*!(?:S|R?[mn]?(?:0+|%|[a-lq-x]))(?: ?:[^;()]*;| [0-9%])?)+"
    r"|![A-Za-z0-9]+ ?:[^;()]*;|[|<>!@]?[A-Za-z0-9_.%]+|[\s\S]"
)


LANGUAGE = LanguageDeclaration(
    "SendStuff",
    RuntimeSpec(
        "sendstuff",
        foreign="error",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
        category="other",
        eof="an exhausted Input or InputNumber sends nothing, as the spec says",
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        input_shape="char_stream",
        frame_stdin=True,
        note="InputNumber reads the whole record as one decimal number",
    ),
)
