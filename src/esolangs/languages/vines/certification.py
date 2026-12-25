"""Language-owned verification policy."""

from esolangs.registry._certification import CertificationSpec

CERTIFICATION = CertificationSpec(
    # Parity walks its states from nine inputs and takes the lookup below.
    scaling_rungs=(10, 12, 14),
)
