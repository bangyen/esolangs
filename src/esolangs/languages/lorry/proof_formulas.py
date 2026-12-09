"""Prefix terms for Lorry's worst case: every input essential, row 1...1.

Counted from the construction's closed forms, not the program text.
"""

from esolangs.languages.lorry.generator import _plan


def prefix_terms(n: int, _program: str) -> dict[str, int]:
    """Return the worst case's prefix terms at n >= 2.

    P prefix chars, Q its steps on row 1...1, K peak tank, R peak depot,
    V peak tape bits.

    Unary (plan 0): input k adds 2^(n-k) in 4k+2w+7 chars, each run once.
    Horner over m inputs doubles through scratch d: depot n+1 for input 2,
    whose depot is still full, then the emptied depot 2.  Stage k costs
    12d+26+4k+9 chars and 4d+4k+17+(12d+26)(2^(k-1)-1) steps; the x 2^j
    loop (d = 2) 12d+22+2W chars, 6+(2^m-1)(4d+2W+6) steps, and its return
    4d+2+(2^m-1)W(4d+8).
    """
    s, m = n + 1, _plan(n, list(range(1, n + 1)))
    unary = sum(4 * k + 2 * (1 << (n - k)) + 7 for k in range(m + 1 if m else 1, n + 1))
    if not m:
        top = (1 << (n - 1)) + 2
        return {"P": unary, "Q": unary, "K": max(top, 5), "R": n, "V": 2 * n}
    j, w = n - m, 1 << (n - m)

    def scratch(k: int) -> int:
        return s if k == 2 else 2

    chars = sum(12 * scratch(k) + 35 + 4 * k for k in range(2, m + 1))
    steps = sum(
        4 * scratch(k) + 4 * k + 17 + (12 * scratch(k) + 26) * ((1 << (k - 1)) - 1)
        for k in range(2, m + 1)
    )
    c, d = (1 << m) - 1, 2
    chars += 12 * d + 22 + 2 * w
    steps += 6 + c * (4 * d + 2 * w + 6) + 4 * d + 2 + c * w * (4 * d + 8)
    return {
        "P": chars + unary,
        "Q": steps + unary,
        "K": max(2 * s + 2, 2 * d + w) if j else 2 * s + 2,
        "R": s,
        "V": 3 * n - 1,
    }


def size_terms(n: int, program: str) -> dict[str, int]:
    """Return P alone, for the scaling bound."""
    return {"P": prefix_terms(n, program)["P"]}


def step_terms(n: int, program: str) -> dict[str, int]:
    """Return Q alone, for the execution bound."""
    return {"Q": prefix_terms(n, program)["Q"]}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Return P, K, R and V, for the workspace bound."""
    terms = prefix_terms(n, program)
    return {name: terms[name] for name in "PKRV"}
