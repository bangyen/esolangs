"""The simplest Quassaunt generator: every set input drops its weight in answers.

The table stands on the stack as one string above, for each input, the characters
it drops and the name of the step after it.  The step is stored as a global.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    step = "?".join(
        (
            "%%Swap?@@?%%Swap?%%Inputchar?%%Empty?%%Makecontain?%%Swap",
            "@@1?%%Empty?%%Makecontain?%%Ifdisjoint",
            "%%Swap?@@?%%Swap?@@?%%Swap?%%Obtain?@@?%%Concatenateall",
            "%%Evaluatereplace",
        )
    )
    words = [f"@@[] @@{step} %%Empty %%Makecontain %%Store @@##Errormessage"]
    for i in range(n):
        words += ["@@[]"] * (i > 0) + ["@@" + "?".join(["%%Tail"] * (1 << i))]
    words.append(f"@@{table} @@ @@ @@[] %%Obtain @@ %%Concatenateall %%Evaluate")
    return " ".join([*words, "%%Head %%Printtoconsole"])


ROUTES = {
    "constants": ("_constant", None),
    "ignored inputs": ("essential_inputs", lambda _table, n: list(range(n))),
    "named chunks": ("_chunked", None),
    "built drop code": ("_horner", None),
    "eight rows a symbol": ("_WITHIN", (2,)),
    "signed weights": ("signed_sums", ()),
}
