"""Unlambda Boolean program generator: a decision tree of promises.

A node, ``` `@`d`k``s``?0i`dZ``?1i`dO ```, reads, takes both ``?`` flags at
once (the zero half's read would replace the character tested), and returns
``s`` over its halves' ``d`` promises; ``?c`` gives ``i`` on a match, else
``v``.  A repeated subtree ``X`` is bound once, ``` `N`dX ```; a half that is
``X`` is ``i`` first under ``s``, so ``X`` is forced, and reads, once.
Subtrees are named by :class:`~esolangs.generation.helpers.SubtreeDiagram`;
each node binds the one within ``_REACH`` levels that shortens it most, if
any does, and a bound node's subtree sees only its own share. From
eleven inputs, a bound promise covers at most T/n rows, keeping the
workspace linear in T.

Size:
    ~4x per two inputs, ``and`` ~n**2; n=10 random 1847: 7,993 chars,
    n=12 random 1847: 30,770 chars.
    n=11 majority: 8,619 chars.
    Root constants use 4n+2 chars and 14n+2 machine steps; nested leaves
    retain their absorbing value.

Decisions:
    Inline halves read twice a level (arguments evaluate first); ``?1``
    tested after the zero half fired both; a ``λ``-bound ``X`` forces on supply.
"""

from __future__ import annotations

from functools import cache

from esolangs.generation.helpers import (
    SubtreeDiagram,
    _validate_truth_table,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: ``@`` reads a character and applies its argument -- the promise of everything
#: after the read -- to ``i``, or to ``v`` at end of input.
_READ = "`@`d"
#: A shared node: read, then return a function of the share that ``k``
#: keeps from the read's flag.
_OPEN = _READ + "`k"
#: ``s`` hands the share to both selected halves, the unselected one ``v``.
_SPLIT = "``s"
#: A half that is the share: ``i``, placed first so the other half's ``v``
#: result forces it.
_BOUND = "i"
#: A skip's half that is the share, which nothing else would force.
_FORCE_BOUND = "``si`kv"
#: How many levels below a node a bound subtree may sit; bounds the candidates
#: per node (2**4) so the build visits O(T) nodes.
_REACH = 4
#: A last-level node over leaves ``0`` and ``1`` is the input itself: ``|``
#: hands ``.c`` for the character read; ``s i (k v)`` prints it and keeps ``v``.
_ECHO = "`|``si`kv"
#: Over ``1`` and ``0`` it is the complement: on a ``0`` read print ``1`` and
#: exit (safe, the read is the last), else print ``0``.
_NOT = "``s``?0i``s.1e.0"
#: One ``?`` test and one promise wrapper.
_TEST = "``?{}i"
_PROMISE = "`d"
#: Read one bit character and return ``k`` on ``'0'`` or `` `ki `` on ``'1'``.
_READ_SEL = "`@`d`k`c``s`k`k`ki``s``s`k`?0ii`kk"
#: A pair-tree node over the last input that prints it: every read is done,
#: so the current character is that bit; the promise defers ``|`` until the
#: final ``v`` forces it.  7 chars against the pair's 15.
_ECHO_LAST = "`k`d`|i"


def _pair_tree(diagram: SubtreeDiagram, n: int) -> str:
    """Build a pure SKI pair tree of ``.0``/``.1`` leaves fed by ``n`` selectors."""
    halves, level = diagram.halves, diagram.level

    @cache
    def build(key: int) -> str:
        if key < 2:
            return f".{key}"
        zero, one = halves[key]
        if zero == one:
            return "`k" + build(zero)
        if (zero, one) == (0, 1) and level[key] == n - 1:
            return _ECHO_LAST
        return "``s``si`k" + build(zero) + "`k" + build(one)

    return "`" * (n + 1) + build(diagram.root) + _READ_SEL * n + "v"


def _leaf(n: int, level: int, bit: str) -> str:
    # Each delayed read applies the result to its input flag. The
    # printed leaf returns v, absorbing those applications and its caller's.
    return _READ * (n - level) + f"`.{bit}v"


def unlambda(truth_table: str) -> str:
    """Return an Unlambda program: ``n`` ``0``/``1`` characters in, the answer out."""
    n = _validate_truth_table(truth_table)
    diagram = SubtreeDiagram(truth_table)
    halves, level_of, reaches = diagram.halves, diagram.level, diagram.reaches
    # At most n continuation copies of a share may be live at once.
    share_depth = (n - 1).bit_length() if n >= 11 else 0

    # Each candidate is built as text and the shortest kept, so the length
    # chosen by is the program.  A half is copied into every enclosing node:
    # O(T * n) characters, no slower than a cost model plus writer to n=18.
    @cache
    def tree(level: int, key: int, share: int | None) -> str:
        if key < 2:
            return _leaf(n, level, str(key))
        # A share the subtree never reaches is dropped, so it never splits the cache.
        if share is not None and not reaches(key, share):
            share = None
        return min((node(key, share), *bound(key)), key=len)

    @cache
    def node(key: int, share: int | None) -> str:
        zero, one = halves[key]
        level = level_of[key] + 1
        if level == n and zero + one == 1:
            return _OPEN + (_ECHO if zero == 0 else _NOT)
        if zero == one:
            # Halves agree: read, then run the one half.
            return _OPEN + (_FORCE_BOUND if zero == share else tree(level, zero, share))
        order = [("1", one), ("0", zero)] if one == share else [("0", zero), ("1", one)]
        return (
            _OPEN
            + _SPLIT
            + "".join(
                _TEST.format(digit)
                + (_BOUND if half == share else _PROMISE + tree(level, half, share))
                for digit, half in order
            )
        )

    @cache
    def bound(key: int) -> list[str]:
        """Return the shortest ``` `N`dX ``` over the ``X`` worth binding, if any."""
        candidates = (
            "`" + node(key, name) + _PROMISE + tree(level_of[name], name, None)
            for name in diagram.repeated_near(key, _REACH)
            if level_of[name] >= share_depth
        )
        # Race kept: against the first candidate only it saves 33-34% on majority
        # (n=8,10), 14-20% on threshold-3, 8-15% on a 3-block pool, 2% on random.
        return sorted(candidates, key=len)[:1]  # stable: the first shortest

    root = diagram.root
    if root < 2:
        # Each read forces the next promise; the final flag applies the printer.
        return _READ * n + f".{root}"
    # The root is applied to a share either way: ``v`` when nothing is bound.
    best = min(("`" + node(root, None) + "v", *bound(root)), key=len)
    if n >= 6:
        # Pure SKI pair tree beats bound promises on dense tables from n=6
        # ([ablations.pair_tree]).
        return min(best, _pair_tree(diagram, n), key=len)
    return best


def unlambda_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return unlambda(request.table)
