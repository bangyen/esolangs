"""Constant paths and Church-pair envelopes, also bounding majority identities."""


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Mark the constant spine and count the source's combinators.

    C marks the constant spine; the majority replacement stays below the
    tree bound. A counts every combinator in the source and N its 1s: only
    the head is rewritten and a row follows one path through the let-bound
    levels, so each source combinator reaches the head at most once, a 1
    twice (it becomes K).
    """
    return {
        "C": int(program.startswith("A0")),
        "A": sum(char not in "()" for char in program),
        "N": program.count("1"),
    }
