"""Language-owned verification policy."""

from esolangs.registry._certification import CertificationSpec

CERTIFICATION = CertificationSpec(
    # Chunks widen from eight rows to sixteen at 11 essential inputs, so
    # parity's 3,699/5,622/14,817 chars at 8/10/12 differ by 4.78; the rungs
    # sit past the switch: 9,551, 24,852 and 83,494 chars, ratio 3.83.
    scaling_rungs=(11, 13, 15),
)
