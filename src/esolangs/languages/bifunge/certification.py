"""Certification facts owned by Bifunge."""

import random

from esolangs.registry._certification import CertificationSpec

CERTIFICATION = CertificationSpec(
    # Blanks at a row's end cost no characters, so through six inputs an
    # unfolded one-input tree is 8-17% shorter than a random table's.  At eight
    # it is as long, 3,289 chars, and a folded one takes 851.
    folding_probe=(
        f"{random.Random(1847).getrandbits(256):0256b}",
        ("0" * 128 + "1" * 128, "0011" * 64, "01" * 128),
    ),
)
