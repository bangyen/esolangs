"""Rewrites that unpack the stored table."""


def execution_terms(_: int, program: str) -> dict[str, int]:
    """E: one rewrite for each symbol the stored state expands through."""
    *rules, _end, state = program.split("\n")
    bodies = {
        head[0]: tail.replace("R", "")
        for head, separator, tail in (rule.partition("::=") for rule in rules)
        if separator and len(head) == 2 and head[1] == "R" and tail.count("R") == 1
        if len(tail) == 3 and head[0] not in "ab"
    }
    costs: dict[str, int] = {}
    # Every symbol's rule follows those of the two symbols it expands to.
    for name, body in bodies.items():
        costs[name] = 1 + sum(costs.get(symbol, 0) for symbol in body)
    return {"E": sum(costs.get(symbol, 0) for symbol in state)}
