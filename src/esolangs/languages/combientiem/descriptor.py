"""Runtime and compiler capabilities for Combientièm."""

from esolangs.languages.combientiem.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import (
    BackendDefinition,
    DeferredBackend,
    Example,
    LanguageDeclaration,
)
from esolangs.runtime._definition import RuntimeSpec

#: The committed example's state at exit; a's Comp entry, the pointer's, is the
#: answer.
EXAMPLE = 'Dictionary: [("a", Comp) = "0"]\nContinuation: ""\nMode: Comp'
#: An input is the character the previous node rebound: ``a`` for 0, ``b`` for 1.
PAIR = ("a", "b")


def _backend() -> BackendDefinition:
    from esolangs.generation.requests import BalanceRequest, GenerationRequest
    from esolangs.generation.template import TemplateLayout
    from esolangs.registry._backend import BooleanBackend, SourceLayout, TemplateSpec
    from esolangs.registry._operations import OperationRef

    return BooleanBackend(
        entrypoint=OperationRef[GenerationRequest, TemplateLayout](
            "esolangs.languages.combientiem.generator", "combientiem_request"
        ),
        layout=SourceLayout(
            no_wrap="a newline inside a definition is appended to it",
            balance=OperationRef[BalanceRequest, TemplateLayout](
                "esolangs.languages.combientiem.generator",
                "combientiem_balance_request",
            ),
        ),
        template=TemplateSpec(pair=PAIR),
    )


#: A quoted string, as the dump's JSON quoting prints it.
_TEXT = r'"(?:[^"\\]|\\.)*"'
#: A dictionary entry: character, mode, definition.
_ENTRY = rf"\({_TEXT}, (?:Interp|Comp)\) = {_TEXT}"

LANGUAGE = LanguageDeclaration(
    "Combientièm",
    RuntimeSpec(
        "combientiem",
        reads_stdin=False,
        category="other",
        foreign="literal",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    backend=DeferredBackend(_backend),
    contract=BooleanContract(
        answer_mode="dump",
        answer_pattern=(
            rf"\ADictionary:(?: {_ENTRY})*"
            rf' \[\({_TEXT}, (?:Interp|Comp)\) = "([01])"\](?: {_ENTRY})*'
            rf"\nContinuation: {_TEXT}\nMode: (?:Interp|Comp)\Z"
        ),
        answer_values=("0", "1"),
        note="The page has no I/O; the whole state is printed at exit, every "
        "dictionary entry with the current definition pointer's bracketed, "
        "the continuation and the mode, and the generated programs leave "
        "that definition 0 or 1",
    ),
    example=Example(expected=EXAMPLE),
)
