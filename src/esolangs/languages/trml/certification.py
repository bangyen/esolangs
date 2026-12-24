"""Trml's folding probe uses the generic tree."""

from esolangs.registry._certification import CertificationSpec

# A random table of six inputs, and its second half as a table that ignores the
# first: a state machine answers smaller ones, folded or not, in one size.
_TABLE = f"{0x47E590274EF98C04:064b}"
CERTIFICATION = CertificationSpec(folding_probe=(_TABLE, (_TABLE[32:] * 2,)))
