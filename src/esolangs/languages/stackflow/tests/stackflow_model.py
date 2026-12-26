"""Model StackFlow from https://esolangs.org/wiki/StackFlow (70334).

A blind reader's copy (2026-12-10), written from the page alone.  Our one
Decision, each output symbol printed as its name and a newline, was given
to the copy by its brief.  The copy also follows the page's optional
optimizations (a symbol that halts or pushes itself back discards the stack
under it when pushed); the page says none of them change the semantics.
"""

import random
import re

_SYM = r"`([^`\\\n\r\x0b\x0c\x85\u2028\u2029]+)`"
_SYMRE = re.compile(_SYM)
_PUSH = re.compile(r"push " + _SYM + r" on (\d+)")
_POP = re.compile(r"pop (\d+)")
_RULE = re.compile(r"[ \t]*\* " + _SYM + r": ")
_HEAD = re.compile(r"Stack (\d+)")


class _Err(Exception):  # noqa: N818 -- the copy's name
    pass


def _okname(s):
    return all(c == "\t" or c.isprintable() for c in s)


def _blank(line):
    return line.strip() == ""


def _parse(source):
    lines = source.split("\n")
    n = len(lines)
    i = 0
    stacks = []  # (init list, rules dict)
    while i < n:
        if _blank(lines[i]):
            i += 1
            continue
        l1 = lines[i].rstrip()
        l2 = lines[i + 1].rstrip() if i + 1 < n else None
        m = _HEAD.fullmatch(l1)
        if m and l2 is not None and l2 and set(l2) == {"-"} and len(l2) == len(l1):
            if int(m.group(1)) != len(stacks) + 1:
                raise _Err("stack number")
            j = i + 2
            blk = []
            while j < n and not _blank(lines[j]):
                blk.append(lines[j].rstrip())
                j += 1
            # lines 3.. : blank, init, blank, Rules:, blank, rules
            # a blank line ends the block, so the blank lines are structural
            # parse by consuming the structural blanks explicitly
            k = i + 2

            def need_blank(k):
                if k >= n or not _blank(lines[k]):
                    raise _Err("expected blank")
                return k + 1

            k = need_blank(k)
            if k >= n:
                raise _Err("trunc")
            init = _parse_init(lines[k].rstrip())
            k = need_blank(k + 1)
            if k >= n or lines[k].rstrip() != "Rules:":
                raise _Err("Rules:")
            k = need_blank(k + 1)
            rules = {}
            cnt = 0
            while k < n and not _blank(lines[k]):
                s = lines[k].rstrip()
                sym, rl = _parse_rule_line(s)
                if sym in rules:
                    raise _Err("dup rule")
                rules[sym] = rl
                cnt += 1
                k += 1
            if cnt == 0:
                raise _Err("no rules")
            stacks.append((init, rules))
            i = k
        else:
            while i < n and not _blank(lines[i]):
                i += 1
    return stacks


def _parse_init(s):
    pre = "Initial contents:"
    if not s.startswith(pre):
        raise _Err("Initial contents")
    r = s[len(pre) :]
    out = []
    pos = 0
    while pos < len(r):
        if r[pos] != " ":
            raise _Err("init spacing")
        m = _SYMRE.match(r, pos + 1)
        if not m or not _okname(m.group(1)):
            raise _Err("init symbol")
        out.append(m.group(1))
        pos = m.end()
    if not out:
        raise _Err("empty stack")
    return out


def _parse_rule_line(s):
    m = _RULE.match(s)
    if not m or not _okname(m.group(1)):
        raise _Err("rule line")
    sym = m.group(1)
    pos = m.end()
    items = []
    while True:
        mm = _PUSH.match(s, pos)
        if mm:
            if not _okname(mm.group(1)):
                raise _Err("name")
            items.append(("push", mm.group(1), int(mm.group(2))))
            pos = mm.end()
        else:
            mm = _POP.match(s, pos)
            if mm:
                items.append(("pop", int(mm.group(1))))
                pos = mm.end()
            elif s.startswith("halt", pos):
                items.append(("halt",))
                pos += 4
            else:
                raise _Err("rule item")
        if pos == len(s):
            break
        if not s.startswith("; ", pos):
            raise _Err("separator")
        pos += 2
    last = items[-1]
    if last[0] == "push":
        raise _Err("last must be pop/halt")
    for it in items[:-1]:
        if it[0] != "push":
            raise _Err("non-last non-push")
    if last[0] == "halt":
        if len(items) != 1:
            raise _Err("halt alone")
        return sym, ("halt", [], None)
    nums = [it[2] for it in items[:-1]] + [last[1]]
    if len(set(nums)) != len(nums):
        raise _Err("repeated stack")
    return sym, ("pop", [(it[1], it[2]) for it in items[:-1]], last[1])


def _validate(stacks):
    ns = len(stacks)
    if ns == 0:
        raise _Err("no stacks")
    for idx, (init, rules) in enumerate(stacks, 1):
        for s in init:
            if s not in rules:
                raise _Err("undefined init symbol")
        for kind, pushes, nxt in rules.values():
            for ps, t in pushes:
                if t < 1 or t > ns or ps not in stacks[t - 1][1]:
                    raise _Err("bad push")
            if kind == "pop" and (nxt < 1 or nxt > ns):
                raise _Err("bad pop")
        tail = init[0]
        kind, pushes, _ = rules[tail]
        if kind != "halt" and (tail, idx) not in pushes:
            raise _Err("tail rule")


def run(source, stdin, max_steps):
    """Return ``ok``, ``err`` or ``cap`` and the symbols printed so far."""
    del stdin  # the page has no input
    try:
        stacks = _parse(source)
        _validate(stacks)
    except _Err:
        return "err", ""
    ns = len(stacks)
    rules = [r for _, r in stacks]
    st = [list(init) for init, _ in stacks]  # end = head
    popped = [False] * ns
    popped[0] = True
    for r in rules:
        for kind, _, nxt in r.values():
            if kind == "pop":
                popped[nxt - 1] = True
    isout = [not p for p in popped]
    # symbols that never leave once pushed
    sticky = [
        {s for s, (k, p, _) in r.items() if k == "halt" or (s, i + 1) in p}
        for i, r in enumerate(rules)
    ]
    out = []
    steps = 0
    cur = 0
    while True:
        if steps >= max_steps:
            return "cap", "".join(out)
        stk = st[cur]
        if not stk:
            return "err", "".join(out)
        sym = stk.pop()
        steps += 1
        kind, pushes, nxt = rules[cur][sym]
        if kind == "halt":
            return "ok", "".join(out)
        for ps, number in pushes:
            t = number - 1
            if isout[t]:
                out.append(ps + "\n")
            elif ps in sticky[t]:
                st[t][:] = [ps]
            else:
                st[t].append(ps)
        cur = nxt - 1


def programs(seed, count, examples):
    """Yield random stack programs, and examples with a character changed."""
    rng = random.Random(seed)
    for _ in range(count):
        if rng.random() < 0.2:
            code = list(rng.choice(examples))
            code[rng.randrange(len(code))] = rng.choice("`AB120-: ;\n")
            yield "".join(code), ""
        else:
            yield _program(rng), ""


def _program(rng):
    n = rng.randint(1, 5)
    outs = {n} if n > 1 and rng.random() < 0.8 else set()
    syms = [
        [f"{c}{i}" if rng.random() < 0.1 else c for c in "ABCD"[: rng.randint(1, 4)]]
        for i in range(n)
    ]
    pops = [i for i in range(n) if i + 1 not in outs]
    parts = []
    for i in range(n):
        tail = rng.choice(syms[i])
        halt = rng.random() < 0.4
        rules = []
        for s in syms[i]:
            if (s == tail and halt) or rng.random() < 0.08:
                rules.append(f"* `{s}`: halt")
                continue
            others = [j for j in range(n) if j != i or s != tail]
            nxt = rng.choice(pops)
            if s == tail and nxt == i and len(pops) > 1:
                nxt = rng.choice([p for p in pops if p != i])
            pushed = [j for j in others if j != nxt and rng.random() < 0.6]
            items = [f"push `{rng.choice(syms[j])}` on {j + 1}" for j in pushed]
            if s == tail and nxt != i:
                items.append(f"push `{s}` on {i + 1}")
            rng.shuffle(items)
            rules.append(f"* `{s}`: " + "; ".join([*items, f"pop {nxt + 1}"]))
        title = f"Stack {i + 1}"
        contents = [tail, *(rng.choice(syms[i]) for _ in range(rng.randint(0, 4)))]
        parts.append(
            f"{title}\n{'-' * len(title)}\n\nInitial contents: "
            + " ".join(f"`{x}`" for x in contents)
            + "\n\nRules:\n\n"
            + "\n".join(rules)
        )
        if rng.random() < 0.15:
            parts.append(
                rng.choice(["A comment", "Stack of\n--------", "Title\n=====\n\ntext"])
            )
    code = rng.choice(["\n\n", "\n  \n\n"]).join(parts) + rng.choice(["", "\n"])
    if rng.random() < 0.06:
        at = rng.randrange(len(code))
        code = code[:at] + rng.choice("`AB120-: ;") + code[at + 1 :]
    return code
