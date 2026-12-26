"""Language-owned verification policy."""

from esolangs.registry._certification import CertificationSpec

CERTIFICATION = CertificationSpec(
    # Parity is walked: 245 chars at n=8, 251 at 10 (2026-12-26), so three rungs
    # show no slope.
    scaling_rungs=(10, 12),
)
