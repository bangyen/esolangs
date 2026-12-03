"""Fill each continuation stack with distinct subtables at each height."""

from itertools import islice, product

from esolangs.languages.stackflow.proof_formulas import level_caps


def resource_tables(n: int) -> tuple[str]:
    """Cover both sides cyclically, then fill with distinct ordered pairs."""
    caps = level_caps(n)
    children = ["01", "10"][: caps[0]]
    for parents in caps[1:]:
        count = len(children)
        shift = parents if parents < count else 1
        cover = [(i, (i + shift) % count) for i in range(min(parents, count))]
        if parents > count:
            used = set(cover)
            rows = len(children[0])
            children.extend(("0" * rows, "1" * rows))
            rest = (
                (a, b)
                for a, b in product(range(count + 2), repeat=2)
                if (a, b) not in used and not (a == b >= count)
            )
            cover.extend(islice(rest, parents - count))
        children = [
            "".join(x + y for x, y in zip(children[a], children[b], strict=True))
            for a, b in cover
        ]
    return (children[0],)
