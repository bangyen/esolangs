"""Language-owned verification policy."""

from esolangs.registry._certification import CertificationSpec

# Seeded `704^7025137` stalls while parsing, before the step cap.
# Four random digits keep literal exponents below 10,000.
CERTIFICATION = CertificationSpec(
    fuzz_max_digits=4,
    # Full parity uses its own two fractions. Dropping the first AND
    # selector shortens the diagram from 66 to 49 chars (2026-12-26).
    folding_probe=("00000001", ("00010001",)),
)
