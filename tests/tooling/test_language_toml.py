"""Every ``language.toml`` section is one some reader knows."""

import tomllib
from pathlib import Path

#: Each section's reader; a misspelled section is otherwise silently ignored
#: (an ``[audit]`` date would be ignored by the audit reader).
KNOWN = {
    "ablations",  # scripts/docs/ablations.py
    "answer_shape",  # tests/api/test_answer_shape.py
    "stdin_framing",  # tests/api/test_stdin_framing.py
    "audits",  # scripts/docs/audits.py
    "balance_growth",  # tests/generators/test_balance_growth.py
    "catalogue",  # scripts/docs/catalogue.py
    "construction_boundaries",  # scripts/docs/evidence.py
    "curation",  # scripts/docs/curation.py
    "deep_arities",  # tests/proofs/deep
    "evidence",  # scripts/docs/evidence.py
    "generator_sizes",  # checks/generator_sizes.py
    "interpreter_ablations",  # scripts/docs/ablations.py
    "resource_evidence",  # checks/certification/resource_evidence.py
    "proof_status",  # scripts/docs/proof_status.py
    "schemes",  # tests/proofs/_schemes.py
    "semantic_evidence",  # scripts/docs/semantic.py
    "setters",  # tests/proofs/test_conventions.py
    "summaries",  # scripts/docs/io_table.py
    "test_bands",  # tests/support/generator_support.py shared_test_band
}

PACKAGES = Path(__file__).resolve().parents[2] / "src/esolangs/languages"


def test_every_section_is_a_known_one() -> None:
    paths = sorted(PACKAGES.glob("*/language.toml"))
    # An empty glob (a moved package directory) would find nothing stray.
    assert len(paths) > 50
    stray = {
        f"{path.parent.name}: [{section}]"
        for path in paths
        for section in tomllib.loads(path.read_text(encoding="utf-8"))
        if section not in KNOWN
    }
    assert stray == set()
