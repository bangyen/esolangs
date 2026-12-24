"""Certification facts owned by Collatz Multiverse."""

from esolangs.registry._certification import CertificationSpec

CERTIFICATION = CertificationSpec(
    # Parity loops over its inputs: only the exit's constant depends on n.
    size_bound=lambda _n: 678,
)
