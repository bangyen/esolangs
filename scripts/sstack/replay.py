"""Replay a size witness with the historical SStack generator on PYTHONPATH."""

# ruff: noqa: SLF001 -- replay the historical lexer, parser and execution kernel.

from array import array
from importlib import import_module
from random import Random
from sys import argv

from .witnesses import middle_witness, tail_witness

# The historical parser normally stores an offset for every source character.
# Intern its token translations and retain only a four-byte target per command.
type _Op = tuple[str, int, int, int]


class _Image:
    def __init__(self, source: str) -> None:
        native = import_module("esolangs.languages.sstack.interpreter")
        self.ids = bytearray()
        self.targets = array("I")
        self.ops: list[_Op] = []
        labels: dict[str, int] = {}
        frames: list[int] = []
        pos = 0
        for match in native._TOKEN.finditer(source):
            assert match.start() == pos
            pos = match.end()
            token = match.group()
            if token not in labels:
                labels[token] = len(self.ops)
                if token.startswith("["):
                    op = native._parse(token + "]")[0]
                elif token == "]":
                    op = ("]", 0, 0, 0)
                else:
                    (op,) = native._parse(token)
                self.ops.append(op)
            index = len(self.ids)
            target = 0
            if token == "]":
                target = frames.pop()
                self.targets[target] = index + 1
            elif token.startswith("["):
                frames.append(index)
            self.ids.append(labels[token])
            self.targets.append(target)
        assert pos == len(source)
        assert not frames

    def __len__(self) -> int:
        return len(self.ids)

    def __getitem__(self, index: int) -> _Op:
        kind, x, y, _ = self.ops[self.ids[index]]
        return kind, x, y, self.targets[index]


def verify(n: int) -> None:
    """Emit the default program and check its size and 152 boundary and seeded rows."""
    assert 21 <= n <= 26
    generator = import_module("esolangs.languages.sstack.generator")
    native = import_module("esolangs.languages.sstack.interpreter")
    registry = import_module("esolangs.registry")
    runtime = import_module("esolangs.runtime.io")
    table = middle_witness(n) if n < 26 else tail_witness(n)
    slots = 1 << (n - 2)
    expected = (
        69 * slots - 24 + 12 * (n % 3) - 30 * max(0, n % 3 - 1)
        if n < 26
        else 41 * slots + 820
    )
    source = generator.sstack(table)
    assert len(source) == expected
    image = _Image(source)
    encode = registry.LANGUAGES["SStack"].contract.row_encoder("SStack")
    rng = Random(n)
    rows = (
        0,
        1,
        len(table) - 1,
        len(table) // 2,
        *(rng.randrange(len(table)) for _ in range(148)),
    )
    for row in rows:
        io = runtime.ScriptedIO(encode([int(bit) for bit in f"{row:0{n}b}"]))
        native._execute(image, io)
        assert io.getvalue() == table[row]
    print(f"{n} inputs, {len(source)} characters, {len(rows)} rows passed")


if __name__ == "__main__":
    verify(int(argv[1]))
