"""Runtime capabilities for Deadfish."""

from esolangs.languages.deadfish.lifecycle import CAPABILITIES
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
    id="deadfish",
)
