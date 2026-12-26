"""Language-owned verification policy."""

from esolangs.registry._certification import CertificationSpec

# Parity is walked in a grid that stays 93 characters from nine inputs to 13
# (2026-12-26), its way in winding, so the rungs that must grow come before.
CERTIFICATION = CertificationSpec(scaling_rungs=(4, 6, 8))
