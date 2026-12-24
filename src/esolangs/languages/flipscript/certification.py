"""Certification facts owned by Flipscript."""

from esolangs.registry._certification import CertificationSpec

CERTIFICATION = CertificationSpec(
    # Parity loops over its inputs: only the profile integer's digits grow.
    size_bound=lambda n: 121 + n // 2,
)
