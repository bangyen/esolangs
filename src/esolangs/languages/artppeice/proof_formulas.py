"""Peak queues, line and cursor of a generated chat."""

from esolangs.generation.reachable import all_row_bounds


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: the most bits over every row."""
    return {"W": all_row_bounds("artppeice", program, n)[1]}
