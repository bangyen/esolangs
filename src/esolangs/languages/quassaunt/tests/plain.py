"""The simplest Quassaunt generator: a variable a row, named by its inputs."""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    words = [
        f"@@{row:0{n}b} @@{bit} %%Empty %%Makecontain %%Store"
        for row, bit in enumerate(table)
    ]
    # A variable holds a set, which only ``%%Concatenateall`` opens.
    words += ["@@ @@ @@", *["%%Inputchar %%Concatenate"] * n]
    return " ".join([*words, "%%Obtain @@ %%Concatenateall %%Printtoconsole"])


ROUTES = {
    "stored definitions": ("_stored", None),
    "records": ("_record_program", None),
    "packed chunks": ("_packed_hex", None),
    "weighted tails": ("_tailed", None),
    "split": ("chained_lookups", ()),
    "state walk": ("walks", ()),
}
