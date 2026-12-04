"""Whitespace's folding probe avoids parity, which now counts set bits."""

from esolangs.registry._certification import CertificationSpec

# Ones-count 4, like the folded tables, reads all three inputs, and is not
# symmetric, so it takes the positional literal the folded tables shorten.
CERTIFICATION = CertificationSpec(
    folding_probe=(
        "10101001",
        ("11110000", "00001111", "11001100", "00110011", "10101010", "01010101"),
    )
)
