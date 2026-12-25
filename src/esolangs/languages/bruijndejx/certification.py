"""Certification facts owned by Bruijndejx."""

from esolangs.registry._certification import CertificationSpec

CERTIFICATION = CertificationSpec(
    # Parity repeats its trees, which the list names once; these are distinct.
    folding_probe=(
        "00011011",
        ("11110000", "00001111", "11001100", "00110011", "10101010", "01010101"),
    ),
)
