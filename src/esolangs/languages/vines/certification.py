"""Language-owned verification policy."""

from esolangs.registry._certification import CertificationSpec

CERTIFICATION = CertificationSpec(
    # The set-up's rows fill by n=11, its phase and cycle bits all inputs
    # below it: parity's area is 4,950 / 9,810 / 31,280 / 115,584 / 466,000 at
    # n=8..16, differences 4.42 / 3.93 / 4.16 times the last (2026-12-31).
    scaling_rungs=(10, 12, 14),
)
