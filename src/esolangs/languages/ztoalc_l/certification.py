"""Language-owned verification policy."""

from esolangs.registry._certification import CertificationSpec

CERTIFICATION = CertificationSpec(
    # Parity is counted, so its size is the floor and its ladder: K = 2^9
    # through n = 10 and 2^10 after (18,637 -> 35,691 chars at n = 11).  The
    # rungs sit past that step: 35,824 / 35,924 / 35,978.
    scaling_rungs=(12, 14, 16),
)
