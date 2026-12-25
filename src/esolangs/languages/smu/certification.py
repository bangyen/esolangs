"""Language-owned verification policy."""

from esolangs.registry._certification import CertificationSpec

CERTIFICATION = CertificationSpec(
    # Parity's walk loops to the input's end, so no length depends on n.
    size_bound=lambda _n: 152,
)
