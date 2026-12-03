"""Language-owned verification policy."""

from esolangs.registry._certification import CertificationSpec

# Seeded `704^7025137` stalls while parsing, before the step cap.
# Four random digits keep literal exponents below 10,000.
CERTIFICATION = CertificationSpec(
    fuzz_max_digits=4,
    # Full parity uses its own two fractions. Dropping the first AND
    # selector shortens the DAG from 75 to 47 chars (79 with folding disabled).
    folding_probe=("00000001", ("00010001",)),
)
