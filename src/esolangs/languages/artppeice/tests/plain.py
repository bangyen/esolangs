"""The simplest artppeice generator: a pass an entry, counted by the row number."""


def plain(table: str) -> str:
    """A 1 sends its place value in words to queue ``1``, a 0 to ``0``, the sink.

    A pass takes one word off the counter and one off the table.  The counter's
    last word, ``P``, lets that pass's digit be the one queue ``P`` prints as it
    quits; the next pass takes a word from an empty queue and halts.  ``E``
    names the queues each pass sends to, so later ones send nothing more.
    """
    n = len(table).bit_length() - 1
    names = "abcdefghijklmnopqrstuvwxyz"[:n]
    lines = [
        "-!- 0 has joined. ()",
        "-!- 1 has joined. ()",
        f"-!- E has joined. ({' '.join(names)} 1 D E)",
    ]
    for i, name in enumerate(names):
        words = " ".join("0" * (1 << (n - 1 - i)))
        lines += [f"-!- {name} has joined.", f"<{name}> {words}", "<E> 0"]
    entries = " ".join("D" if bit == "0" else "0" for bit in table)
    lines += [
        "<E> P",
        f"-!- T has joined. ({entries})",
        "-!- P has joined. ()",
        "-!- D has joined. ()",
        "<1> 0",
        "<T> P",
        "<E> 0 P",
        "<D> 0",
        "<D> 1",
        "<P>",
        "-!- P has quit.",
        "-!- D has quit. ()",
        f"<E> {' '.join(names)} 0 D E",
        "-!- 0 has quit. ()",
    ]
    return "\n".join("00:00:00 " + line for line in lines)


ROUTES = {
    "ignored inputs": (
        "input_weights",
        lambda table, n: ([1 << place for place in reversed(range(n))], table),
    ),
    "weighted sums": ("_summed", None),
    "words of four entries": ("_packed", None),
    "words of two entries": ("_paired", None),
    "walk": ("machine", None),
}
