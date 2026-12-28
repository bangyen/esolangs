"""The simplest oBrainfuck generator: each input moves the head by its place."""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    code = ">>".join("+" * int(bit) for bit in reversed(table)) + ">"
    for k in reversed(range(n)):
        code += f",>>++++++[<<-------->>-]<<[-{'<' * (2 << k)}]"
    return (code + "++++++[<++++++++>-]<.").lstrip(">")


ROUTES = {
    "constants": ("_constant", None),
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "groups of two-row cells": ("_grouped", ...),
    "weighted sums": ("signed_sums", []),
    "state walk": ("machine", None),
    "byte wraps": ("_wrap_forms", []),
    "landing cells": ("_landed", None),
    "shared tail": ("_SHARED_TAIL", None),
    "Horner chains": ("_horner", ...),
}
