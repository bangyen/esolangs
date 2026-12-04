"""Source counts bounding the let-bound programs' rewrites."""


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Count the source's combinators.

    Only the head is rewritten and a row follows one path through the
    let-bound levels, so each source combinator reaches the head at most
    once; reads, the output and the halt consume a head too.
    """
    return {"A": sum(char not in "()" for char in program)}
