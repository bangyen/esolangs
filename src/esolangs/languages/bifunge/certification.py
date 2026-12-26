"""Certification facts owned by Bifunge."""

import random

from esolangs.registry._certification import CertificationSpec

CERTIFICATION = CertificationSpec(
    # An unfolded one-input table's grid is as long as a random table's: 3,149
    # chars at eight inputs, against 955 folded (2026-12-26).
    folding_probe=(
        f"{random.Random(1847).getrandbits(256):0256b}",
        ("0" * 128 + "1" * 128, "0011" * 64, "01" * 128),
    ),
)
