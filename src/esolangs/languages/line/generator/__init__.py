"""Line Boolean program generator: a drawn table, raced against ``?`` trees.

Line's ``i`` reads a number and ``o`` prints one.  From three inputs the tape
lookup (:mod:`.tape`) mostly wins: the inputs move the pointer, one strand
writes the table, a row or from eight inputs two a cell, and a loop scans back
to the marked cell.  A table symmetric in its essential inputs moves one
cell an input instead and draws only its outputs by one-count; inputs the
table cannot tell apart move a weight a class, over a count a class
([ablations.class_weights]).

The inline tree reads every essential input into one cell on its test stem;
ignored reads land there first and are overwritten, and trailing ignores
drain through a spare cell before the saved answer is printed: on each leaf
in grid layouts, once per last test stem in the packed one.  It races two
grid layouts of different straight-run lengths ([ablations.short_inline_runs])
and a pixel-packed one ([ablations.packed_inline_layout]).  Through five
inputs a loaded tree (inputs in separate cells before a pruned decision tree)
also races.  A complete input-order residual fold replaces the smaller tree
when no larger; equal residuals share stems and constant residuals drain
their remaining reads.

A state machine drawn once and looped over the inputs, held on the tape
(:mod:`.walk`), wins where its area is smallest: n=12 "two adjacent ones"
197,640 pixels, 6% of the lookup's; two 6-bit numbers sharing a bit 270,270.

Size:
    Random grows linearly in T and narrow tables in n; n=8 random 1847:
    754,800 pixels, n=10 parity: 123,952 pixels, n=10 and: 123,952 pixels.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from functools import cache, lru_cache, partial
from math import isqrt
from typing import Any, NamedTuple, cast

from esolangs.generation.helpers import _validate_truth_table, permute_truth_table
from esolangs.generation.projection import (
    InputProjection,
    ResidualDiagram,
    WeightedLookup,
    _residual_ids,
)
from esolangs.generation.requests import GenerationRequest, TruthTable, project_inputs
from esolangs.languages.line.generator.forward import streaming_canvas
from esolangs.languages.line.generator.layout import (
    Node,
    _has_goto,
    _moved,
    chain,
    chain_onto,
    correction,
    loader_reads,
)
from esolangs.languages.line.generator.packed import _Lay, packed_layouts, packed_plan
from esolangs.languages.line.generator.render import _UNIT, Canvas, _check_unit
from esolangs.languages.line.generator.shared import CanvasPlan
from esolangs.languages.line.generator.small_tree import small_tree_plan
from esolangs.languages.line.generator.tape import (
    is_counted,
    split_graph,
    split_plans,
    tally_plans,
    tape_graph,
    tape_plans,
)
from esolangs.languages.line.generator.tree_layout import tree_extents
from esolangs.languages.line.generator.walk import walk_plans
from esolangs.raster import Raster, lazy_raster
from esolangs.raster._grey import GreyImage, GreyRows
from esolangs.runtime._program import Program


def line_boolean(
    truth_table: str, *, reverse: bool = False, skip: bool | None = None
) -> Node:
    """Build a Line program computing ``truth_table`` (see module docstring).

    Returns a :class:`layout.Node` graph for :func:`render.render`; Line has no text.
    ``skip`` descends a level whose residual halves agree without testing
    it; the default scopes it to n <= 5: from n=6 the skipped tree's extents
    grow past the tested tree's ([ablations.level_skip]).
    """
    n = _validate_truth_table(truth_table)
    plan = _line_plan(truth_table, n, reverse=reverse)
    return _line_tree(*plan, skip=n <= _SMALL_MAX if skip is None else skip)


def _line_plan(
    truth_table: str, n: int, *, reverse: bool
) -> tuple[tuple[int, ...], ResidualDiagram]:
    """Analyze the residuals in one input order."""
    order = tuple(range(n - 1, -1, -1)) if reverse else tuple(range(n))
    if reverse:
        truth_table = permute_truth_table(truth_table, order)
    return order, _residual_ids(truth_table, n)


def _line_tree(
    order: tuple[int, ...], residuals: ResidualDiagram, *, skip: bool
) -> Node:
    """Build a tested or skipped tree; equal subtrees are one object."""
    n = len(order)
    levels, children, _ = residuals

    # Read n inputs into cells 0..n-1, one `i` per cell, `>` between them.
    head = chain(*("i" + ">i" * (n - 1)))

    @cache
    def fork(state: int, depth: int, pointer: int, known: int | None) -> Node:
        while skip and depth < n and children[state][0] == children[state][1]:
            state = children[state][0]
            depth += 1
        if depth == n:
            value = state
            if known is None:
                return _moved(pointer, n, chain(*(["+"] * value), "o"))
            return chain(*correction(value, known), "o")
        node = Node("?")
        cell = order[depth]
        zero, one = children[state]
        node.zero = fork(zero, depth + 1, cell, 0)
        node.nonzero = fork(one, depth + 1, cell, 1)
        return _moved(pointer, cell, node)

    chain_onto(head, fork(levels[0][0], 0, n - 1, None))
    return head


def _inline_boolean(
    projection: InputProjection, *, stem_drains: bool = False, merge: bool = True
) -> Node:
    """Read physical inputs on essential-test stems; drain trailing ignores.

    Drains sit on each leaf, or with ``stem_drains`` once per last test stem.
    With ``merge`` a last test whose residual is the bit itself is not drawn:
    the cell already holds the answer, so both branches would print it.
    Equal subtrees are one object, which each layout then measures once.
    """
    n, kept, reduced = projection
    if not kept:
        return chain(*("i" * n + ">" + "+" * int(reduced[0]) + "o"))
    levels, children, _ = _residual_ids(reduced, len(kept))

    @cache
    def fork(state: int, depth: int, known: int | None) -> Node:
        if depth == len(kept):
            tail = 0 if stem_drains else n - kept[-1] - 1
            # Preserve the final kept bit while the spare cell drains ignores.
            assert known is not None
            output = (*correction(state, known), "o")
            if not tail:
                return chain(*output)
            return Node(
                ">",
                next=chain(*("i" * tail), "<", *output),
                turn_after=1 if known == 0 else -1,
            )
        zero, one = children[state]
        previous = kept[depth - 1] if depth else -1
        # One cell for every test: the fork has consumed the bit, and ignored
        # reads land before the kept read overwrites them.
        reads = "i" * (kept[depth] - previous)
        tail = n - kept[-1] - 1
        if stem_drains and depth == len(kept) - 1 and tail:
            # After the final kept read: half as many drains as leaves.  The
            # grid layouts keep leaf drains, whose area docs/proofs bound.
            reads += ">" + "i" * tail + "<"
        last = depth == len(kept) - 1 and (stem_drains or not tail)
        if merge and last and (zero, one) == (0, 1):
            return chain(*reads, "o")
        node = Node("?")
        node.zero = fork(zero, depth + 1, 0)
        node.nonzero = fork(one, depth + 1, 1)
        head = chain(*reads)
        chain_onto(head, node)
        return head

    return fork(levels[0][0], 0, None)


def _projected_booleans(
    projection: InputProjection, orientations: tuple[bool, ...]
) -> Iterator[Node]:
    """Project the table once before constructing the requested orientations."""
    n, kept, reduced = projection
    if len(kept) == n:
        return
    if not kept:
        commands = "i" * n + ">" + "+" * int(reduced[0]) + "o"
        for _ in orientations:
            yield chain(*commands)
        return
    # The skip scope keys on the original table's arity, not the reduced one.
    for reverse in orientations:
        yield _project_loader(
            n, kept, line_boolean(reduced, reverse=reverse, skip=n <= _SMALL_MAX)
        )


def _project_loader(n: int, kept: Sequence[int], node: Node) -> Node:
    for _ in range(2 * len(kept) - 1):
        if node.next is None:
            raise ValueError("projected Line tree has no decision body")
        node = node.next
    # Enter the unchanged reduced decision body from the final kept cell.
    head = chain(*loader_reads(n, kept))
    chain_onto(head, node)
    return head


_SMALL_MAX = 5  # tight tree layout through n=5 (see small_tree)
_BOOLEAN_UNIT = _UNIT
#: Heights a balanced walk is tried at, in units: taller strands are fewer.  A
#: parity of two inputs behind three is 427, 394 and 414 pixels wide at these,
#: behind four 455, 428 and 404.
_TALLS = (0, 5, 6)


def _tree_plan(
    node: Node, *, small: bool, unit: int, tight: bool = True, short_runs: bool = False
) -> CanvasPlan:
    if small:
        return small_tree_plan(node, tight=tight, unit=unit)
    from esolangs.languages.line.generator.render import render

    y0, y1, x0, x1 = tree_extents(node, tight=tight, short_runs=short_runs)[id(node)]
    return CanvasPlan(
        partial(
            render, node, acyclic=True, tight=tight, unit=unit, short_runs=short_runs
        ),
        (x1 - x0 + 2) * unit,
        (y1 - y0 + 2) * unit,
    )


def _lookup_graph(
    projection: InputProjection, *, counted: bool = False, flip: bool = False
) -> Node:
    n, kept, core = projection
    return tape_graph(core, n, kept, counted=counted, flip=flip)


def _tally_graph(projection: InputProjection, classed: WeightedLookup) -> Node:
    return tape_graph(
        classed.table, projection.arity, projection.kept, tally=classed.weights
    )


def _raster(node: Node, plan: CanvasPlan) -> Raster:
    def scanlines() -> GreyRows:
        return tuple(map(bytes, plan().pixels))

    return lazy_raster(GreyImage((plan.width, plan.height), scanlines), node)


def _stemmed(projection: InputProjection, tree: Node, *, merge: bool = True) -> Node:
    """The inline ``tree`` with its trailing ignored inputs on the last stems."""
    kept = projection.kept
    if kept and kept[-1] < projection.arity - 1:
        return _inline_boolean(projection, stem_drains=True, merge=merge)
    return tree


@lru_cache(maxsize=8)
def _laid_out(
    projection: InputProjection, unit: int, *, merge: bool
) -> tuple[Node, Node, list[_Lay]]:
    """The inline tree, it with its drains on the stems, and that one packed."""
    inline = _inline_boolean(projection, merge=merge)
    stemmed = _stemmed(projection, inline, merge=merge)
    return inline, stemmed, packed_layouts(stemmed, unit)


@lru_cache(maxsize=8)
def _smallest_tree(table: TruthTable, unit: int) -> tuple[Node, CanvasPlan]:
    """The smallest tree or fold: one stem for each subtable drawn."""
    n, truth_table = table.arity, table.bits

    # Inline tests plus projected readers cost at most 2n+4 commands; folds
    # retain 3n+3. See [ablations.inline_level_reads] for the pixel cost.
    projection = project_inputs(table)
    options: list[tuple[Node, CanvasPlan]] = []
    # Both spellings race: a merged last test can still pack larger (12 of
    # the 256 n=3 tables).
    for merge in (True, False):
        inline, stemmed, lays = _laid_out(projection, unit, merge=merge)
        options += [
            (inline, _tree_plan(inline, small=False, unit=unit)),
            (inline, _tree_plan(inline, small=False, unit=unit, short_runs=True)),
            (stemmed, packed_plan(lays, unit)),
        ]
    tree, best = min(options, key=lambda option: option[1].area)
    if n <= _SMALL_MAX:
        # The tight small tree still races; the inline routes win random
        # tables from n=1 (n=5 random 1,804,107 px to 513,750).
        small = line_boolean(truth_table)
        other = _tree_plan(small, small=True, unit=unit)
        if other.area < best.area:
            tree, best = small, other
        # Large inline readers already project; small trees retain their loader.
        projected = next(_projected_booleans(projection, (False,)), None)
        if projected is not None:
            other = _tree_plan(projected, small=True, unit=unit)
            if other.area < best.area:
                tree, best = projected, other
    # Sharing stays canonical; complete folds must fit the inline fallback.
    # A complete fold wins a fallback tie.
    fold = streaming_canvas(truth_table, best.area + 1, unit=unit)
    if fold is not None:
        tree, best = fold
    return tree, best


@lru_cache(maxsize=8)
def _generate(table: TruthTable, unit: int = _BOOLEAN_UNIT) -> Raster:
    """Return a Line raster computing ``truth_table``."""
    drawn = _tabled(table, unit)
    width, height = drawn.dimensions
    walked = [
        (plan, node)
        for plan, node in walk_plans(table.bits, table.arity, unit, width * height)
        if plan.area < width * height
    ]
    if not walked:
        return drawn
    plan, node = min(walked, key=lambda found: found[0].area)
    return _raster(node, plan)


@lru_cache(maxsize=8)
def _tabled(table: TruthTable, unit: int) -> Raster:
    """The smallest drawing that holds the table: a tree, a fold or a lookup."""
    _check_unit(unit)
    tree, best = _smallest_tree(table, unit)
    projection = project_inputs(table)
    for lookup, flip in tape_plans(projection, unit):
        if lookup.area < best.area:
            counted = is_counted(projection.kept)
            tree, best = _lookup_graph(projection, counted=counted, flip=flip), lookup
    for lookup, classed in tally_plans(projection, unit, beat=best.area):
        if lookup.area < best.area:
            tree, best = _tally_graph(projection, classed), lookup
    for lookup, split in split_plans(projection, unit, beat=best.area):
        if lookup.area < best.area:
            tree, best = split_graph(split, *projection[:2]), lookup
    return _raster(tree, best)


def line(truth_table: str, *, scale: int = 1, unit: int = _BOOLEAN_UNIT) -> Raster:
    """Return a Line raster enlarged by an integer pixel factor."""
    return _generate(TruthTable(truth_table), unit).upscaled(scale)


class _Score(NamedTuple):
    """Orders layouts by enclosing side, then area, then width (0 when small)."""

    side: int
    area: int
    tiebreak: int


class _Choice(NamedTuple):
    score: _Score
    node: Node
    plan: CanvasPlan


def _best_choice(
    options: list[Node],
    *,
    tight: bool = True,
    small: bool,
    unit: int,
    initial: _Choice | None = None,
) -> _Choice:
    """Return the most balanced option."""
    choices = [] if initial is None else [initial]
    for node in options:
        plan = _tree_plan(node, small=small, unit=unit, tight=tight)
        width, height = plan.width, plan.height
        score = _Score(max(width, height), width * height, 0 if small else width)
        choices.append(_Choice(score, node, plan))
    return min(choices, key=lambda choice: choice.score)


def _balanced_choice(table: TruthTable, *, small: bool, unit: int) -> _Choice:
    """Most balanced compact tree over the previous and projected trees."""
    n, truth_table = table.arity, table.bits
    plans = [_line_plan(truth_table, n, reverse=reverse) for reverse in (False, True)]
    previous = [_line_tree(*plan, skip=n <= _SMALL_MAX) for plan in plans]
    nodes = [*previous, *_projected_booleans(project_inputs(table), (False, True))]
    preceding = _best_choice(nodes, tight=False, small=small, unit=unit)
    tight = _best_choice(nodes, small=small, unit=unit)
    chosen = _ceilinged_choice(preceding, tight)
    if small:
        return chosen
    # Skipped trees stay candidates past five inputs: compact, they balance
    # OR n=8 to 900x1880 where the tested tree gives 3480x4440.  Raced as a
    # second pool so the area rules never make the tested choice worse.
    skipped = [_line_tree(*plan, skip=True) for plan in plans]
    other = _ceilinged_choice(
        _best_choice(skipped, tight=False, small=False, unit=unit, initial=preceding),
        _best_choice(skipped, small=False, unit=unit, initial=tight),
    )
    return min(chosen, other, key=lambda choice: choice.score)


def _ceilinged_choice(preceding: _Choice, chosen: _Choice) -> _Choice:
    """Prefer the tight layout when it fits the untightened layout's area."""
    # Winning on side can still grow the area: 00011100 grows 248087 ->
    # 274287 pixels without this (6 of the 256 n=3 tables).
    if chosen.score.area > preceding.score.area:
        chosen = preceding
    return chosen


def balance(truth_table: str, default: Raster, *, unit: int = _BOOLEAN_UNIT) -> Raster:
    """Preserve balanced feasibility layouts, considering the default raster."""
    return _balance(TruthTable(truth_table), default, unit)


def _balanced_request(table: TruthTable, unit: int) -> Raster:
    """Balance the drawn tables, then let a walk with a smaller side take over."""
    # Balanced against the drawn tables: a walk handed in as the default could
    # lose on side to a drawing the default used to beat.
    best = _balance(table, _tabled(table, unit), unit)
    width, height = best.dimensions
    walks = walk_plans(table.bits, table.arity, unit, width * height, _TALLS)
    for plan, node in walks:
        side = max(plan.width, plan.height)
        if (side, plan.area) < (max(width, height), width * height):
            best = _raster(node, plan)
            width, height = plan.width, plan.height
    return best


def _balance(table: TruthTable, default: Raster, unit: int) -> Raster:
    _check_unit(unit)
    # Merging a last test shrinks one candidate, which can hand the race to a
    # less square one (59 of 443 tables at n=2..8), so both spellings race.
    drawn = _drawn(table, unit)
    projection = project_inputs(table)
    merged, tested = (
        min(drawn, _packed(projection, unit, merge=merge), key=_race)
        for merge in (True, False)
    )
    width, height = default.dimensions
    side = min(merged.score.side, tested.score.side)
    looked = _looked_up(projection, unit, side, isqrt(width * height))
    choice = min(merged, *looked, tested, key=_race)
    if (max(width, height), width * height) <= choice.score[:2]:
        return default
    return _raster(choice.node, choice.plan)


def _race(choice: _Choice) -> tuple[int, int]:
    """Order drawings by side, then area."""
    return choice.score[:2]


def _drawn(table: TruthTable, unit: int) -> _Choice:
    """The most balanced tree."""
    choice = _balanced_choice(table, small=table.arity <= _SMALL_MAX, unit=unit)
    tree, plan = _smallest_tree(table, unit)
    score = _Score(max(plan.width, plan.height), plan.area, plan.width)
    if (
        score <= (*choice.score[:2], choice.plan.width)
        and score.area <= choice.score.area
    ):
        choice = _Choice(score, tree, plan)
    return choice


def _packed(projection: InputProjection, unit: int, *, merge: bool) -> _Choice:
    """The packed drawing, last tests merged or all drawn."""
    _, stemmed, lays = _laid_out(projection, unit, merge=merge)
    return _planned(packed_plan(lays, unit, square=True), stemmed)


def _planned(plan: CanvasPlan, node: Node) -> _Choice:
    score = _Score(max(plan.width, plan.height), plan.area, plan.width)
    return _Choice(score, node, plan)


def _looked_up(
    projection: InputProjection, unit: int, side: int, near: int
) -> list[_Choice]:
    """The lookups no larger than ``side``, each kind's best first of equals.

    ``near`` guesses the side of the squarest, for speed alone.
    """
    raced: list[_Choice] = []
    kinds: tuple[tuple[Callable[..., Any], Callable[[Any], Node]], ...] = (
        (
            partial(tape_plans, near=near),
            lambda flip: _lookup_graph(projection, flip=flip),
        ),
        (tally_plans, lambda classed: _tally_graph(projection, classed)),
        (split_plans, lambda split: split_graph(split, *projection[:2])),
    )
    for plans, graph in kinds:
        for plan, detail in plans(projection, unit, square=side):
            if max(plan.width, plan.height) <= side:
                raced.append(_planned(plan, graph(detail)))
                side = raced[-1].score.side
    return raced


def line_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    table = request.truth_table
    if request.balance:
        return _balanced_request(table, _BOOLEAN_UNIT)
    return _generate(table, _BOOLEAN_UNIT)
