"""FALSE's stack, variables and frames, priced in one pass over the source."""

_LIMIT = 1 << 31

#: An integer's range, or a lambda's span.
type _Range = tuple[int, int]
type _Value = tuple[bool, int, int]
type _Run = tuple[tuple[_Value, ...], int, int]


def _bits(value: int) -> int:
    return max(1, value.bit_length()) + (value < 0)


def _width(value: _Value) -> int:
    span, low, high = value
    return _bits(low) + _bits(high) if span else max(_bits(low), _bits(high))


def _wrap(value: int) -> int:
    return (value + _LIMIT) % (2 * _LIMIT) - _LIMIT


def _and(x: _Range, y: _Range) -> _Range:
    if y == (1, 1):  # a low bit: every read and every normalized answer
        return (0, 1) if x[0] != x[1] else (x[0] & 1, x[0] & 1)
    if min(x[0], y[0]) < 0:
        return min(x[0], y[0]), max(x[1], y[1])
    return (x[0] & y[0] if x[0] == x[1] and y[0] == y[1] else 0), min(x[1], y[1])


def _combine(command: str, x: _Range, y: _Range) -> _Range:
    """Return the range of ``x command y``."""
    if command == "&":
        return _and(x, y)
    if command == "|":
        assert min(x[0], y[0]) >= 0
        assert max(x[1], y[1]) <= 1
        return max(x[0], y[0]), max(x[1], y[1])
    if command == ">":
        return (-1 if x[1] > y[0] else 0), (-1 if x[0] > y[1] else 0)
    if command == "=":
        if x[1] < y[0] or y[1] < x[0]:
            return 0, 0
        return -1, (-1 if x[0] == x[1] == y[0] == y[1] else 0)
    ends = {
        "+": (x[0] + y[0], x[1] + y[1]),
        "-": (x[0] - y[1], x[1] - y[0]),
        "*": tuple(a * b for a in x for b in y),
    }[command]
    low, high = min(ends), max(ends)
    return (low, high) if low >= -_LIMIT and high < _LIMIT else (-_LIMIT, _LIMIT - 1)


class _Pricer:
    """Run the source once over value ranges, joining a ``?``'s two outcomes."""

    def __init__(self, source: str) -> None:
        self.source = source
        self.variables: dict[str, _Value] = {}
        self._memo: dict[tuple[int, int, tuple[_Value, ...]], _Run] = {}
        self._close: dict[int, int] = {}
        opens: list[int] = []
        for at, command in enumerate(source):
            if command == "[":
                opens.append(at)
            elif command == "]":
                self._close[opens.pop()] = at

    def run(self, start: int, end: int, below: tuple[_Value, ...]) -> _Run:
        """Return the final stack, the stack's peak and the frames' peak."""
        key = start, end, below
        if key in self._memo:
            return self._memo[key]
        stack = list(below)
        held = sum(map(_width, stack))
        frames = _bits(start) + _bits(end)
        at = start
        while at < end:
            at, high, deep = self._step(at, end, stack)
            held = max(held, high, sum(map(_width, stack)))
            frames = max(frames, deep, _bits(at) + _bits(end))
        self._memo[key] = tuple(stack), held, frames
        return self._memo[key]

    def _step(self, at: int, end: int, stack: list[_Value]) -> tuple[int, int, int]:
        """Advance one command; return the next offset and its inner peaks."""
        source = self.source
        command, after = source[at], at + 1
        if command.isdigit():
            while after < end and source[after].isdigit():
                after += 1
            value = _wrap(int(source[at:after]))
            stack.append((False, value, value))
        elif command == "^":
            stack.append((False, ord("0"), ord("1")))
        elif command == "$":
            stack.append(stack[-1])
        elif command == "\\":
            stack[-2:] = stack[:-3:-1]
        elif command == "[":
            after = self._close[at] + 1
            stack.append((True, at + 1, after - 1))
        elif command == "~":
            _, low, high = stack.pop()
            stack.append((False, -1 - high, -1 - low))
        elif command in "%.":
            stack.pop()
        elif command == "O":
            # The lookup's pick: any of the entries its bits can name.
            _, low, high = stack.pop()
            entries = stack[len(stack) - 1 - high : len(stack) - low]
            stack.append(
                (False, min(x[1] for x in entries), max(x[2] for x in entries))
            )
        elif command in "&|>=+-*":
            y, x = stack.pop(), stack.pop()
            stack.append((False, *_combine(command, x[1:], y[1:])))
        elif command.islower():
            # The reference, its index, is a value until ``:`` or ``;`` takes it.
            high = sum(map(_width, stack)) + _bits(ord(command) - ord("a"))
            deep = _bits(after) + _bits(end)
            if source[after] == ":":
                self.variables[command] = stack.pop()
            else:
                stack.append(self.variables[command])
            return after + 1, high, deep
        elif command in "!?":
            return after, *self._call(command, after, end, stack)
        else:
            assert command.isspace(), command
        return after, 0, 0

    def _call(
        self, command: str, after: int, end: int, stack: list[_Value]
    ) -> tuple[int, int]:
        _, start, stop = stack.pop()
        _, low, high = stack.pop() if command == "?" else (False, 1, 1)
        here = _bits(after) + _bits(end)
        if low == high == 0:
            return 0, here
        out, held, frames = self.run(start, stop, tuple(stack))
        if low <= 0 <= high:
            # Skipped or run, a body leaves the same height, but for the
            # lookup's, which pushes a whole group over the one it replaces.
            spare = len(out) - len(stack)
            assert spare >= 0
            out = out[:spare] + tuple(
                x if x == y else (False, min(x[1], y[1]), max(x[2], y[2]))
                for x, y in zip(out[spare:], stack, strict=True)
            )
        stack[:] = out
        return held, here + frames


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """P: the stack's, variables' and frames' peaks, each over every input."""
    pricer = _Pricer(program)
    _, stack, frames = pricer.run(0, len(program), ())
    return {"P": stack + frames + sum(map(_width, pricer.variables.values()))}
