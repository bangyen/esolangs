"""Language-owned verification policy."""

from esolangs.registry._certification import CertificationSpec

CERTIFICATION = CertificationSpec(
    # Parity's walk loops, so only the input count's digits grow.
    size_bound=lambda _n: 182,
)
