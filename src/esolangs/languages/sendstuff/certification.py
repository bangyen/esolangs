"""Certification facts owned by SendStuff."""

from esolangs.registry._certification import CertificationSpec

CERTIFICATION = CertificationSpec(
    # Parity from seven inputs is one remainder of the number they spell.
    size_bound=lambda _: 87,
)
