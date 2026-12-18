"""Fixed-length positive masks for lazy Boolean lookup."""

from functools import cache

# Printable Latin-1 operator tokens, excluding dot and soft hyphen.
_DIGITS = """!"#':;<>?@[\\]^_`~¡¢£¤¥¦§¨©«¬®¯°±\xb4¶·\xb8»¿\xd7÷"""
_OPERATORS = "".join(
    f"{symbol}x=x*40+{digit}\n" for digit, symbol in enumerate(_DIGITS)
)
_EXTRACT = "F(x,y)=(x%(2*y)-x%y)&1\n"


def _places(radix: int, limit: int) -> int:
    """Return the smallest d with radix**d >= limit, using integer arithmetic."""
    low, high = 0, limit.bit_length()
    while high - low > 1:
        mid = (low + high) // 2
        if radix**mid < limit:
            low = mid
        else:
            high = mid
    return high


def chunk_inputs(n: int) -> int:
    """Inputs a chunk indexes: chunks of at most n^2 bits.

    Every intermediate and each chunk's conversion stay poly n.  Wider is
    shorter (n=15 random: 13,792 chars at the old 4n-bit cap, 8,428 at n^2),
    but one T-bit chunk makes base-40 conversion quadratic (1.47 s at n=18
    against 0.16 s at n=16).
    """
    return min(n, (n * n).bit_length() - 1)


@cache
def _layout(n: int) -> tuple[int, int, int, int]:
    """Return size, low input count, decimal offset and base-40 digit count."""
    k = chunk_inputs(n)
    width = 1 << k
    scale = 1 << width
    blocks = 1 << (n - k)
    places = _places(10, scale)
    offset = ((10**places + scale - 1) // scale) * scale
    digits = _places(40, 2 * scale)
    fixed = len(_EXTRACT + "F(,2**)") + 1 + 6 * (k - 1) + 5 * (blocks - 1)
    decimal = blocks * (places + 1)
    packed = len(_OPERATORS) + blocks * (digits + 1)
    if packed < decimal:
        return fixed + packed, k, scale, digits
    return fixed + decimal, k, offset, 0


def lookup_size(n: int) -> int:
    """Return the emitted lookup length for n >= 5."""
    return _layout(n)[0]


def lookup(table: str, names: str, prefix: str = "") -> str:
    """Select a positive chunk lazily, then extract its addressed bit."""
    n = len(table).bit_length() - 1
    _, k, offset, digits = _layout(n)
    width = 1 << k
    parts = [_OPERATORS if digits else "", _EXTRACT, prefix, "F("]

    def emit(start: int, depth: int) -> None:
        if depth == n - k:
            value = offset + int(table[start : start + width][::-1], 2)
            if digits:
                for _ in range(digits):
                    value, digit = divmod(value, 40)
                    parts.append(_DIGITS[digit])
                parts.append("0")
            else:
                parts.append(str(value))
            return
        parts.append(f"({names[depth]}&")
        emit(start + (1 << (n - depth - 1)), depth + 1)
        parts.append("|")
        emit(start, depth + 1)
        parts.append(")")

    emit(0, 0)
    index = names[n - k]
    for name in names[n - k + 1 : n]:
        index = f"({index}*2+{name})"
    parts.append(f",2**{index})")
    return "".join(parts)


def lookup_commands(n: int, program: str) -> int:
    """Return the longest lookup path, attained by every row answering one."""
    if not program.startswith((_EXTRACT, _OPERATORS)):
        return 0
    last = program.rsplit("\n", 1)[1]
    head, _, call = last.partition("|") if last.startswith("0&") else ("", "", last)
    named = head.count("&")
    n = sum(1 for c in set(call) if c.islower())
    _, k, _, digits = _layout(n)
    return (
        6 * n
        + 2 * k
        + 26
        + (2 * named + 4 if named else 0)
        + (40 + 12 * digits if digits else 0)
    )
