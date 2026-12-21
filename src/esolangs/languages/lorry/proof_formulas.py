"""Terms for Lorry's worst case: every input essential, row 1...1.

Counted from the construction's closed forms, not the program text.
"""

from esolangs.languages.lorry.generator import TOP_LEVEL, _gray, _plan, _widths


def _prefix_costs(n: int, inputs: int) -> tuple[int, int, int]:
    """Return the folded inputs, and the prefix's chars and steps on row 1...1.

    Unary (plan 0): input k adds w = 2^(inputs-k) in 4k+2w+7 chars, each run
    once.  Horner over m inputs doubles through scratch d: depot n+1 for
    input 2, whose depot is still full, then the emptied depot 2.  Stage k
    costs 12d+26+4k+9 chars and 4d+4k+17+(12d+26)(2^(k-1)-1) steps; the x 2^j
    loop (d = 2) 12d+22+2W chars, 6+(2^m-1)(4d+2W+6) steps, and its return
    4d+2+(2^m-1)W(4d+8).
    """
    m = _plan(n, list(range(1, inputs + 1)))
    chars = sum(
        4 * k + 2 * (1 << (inputs - k)) + 7
        for k in range(m + 1 if m else 1, inputs + 1)
    )
    steps = chars
    if not m:
        return m, chars, steps
    w = 1 << (inputs - m)
    for k in range(2, m + 1):
        d = n + 1 if k == 2 else 2
        chars += 12 * d + 35 + 4 * k
        steps += 4 * d + 4 * k + 17 + (12 * d + 26) * ((1 << (k - 1)) - 1)
    c, d = (1 << m) - 1, 2
    chars += 12 * d + 22 + 2 * w
    steps += 6 + c * (4 * d + 2 * w + 6) + 4 * d + 2 + c * w * (4 * d + 8)
    return m, chars, steps


def prefix_terms(n: int, _program: str) -> dict[str, int]:
    """Return the chain's prefix terms at n >= 2.

    P prefix chars, Q its steps on row 1...1, K peak tank, R peak depot,
    V peak tape bits.
    """
    s = n + 1
    m, chars, steps = _prefix_costs(n, n)
    if not m:
        top = (1 << (n - 1)) + 2
        # A complemented input's scratch is one depot more, at n = 7: none
        # ships at n = 4 (every table), and through n = 6 the program is
        # short enough to save the bit (736 chars against 1,031).
        extra = int(n == 7)
        return {
            "P": chars,
            "Q": steps,
            "K": max(top, 5),
            "R": n + extra,
            "V": 2 * n + extra,
        }
    tank = 2 * s + 2
    return {
        "P": chars,
        "Q": steps,
        "K": max(tank, 4 + (1 << (n - m))) if n > m else tank,
        "R": s,
        "V": 3 * n - 1,
    }


def _shift_chars(count: int, first: int, last: int) -> int:
    moves = sum(12 * k + 2 for k in range(first + 1, last + 1))
    return 2 * (4 * count + 1) + 2 + 8 * first + 4 + moves


def chunk_terms(n: int) -> dict[str, int]:
    """Return the chunked lookup's terms at n >= 9.

    G chunks of D digits.  A chunk past the first costs 7 to count off and a
    trip 4(D+1) to travel, 2 a unit up and 1 a unit down.  A digit's levels
    move at most 8G+7 in all and end at most 23 up, so every trip and guard
    together take 11G + 16GD + 22D - 7, where 4GD = 2^n.  F adds the prefix,
    the loading of the low inputs and the decoder, all run once but the
    decoder's loops, whose other passes are Q.
    """
    bits, digits = _widths(n)
    high = n - bits
    last = digits + 1
    which = max(n + 1, last + 1)
    offset = which + 1
    _, chars, steps = _prefix_costs(n, high)
    fixed = chars + 22 * digits - 7
    for i in range(bits):
        d, w = (which, bits - 3 - i) if i < bits - 2 else (offset, bits - 1 - i)
        fixed += 4 * (high + 1 + i) + 3 + 4 * d + 2 * (1 << w)
    drained = range(3, min(last, 6) + 1)
    pick, place = _shift_chars(which, 2, last), _shift_chars(offset, 3, 6)
    fixed += pick + place + sum(8 * k + 4 for k in drained) + 21
    for level in range(1, TOP_LEVEL + 1):
        flipped = _gray(level) ^ _gray(level - 1)
        d = 3 + flipped.bit_length() - 1
        fixed += 11 + 4 * d + (2 if _gray(level) & flipped else 0)
    # A unit moves from depot k in 8k steps and drains from it in 4k + 2; the
    # digit d places up moves d times at most, and each bit at most three.
    hops = sum(8 * k for d in range(1, digits) for k in range(3, d + 3))
    loops = (digits - 1) * (pick + TOP_LEVEL * 10) + TOP_LEVEL * hops
    loops += TOP_LEVEL * sum(4 * k + 2 for k in drained)
    loops += 3 * place + 8 * (4 + 5 + 4 + 6 + 5 + 4) + 3 * 14
    return {
        "G": 1 << high,
        "F": fixed,
        "Q": steps - chars + loops,
        "K": 2 * last + TOP_LEVEL * digits,
        "R": offset,
        # Depot 1 holds the chunk index; tested inputs keep a bit apiece.
        "V": high + digits * TOP_LEVEL.bit_length() + max(0, n - last) + bits,
    }


def size_terms(n: int, program: str) -> dict[str, int]:
    """Return P, or G and F, for the scaling bound."""
    if n < 9:
        return {"P": prefix_terms(n, program)["P"], "G": 0, "F": 0}
    terms = chunk_terms(n)
    return {"P": 0, "G": terms["G"], "F": terms["F"]}


def step_terms(n: int, program: str) -> dict[str, int]:
    """Return Q, and G and F from n = 9, for the execution bound."""
    if n < 9:
        return {"Q": prefix_terms(n, program)["Q"], "G": 0, "F": 0}
    terms = chunk_terms(n)
    # The chain races at n = 9 and 10: shorter text, but its own index loops.
    chain = prefix_terms(n, program)
    loops = max(terms["Q"], chain["Q"] - chain["P"] if n < 11 else 0)
    return {"Q": loops, "G": terms["G"], "F": terms["F"]}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Return the size bound S, K, R and V, for the workspace bound.

    The chain races at n = 9 and 10, so the chunks' peaks cover its own.
    """
    chain = prefix_terms(n, program)
    if n < 9:
        return {"S": 12 * 2**n + 11 + chain["P"]} | {k: chain[k] for k in "KRV"}
    chunks = chunk_terms(n)
    return {"S": 4 * 2**n + 11 * chunks["G"] + chunks["F"]} | {
        name: max(chain[name], chunks[name]) for name in "KRV"
    }
