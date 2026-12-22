"""Named witnesses for the generated resource bounds."""


def balanced_size_witness(n: int) -> str:
    """Fill each layer with as many distinct ordered pairs as it can hold."""
    layer = ["0", "1"]
    for depth in range(n - 1, -1, -1):
        width = len(layer)
        count = min(1 << depth, width**2)
        if count < width:
            # With half as many parents, a matching uses every child once.
            layer = [layer[i] + layer[i + 1] for i in range(0, width, 2)]
        else:
            # Every nonzero cyclic offset contributes one edge per side to
            # every child. The final offset, if needed, is the diagonal.
            layer = [
                left + layer[(index + shift) % width]
                for shift in range(1, count // width + 1)
                for index, left in enumerate(layer)
            ]
    return layer[0]
