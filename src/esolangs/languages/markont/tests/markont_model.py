"""Model Markont from https://esolangs.org/wiki/Markont (138325).

A blind reader's copy (2026-12-10), written from the page alone.  Two of our
Decisions are built in, both given to the copy by its brief: the final last
trade prices are the output, a ``SYMBOL PRICE`` line each (the brief asked
for no final newline; one is added here, framing only), and the active
block chosen is the first in program order.  The order book was added to
the output on 2026-12-29, when no-output dumps became the whole state; the
dump style then put it first, ``Book: BUY|SELL count SYMBOL LIMIT
price, ...`` (or ``... MARKET``), and the prices after it, ``Price SYMBOL:
price``.  Its tokens, runs of letters, digits and ``_``, already need
whitespace between two words or numbers and none around punctuation, as
our third Decision reads.
"""

# ruff: noqa: C901 -- the blind copy keeps its parser and loop.

import random
import re

_TOK = re.compile(r"\s*(?:([A-Za-z0-9_]+)|(.))", re.DOTALL)


def _tokens(src):
    out = []
    pos = 0
    n = len(src)
    while pos < n:
        m = _TOK.match(src, pos)
        if not m:
            break
        if m.group(1) is None and m.group(2) is None:
            break
        out.append(m.group(1) if m.group(1) is not None else m.group(2))
        pos = m.end()
    return out


def _sym(t):
    return t.isascii() and t.isalpha() and t.isupper()


def _num(t):
    return t.isascii() and t.isdigit()


def _parse(src):
    t = _tokens(src)
    i = 0
    blocks = []
    order = []

    def seen(s):
        if s not in order:
            order.append(s)

    def need(x):
        nonlocal i
        if i >= len(t) or t[i] != x:
            raise ValueError
        i += 1

    while i < len(t):
        need("when")
        need("(")
        if i >= len(t) or not _sym(t[i]):
            raise ValueError
        s = t[i]
        i += 1
        seen(s)
        if i >= len(t) or t[i] not in "<>" or len(t[i]) != 1:
            raise ValueError
        op = t[i]
        i += 1
        if i >= len(t) or not _num(t[i]):
            raise ValueError
        k = int(t[i])
        i += 1
        need(")")
        need("{")
        ins = []
        while i < len(t) and t[i] != "}":
            if t[i] not in ("BUY", "SELL"):
                raise ValueError
            buy = t[i] == "BUY"
            i += 1
            if i >= len(t) or not _num(t[i]):
                raise ValueError
            cnt = int(t[i])
            i += 1
            if i >= len(t) or not _sym(t[i]):
                raise ValueError
            sy = t[i]
            i += 1
            seen(sy)
            if i >= len(t):
                raise ValueError
            if t[i] == "MARKET":
                price = None
                i += 1
            elif t[i] == "LIMIT":
                i += 1
                if i >= len(t) or not _num(t[i]):
                    raise ValueError
                price = int(t[i])
                i += 1
            else:
                raise ValueError
            ins.append((buy, cnt, sy, price))
        need("}")
        blocks.append((s, op, k, ins))
    return blocks, order


def run(source, stdin, max_steps):
    """Return ``ok``, ``err`` or ``cap`` and the state printed at a halt."""
    del stdin  # the page has no input
    try:
        blocks, order = _parse(source)
    except ValueError:
        return ("err", "")
    last = dict.fromkeys(order, 0)
    # book[sym] = (buys, sells); each dict price(None=market) -> count
    book = {s: ({}, {}) for s in order}
    steps = 0

    def fmt():
        listed = []
        for s in order:  # the order book, as the page's example lists it
            for side, orders in zip(("BUY", "SELL"), book[s], strict=True):
                listed += [
                    f"{side} {orders[price]} {s} LIMIT {price}"
                    for price in sorted(p for p in orders if p is not None)
                ]
                if orders.get(None):
                    listed.append(f"{side} {orders[None]} {s} MARKET")
        out = "Book: " + ", ".join(listed) if listed else "Book:"
        # framing: the book's line, then a price line a symbol
        return out + "\n" + "".join(f"Price {s}: {last[s]}\n" for s in order)

    def active(b):
        s, op, k, _ = b
        return last[s] < k if op == "<" else last[s] > k

    def place(buy, sy, price):
        """Place one order. Returns 'halt' or None."""
        mine, other = (book[sy][0], book[sy][1]) if buy else (book[sy][1], book[sy][0])
        # crossing opposite orders
        if None in other:
            return "halt"
        if price is None:
            cands = list(other)
        elif buy:
            cands = [p for p in other if p <= price]
        else:
            cands = [p for p in other if p >= price]
        if cands:
            b = max(cands) if not buy else min(cands)
            other[b] -= 1
            if other[b] == 0:
                del other[b]
            last[sy] = b
            return None
        mine[price] = mine.get(price, 0) + 1
        return None

    def crosses_any(buy, sy, price):
        other = book[sy][1] if buy else book[sy][0]
        if None in other:
            return True
        if price is None:
            return bool(other)
        if buy:
            return any(p <= price for p in other)
        return any(p >= price for p in other)

    while True:
        blk = None
        for b in blocks:  # our Decision: the first active block
            if active(b):
                blk = b
                break
        if blk is None:
            return ("ok", fmt())
        steps += 1
        if steps >= max_steps:
            return ("cap", "")
        for buy, cnt, sy, price in blk[3]:
            rem = cnt
            while rem > 0:
                if not crosses_any(buy, sy, price):
                    # bulk insert; opposite side unchanged so none cross
                    take = min(rem, max(0, max_steps - steps))
                    mine = book[sy][0] if buy else book[sy][1]
                    mine[price] = mine.get(price, 0) + take
                    steps += rem
                    if steps >= max_steps:
                        return ("cap", "")
                    rem = 0
                    break
                steps += 1
                if steps > max_steps:
                    return ("cap", "")
                if place(buy, sy, price) == "halt":
                    return ("ok", fmt())
                rem -= 1


def programs(seed, count, examples):
    """Yield random block programs, and examples with a token changed."""
    rng = random.Random(seed)
    words = ["A", "B", "a", "1", "0", "<", ">", "{", "}", "(", "BUY", "SELL", "MARKET"]
    words += ["LIMIT", "when", "BUY1A", "-1", "_"]
    for _ in range(count):
        if rng.random() < 0.2:
            code = rng.choice(examples).split(" ")
            code[rng.randrange(len(code))] = rng.choice(words)
            yield " ".join(code), ""
            continue
        symbols = ["A", "B", "CD"][: rng.randint(1, 3)]
        lines = []
        for _ in range(rng.randint(1, 4)):
            test = f"{rng.choice(symbols)} {rng.choice('<<>')} {rng.randint(0, 8)}"
            lines.append(f"when ( {test} ) {{")
            for _ in range(rng.randint(1, 7)):
                side = rng.choice(["BUY", "SELL"])
                many = rng.choice([0, 1, 1, 1, 2, 3])
                kind = (
                    "MARKET" if rng.random() < 1 / 7 else f"LIMIT {rng.randint(0, 9)}"
                )
                lines.append(f"{side} {many} {rng.choice(symbols)} {kind}")
            lines.append("}")
        code = rng.choice(["\n", " "]).join(lines)
        if rng.random() < 0.04:
            at = rng.randrange(len(code))
            code = code[:at] + rng.choice("A<>{} 1") + code[at + 1 :]
        yield code, ""
