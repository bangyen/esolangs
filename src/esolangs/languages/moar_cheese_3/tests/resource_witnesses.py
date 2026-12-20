"""Witnesses for the queue, frame and name peaks."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Longest and busiest tables: rare six-answer runs, then shared ones.

    Every input is essential and no quarter constant.  The longest table uses
    each run at most twice, or at n=10 42 of them three times.  The busiest
    names as many runs as it can, each used three times or more.
    """
    size = 1 << n
    if n < 4:
        return ("10" + "1" * (size - 2),)
    count = size // 6 + 1
    # An odd step visits every value before repeating one.
    runs = [(59 + 37 * i) % 64 for i in range(count)]
    tables = [runs]
    if (named := min(size // 18, 64)) > 0:
        tables.append([runs[i % named] for i in range(count)])
    return tuple("".join(f"{run:06b}" for run in runs)[:size] for runs in tables)
