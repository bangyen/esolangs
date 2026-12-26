"""Language-owned verification policy."""

from esolangs.registry._certification import CertificationSpec

CERTIFICATION = CertificationSpec(
    # Retain the even scaling rungs across bias phases; parity measures
    # 282/325/374 chars there (2026-12-26).
    scaling_rungs=(10, 12, 14),
)
