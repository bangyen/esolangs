"""Certification facts owned by Pilas."""

from esolangs.registry._certification import CertificationSpec

CERTIFICATION = CertificationSpec(
    # Parity loops over its inputs: a read each is all that grows.
    size_bound=lambda n: 70 + n,
)
