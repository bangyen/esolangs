"""The simplest oBrainfuck generator: each input moves the head by its place."""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    code = ">>".join("+" * int(bit) for bit in reversed(table)) + ">"
    for k in reversed(range(n)):
        code += f",>>++++++[<<-------->>-]<<[-{'<' * (2 << k)}]"
    return (code + "++++++[<++++++++>-]<.").lstrip(">")


def _every_input(_table: str, n: int) -> list[int]:
    return list(range(n))


ROUTES = {
    "constants": ("_constant", None),
    "ignored inputs": ("essential_inputs", _every_input),
    "two rows a cell": ("_ROWS", 1),
    "raw digits summed": ("_SUMMED", 0),
    "weighted sums": ("signed_sums", []),
    "state walk": ("machine", None),
}
