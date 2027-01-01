"""Runtime capabilities for Deadfish."""

from esolangs.languages.deadfish.lifecycle import CAPABILITIES
from esolangs.registry._contracts import BooleanContract
from esolangs.registry._language import LanguageDeclaration
from esolangs.runtime._definition import RuntimeSpec

LANGUAGE = LanguageDeclaration(
    "Deadfish",
    RuntimeSpec(
        "deadfish",
        reads_stdin=False,
        category="register_based",
        foreign="comment",
        commands="idsoh",
        machine_preparation="prepare_machine",
        completion_entrypoint="_execute",
        capabilities=CAPABILITIES,
    ).with_native_plan(),
    contract=BooleanContract(
        answer_pattern=r"\A([01])\n\Z",
        note="Deadfish's o prints the accumulator and a newline; the answer is "
        "that number, 0 or 1",
    ),
    id="deadfish",
)
