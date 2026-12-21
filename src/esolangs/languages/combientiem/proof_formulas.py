"""Sizes behind the resource bounds: a full diagram's nodes, a full table."""


def layer_caps(n: int) -> list[int]:
    """Bound each layer by its positions and its distinct nonconstant masks."""
    caps = []
    masks = 4
    for height in range(1, n + 1):
        positions = 1 << (n - height)
        caps.append(min(positions, masks - 2))
        masks = min(masks * masks, positions + 2)
    return caps[::-1]


def node_terms(n: int, _: str) -> dict[str, int]:
    """C: the most internal nodes of a diagram."""
    return {"C": sum(layer_caps(n))}


def block_inputs(n: int) -> int:
    """Inputs a block of the longest stored table takes, from six inputs."""
    return 1 if n <= 8 else 2 if n <= 14 else 3


def workspace_terms(n: int, _: str) -> dict[str, int]:
    """C, and S, the longest program from six inputs."""
    k = block_inputs(n)
    size = (1 << (n - k)) + 19 * n + {1: 75, 2: 203, 3: 2923}[k]
    return {**node_terms(n, ""), "S": size}
