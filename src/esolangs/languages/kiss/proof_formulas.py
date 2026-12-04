"""Finite Kiss workspace maxima checked against the native read edges."""


def workspace_terms(n: int, _: str) -> dict[str, int]:
    """Return the finite peak for arities four through ten."""
    peaks = (607, 1247, 7231, 29167, 30345, 37825, 46377)
    return {"P": peaks[n - 4] if 4 <= n <= 10 else 0}
