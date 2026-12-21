"""Named witnesses for the generated resource bounds."""

import random

from esolangs.languages.circlefuck import generator
from scripts.docs.evidence import dense


def _backslashes(n: int) -> str:
    """Half the full entries are a backslash and half its complement."""
    total = 1 << n
    plan = min(
        (
            generator._plan(n, [], list(range(n)), "0" * total, low, count, None)
            for low, count in generator._splits(n, quarter=False)
        ),
        key=lambda plan: plan.size,
    )
    full = plan.block // 6
    entries = total // plan.block * full
    codes = ["101110"] * (entries // 2) + ["010001"] * (entries - entries // 2)
    random.Random(n).shuffle(codes)
    skip = plan.first + (plan.block == 256)
    table = ""
    for at in range(0, entries, full):
        rows = "".join(codes[at : at + full]).ljust(plan.block, "0")
        table += rows[plan.block - skip :] + rows[: plan.block - skip]
    return table


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n == 2:
        return ("0100",)
    return (dense(n), _backslashes(n)) if n >= 7 else (dense(n),)
