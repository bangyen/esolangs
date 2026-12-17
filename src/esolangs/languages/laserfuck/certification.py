"""Language-owned verification policy."""

from esolangs.registry._certification import CertificationSpec

CERTIFICATION = CertificationSpec(
    # Parity takes the snaked lookup at n=8 (2,896 units, by area under the
    # shared route's 2,218) and the shared route from n=10: 2,794, 3,370 and
    # 3,946 units at 10, 12 and 14, a difference ratio of 1.0.
    scaling_rungs=(10, 12, 14),
)
