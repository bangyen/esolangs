"""Interpreter for Thue.

Syntax and execution:
    John Colagioia's 2000 string-rewriting language.  Each line before the
    separator is a rule ``lhs::=rhs``; everything after it, newlines included, is
    the starting state.  A step replaces one occurrence of some rule's ``lhs``
    with its ``rhs``, and the program ends when no ``lhs`` occurs.  ``:::`` as a
    right-hand side substitutes a line of input; a ``~`` prefix prints the rest.
    A state no rule matches is the normal end; no HaltError arises.

    The separator is the first ``::=`` line with nothing but whitespace on either
    side.

Input/output:
    A ``:::`` rule reads a line; ``~`` prints its text.

Errors:
    ProgramError: no separator line; a rule line without ``::=``; a rule with
        an empty left-hand side (it would match everywhere, so no run could
        make progress past it).
    InputExhaustedError: a ``:::`` rule with no input left (EOF).

Decisions:
    * The spec picks the occurrence and rule at random, so this interpreter
      *draws* through the shared :mod:`~esolangs.runtime.randomness` hook
      rather than pinning a tie-break (pinned, overlapping rules would
      compute whatever this file preferred).  ``rng`` fixes the draw, and the
      branching protocol lets the hang proof search *every* draw.  A program
      whose rewrites never collide has one choice per state, so no draw
      changes it; that keeps generated programs reproducible (asserted by
      their suite).
    * A rule line with no ``::=`` is refused (the spec is silent on comments;
      a loud rejection beats guessing), but a blank one is skipped, as wiki
      examples use.
    * A whitespace left side before a nonblank right one (the spec leaves it
      open; the original ends the rules there) is a rule that rewrites that
      whitespace.
    * ``~`` output follows Vogel's convention, which the wiki lists under
      Criticisms: no trailing newline, and an empty ``~`` prints just one.
    * ``:::`` at EOF raises (the wiki: "no well-defined behavior on end of
      file").
    * A rule splits at its first ``::=``, and spaces around it belong to
      the sides; a multi-line state keeps its newlines, which no rule can
      match across.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Mapping
from functools import partial
from itertools import accumulate
from typing import Any, NamedTuple, cast

from esolangs.languages.thue.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RandomRuntimePlan, RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._proof import BranchFailure, branch_outcomes
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime.io import IO, ScriptedIO, _BufferedOutput
from esolangs.runtime.randomness import Randomness, draw
from esolangs.runtime.source_hints import syntax_error

_SEPARATOR = "::="
#: The right-hand side that reads a line of input instead of text.
_INPUT = ":::"
#: The right-hand side prefix that prints the rest instead of substituting it.
_OUTPUT = "~"

#: A rule: its left-hand side and its right-hand side, verbatim.
type _Rule = tuple[str, str]
type _Program = tuple[tuple[_Rule, ...], str]
#: One rewrite a step could make: which rule, and at what offset.
type _Match = tuple[int, int]
#: The whole run as a value: the string being rewritten, and nothing else --
#: where the next rewrite lands is a draw, not state.
type _State = str
type _BranchState = _State | tuple[_State, _Match]


def _separator(lines: list[str]) -> int | None:
    """Return the index of the line that ends the rules, or ``None``.

    The spec's shape, not an exact ``::=``: a ``::=`` line whose two sides
    are "either empty, or consisting entirely of whitespace".  Requiring the
    bare string made ``  ::=  `` a *rule* whose left-hand side was two
    spaces, which then rewrote the state's own whitespace.
    """
    for index, line in enumerate(lines):
        head, found, tail = line.partition(_SEPARATOR)
        if found and not head.strip() and not tail.strip():
            return index
    return None


def _parse(code: str) -> _Program:
    """Return the rules and the starting state.

    The state is every line after the separator, rejoined, so a multi-line
    state survives.
    """
    lines = code.split("\n")
    cut = _separator(lines)
    if cut is None:
        raise syntax_error(
            "a Thue program needs a '::=' line with nothing but whitespace on "
            "either side, to separate its rules from its starting state",
            ("insert a line containing only ::= between the rules and starting state"),
        )
    rules = []
    # Each rule is LF-terminated. A preceding CR belongs to that separator;
    # none of the initial state's characters are delimiters here.
    rule_lines = (line.removesuffix("\r") for line in lines[:cut])
    for line in filter(str.strip, rule_lines):
        head, found, tail = line.partition(_SEPARATOR)
        if not found:
            raise syntax_error(
                f"Thue rule line has no '::=': {line!r}",
                "write each rule as left::=right",
            )
        if not head:
            raise syntax_error(
                f"Thue rule {line!r} has an empty left-hand side, which "
                f"matches everywhere and so never lets a run finish",
                "give the rule a nonempty left-hand side",
            )
        rules.append((head, tail))
    return tuple(rules), "\n".join(lines[cut + 1 :])


def _matches(state: _State, rules: tuple[_Rule, ...]) -> tuple[_Match, ...]:
    """Return every rewrite a step could make, in rule then position order.

    Occurrences may overlap -- ``aa`` occurs twice in ``aaa`` -- because the
    spec draws among *occurrences*, and skipping the overlapping ones would
    silence half the draws for a rule like that.
    """
    found: list[_Match] = []
    for index, (lhs, _rhs) in enumerate(rules):
        at = state.find(lhs)
        while at >= 0:
            found.append((index, at))
            at = state.find(lhs, at + 1)
    return tuple(found)


def _rewrite(rhs: str, line: str | None) -> tuple[str, str | None]:
    """Return what a rule with right side ``rhs`` substitutes, and what it prints."""
    if rhs == _INPUT:
        return line or "", None
    if rhs.startswith(_OUTPUT):
        # Vogel's convention: no newline after the text, except that an
        # empty string *is* one.
        return "", rhs[len(_OUTPUT) :] or "\n"
    return rhs, None


def _advance(
    state: _State, rules: tuple[_Rule, ...], match: _Match, line: str | None = None
) -> tuple[_State, str | None]:
    """Return the state after one rewrite, and the text to print.

    Pure: a ``:::`` rule's line arrives as ``line`` and a ``~`` rule's text
    leaves as the return value.
    """
    index, at = match
    lhs, rhs = rules[index]
    replacement, out = _rewrite(rhs, line)
    return state[:at] + replacement + state[at + len(lhs) :], out


#: Characters a block of :class:`_Text` holds, give or take a factor of two.
#: A step rescans about one block; a draw walks the block counts.
_BLOCK = 256
#: Blocks a draw's first walk sums together, so it walks the groups and then
#: one group, not every block.
_GROUP = 64


class _Slot(NamedTuple):
    """An occurrence: its rule, its block, and its ``nth`` place in ``occ``."""

    rule: int
    block: int
    nth: int


class _Text:
    """The state cut into blocks, each rule's occurrences indexed per block.

    What :func:`_matches` finds, kept current by rescanning only the blocks a
    rewrite touches, so a step costs a block and not the whole state:
    ``a::=b`` over ``a*N`` rebuilt and rescanned all of it every step
    (1.6 s at N=4k).  ``occ[rule][block]`` lists the offsets in that block
    where the rule's left side starts, in order; it may run on into the next.

    A rewrite looks only at the rules with an occurrence in the block and at
    those holding a character or pair of characters that it brought together:
    searching for all of them cost 80 finds a step at 80 rules.
    """

    def __init__(self, text: str, lhss: list[str]) -> None:
        self.lhss = lhss
        #: How far an occurrence can run past the block it starts in.
        self.reach = max(map(len, lhss), default=1) - 1
        self.blocks: list[str] = []
        self.occ: list[list[list[int]]] = [[] for _ in lhss]
        #: Per block, the rules with an occurrence in it.
        self.present: list[set[int]] = []
        #: The one-character left sides by character, the others by each pair
        #: of neighbors in them.
        self.holders: dict[str, set[int]] = {}
        for rule, lhs in enumerate(lhss):
            for gram in {lhs} if len(lhs) == 1 else _pairs(lhs):
                self.holders.setdefault(gram, set()).add(rule)
        #: Per rule, the replacement it last made and the rules that may occur
        #: over it but for its neighbors.
        self.inside: dict[int, tuple[str, set[int]]] = {}
        #: Per rule, each block's occurrence count, and their total.
        self.counts: list[list[int]] = [[] for _ in lhss]
        self.totals = [0] * len(lhss)
        #: The totals summed by runs of ``_GROUP`` rules, and over all.
        self.rule_groups: list[int] = []
        self.total = 0
        #: Per rule, the counts summed by runs of ``_GROUP`` blocks, so a
        #: draw walks groups and then one group.
        self.groups: list[list[int]] = []
        self._splice(0, 0, [], text)

    def __str__(self) -> str:
        return "".join(self.blocks)

    def select(self, k: int) -> _Slot:
        """Return the ``k``-th occurrence in rule then position order."""
        run, k = _locate(self.rule_groups, k)
        rule, k = _locate(self.totals[run * _GROUP : (run + 1) * _GROUP], k)
        rule += run * _GROUP
        group, k = _locate(self.groups[rule], k)
        block, k = _locate(self.counts[rule][group * _GROUP : (group + 1) * _GROUP], k)
        return tuple.__new__(_Slot, (rule, group * _GROUP + block, k))

    def first(self) -> _Match | None:
        """Return the first occurrence as ``(rule, offset)``, or ``None``."""
        if not self.total:
            return None
        return self.position(self.select(0))

    def position(self, slot: _Slot) -> _Match:
        """Return the rule and its offset in the entire state."""
        rule, block, nth = slot
        before = sum(map(len, self.blocks[:block]))
        return rule, before + self.occ[rule][block][nth]

    def replace(self, slot: _Slot, replacement: str) -> None:
        """Rewrite the occurrence ``slot`` names to ``replacement``."""
        rule, block, nth = slot
        at = self.occ[rule][block][nth]
        end = at + len(self.lhss[rule])
        stop = block + 1
        text = self.blocks[block]
        size = len(text) - (end - at) + len(replacement)
        if end <= len(text) and 0 < size <= 2 * _BLOCK:
            self._patch(slot, at, end, replacement)
            return
        # The occurrence may run on into the next blocks; take them in.
        while len(text) < end:
            text += self.blocks[stop]
            stop += 1
        if len(replacement) <= 2 * _BLOCK:
            self._splice(block, stop, [], text[:at] + replacement + text[end:])
        else:
            # A long right side stays one block, shared with the rule, until
            # a rewrite lands in it.  Cut up at once, each of 1000 rewrites
            # by a 200,000-character side added 782 blocks to reindex.
            self._splice(block, stop, [*_cut(text[:at]), replacement], text[end:])

    def _splice(self, start: int, stop: int, pieces: list[str], text: str) -> None:
        """Replace blocks ``start:stop`` by ``pieces`` then ``text``; reindex."""
        # Absorb what follows until the block is a full one, so deletions
        # cannot leave a trail of tiny blocks -- but not a long block.
        while (
            len(text) < _BLOCK
            and stop < len(self.blocks)
            and len(text) + len(self.blocks[stop]) <= 2 * _BLOCK
        ):
            text += self.blocks[stop]
            stop += 1
        pieces = [*pieces, *_cut(text)]
        for rule, occ in enumerate(self.occ):
            counts = self.counts[rule]
            counts[start:stop] = [0] * len(pieces)
            occ[start:stop] = [[] for _ in pieces]
        self.blocks[start:stop] = pieces
        self.present[start:stop] = [set() for _ in pieces]
        for block in range(self._reaching(start, 0), start + len(pieces)):
            self._scan(block)
        self.groups = list(map(_sums, self.counts))
        self.totals = list(map(sum, self.groups))
        self.rule_groups = _sums(self.totals)
        self.total = sum(self.rule_groups)

    def _reaching(self, block: int, at: int) -> int:
        """Return the first block whose occurrences may reach ``block`` at ``at``."""
        while block > 0 and at < self.reach:
            block -= 1
            at += len(self.blocks[block])
        return block

    def _patch(self, slot: _Slot, at: int, end: int, replacement: str) -> None:
        """Rewrite ``at:end`` of the block ``slot`` names, in place.

        Rescans only around the rewrite: an occurrence wholly before it
        stands, and one wholly after it moves by the change in length.
        """
        rule, block, _nth = slot
        text = self.blocks[block]
        before = text[at - 1] if at else self.blocks[block - 1][-1] if block else ""
        self.blocks[block] = text[:at] + replacement + text[end:]
        window = self._window(block)
        stop = at + len(replacement)
        delta = stop - end
        near = self._near(rule, before, replacement, window[stop : stop + 1])
        for other in self.present[block] | near:
            old = self.occ[other][block]
            lhs = self.lhss[other]
            low = at - len(lhs) + 1
            first, last = bisect_left(old, low), bisect_left(old, end)
            found = _starts(window, lhs, low, stop) if other in near else []
            if found or first < last or (delta and last < len(old)):
                moved = [s + delta for s in old[last:]] if delta else old[last:]
                self._record(other, block, [*old[:first], *found, *moved])
        for earlier in range(self._reaching(block, at), block):
            window, size = self._window(earlier), len(self.blocks[earlier])
            for other in self.present[earlier] | near:
                starts = _starts(window, self.lhss[other], 0, size)
                self._record(other, earlier, starts)

    def _near(self, rule: int, before: str, replacement: str, after: str) -> set[int]:
        """Return the rules that may occur over a replacement between its neighbors."""
        holders, none = self.holders, set[int]()
        if not replacement:
            return holders.get(before + after, none) if before and after else none
        known = self.inside.get(rule)
        if known is None or known[0] != replacement:
            grams = {*replacement, *_pairs(replacement)}
            inside = none.union(*(holders.get(gram, none) for gram in grams))
            self.inside[rule] = known = replacement, inside
        near = known[1]
        if before:
            near = near | holders.get(before + replacement[0], none)
        if after:
            near = near | holders.get(replacement[-1] + after, none)
        return near

    def _record(self, rule: int, block: int, starts: list[int]) -> None:
        """Set where ``rule`` occurs in ``block``, and every count of it."""
        self.occ[rule][block] = starts
        if starts:
            self.present[block].add(rule)
        else:
            self.present[block].discard(rule)
        if change := len(starts) - self.counts[rule][block]:
            self.counts[rule][block] += change
            self.groups[rule][block // _GROUP] += change
            self.totals[rule] += change
            self.rule_groups[rule // _GROUP] += change
            self.total += change

    def _scan(self, block: int) -> None:
        """Re-find every rule's occurrences starting in ``block``."""
        window = self._window(block)
        size = len(self.blocks[block])
        for rule, lhs in enumerate(self.lhss):
            starts = _starts(window, lhs, 0, size)
            self.counts[rule][block] = len(starts)
            self.occ[rule][block] = starts
            if starts:
                self.present[block].add(rule)
            else:
                self.present[block].discard(rule)

    def _window(self, block: int) -> str:
        """Return ``block`` and the ``reach`` characters after it."""
        text, need, after = self.blocks[block], self.reach, block + 1
        while need > 0 and after < len(self.blocks):
            text += self.blocks[after][:need]
            need -= len(self.blocks[after])
            after += 1
        return text


def _cut(text: str) -> list[str]:
    """Return ``text`` as blocks."""
    if len(text) <= 2 * _BLOCK:
        return [text] if text else []
    return [text[i : i + _BLOCK] for i in range(0, len(text), _BLOCK)]


def _pairs(text: str) -> set[str]:
    """Return each two neighboring characters of ``text``."""
    return {text[i : i + 2] for i in range(len(text) - 1)}


def _sums(counts: list[int]) -> list[int]:
    """Return ``counts`` summed by runs of ``_GROUP``."""
    return [sum(counts[i : i + _GROUP]) for i in range(0, len(counts), _GROUP)]


def _locate(counts: list[int], k: int) -> tuple[int, int]:
    """Return the index whose count holds the ``k``-th item, and ``k`` in it."""
    ends = list(accumulate(counts))
    index = bisect_right(ends, k)
    return index, k - (ends[index - 1] if index else 0)


def _starts(text: str, lhs: str, low: int, high: int) -> list[int]:
    """Return where ``lhs`` occurs in ``text`` starting in ``low:high``."""
    out: list[int] = []
    limit = high + len(lhs) - 1
    at = text.find(lhs, max(low, 0), limit)
    while at >= 0:
        out.append(at)
        at = text.find(lhs, at + 1, limit)
    return out


_WORKSPACE_MODEL = WorkspaceModel("thue-v1", ("text", "input_cursor"))


class _Machine:
    """The run state: the rewritten string, against fixed rules."""

    def __init__(
        self, code: str | _Program, io: IO, rng: Randomness | None = None
    ) -> None:
        self.rules, state = _parse(code) if isinstance(code, str) else code
        self._text = _Text(state, [lhs for lhs, _rhs in self.rules])
        self.io = io
        self._rng = rng
        self._pending_match: _Slot | None = None
        self._writer = _BufferedOutput()

    @property
    def state(self) -> _State:
        """The string being rewritten."""
        return str(self._text)

    @property
    def halted(self) -> bool:
        """Whether no rule's left-hand side occurs any more."""
        return not self._text.total

    #: The position is in the *state*, not the source: a rewrite happens on
    #: a string the program text does not contain after the first step.
    ip_shape = "opaque"

    @property
    def ip(self) -> tuple[int, ...]:
        """The first rewrite available and where it matches, or empty at the end.

        The first, not the one the next step draws: reading a position must
        not consume randomness.
        """
        found = self._text.first()
        return found if found is not None else ()

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        return _WORKSPACE_MODEL.capture(
            text=self.state,
            input_cursor=self._input_cursor(),
        )

    def _input_cursor(self) -> int | WorkspaceVariant:
        cursor = self.io.progress()
        pending = self._pending_match
        if pending is None:
            return cursor
        match = self._text.position(pending)
        if self.rules[pending.rule][1] == _INPUT:
            return WorkspaceVariant("pending_input", (cursor, *match))
        return WorkspaceVariant(
            "pending_output", (cursor, *match, self._writer.accepted or 0)
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return rewrite state and input progress, including a suspended rule."""
        return (self.state, self._input_cursor())

    def branching_snapshot(self) -> _BranchState:
        """Return the text and any already selected rewrite."""
        text = self.state
        pending = self._pending_match
        return text if pending is None else (text, self._text.position(pending))

    def branching_halted(self, state: object) -> bool:
        """Report whether no rule matches the text and no rewrite is pending."""
        return isinstance(state, str) and not _matches(state, self.rules)

    def branching_successors(
        self, state: object, limit: int
    ) -> tuple[_State | BranchFailure, ...] | None:
        """Explore every matching rule, retaining unreadable input alternatives."""
        if limit < 1:
            return None
        if isinstance(state, str):
            text, found = state, _matches(state, self.rules)
        else:
            text, match = cast("tuple[_State, _Match]", state)
            found = (match,)
        if len(found) > limit:
            return None
        return branch_outcomes(
            [
                BranchFailure()
                if self.rules[match[0]][1] == _INPUT
                else _advance(text, self.rules, match)[0]
                for match in found
            ]
        )

    def step(self) -> None:
        """Perform one rewrite, drawing once among the available matches."""
        match = self._pending_match
        if match is None:
            count = self._text.total
            if not count:
                return
            match = self._text.select(draw(self._rng, count))
        rhs = self.rules[match.rule][1]
        line = None
        if rhs == _INPUT:
            self._pending_match = match
            line = self.io.input_str()
        replacement, out = _rewrite(rhs, line)
        if out is not None and isinstance(self.io, ScriptedIO):
            self._pending_match = match
            self._writer.write(self.io, out)
            out = None
        self._text.replace(match, replacement)
        self._pending_match = None
        if out is not None:
            self.io.print_str(out)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain parsed rules; bind only invocation-owned rewrite state and RNG."""
    if not isinstance(source, str):
        raise TypeError("thue machines require text source")
    if options.keys() - {"rng"}:
        raise TypeError("thue machines accept only the rng runtime option")
    program = _parse(source)
    return RandomRuntimePlan.driven(
        partial(_Machine, program), policy=CAPABILITIES.completion
    ).bind(options.get("rng"))


def _execute(code: str, io: IO, rng: Randomness | None = None) -> CompletionReport:
    """Run a Thue program."""
    machine = _Machine(code, io, rng)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: str, io: IO, rng: Randomness | None = None) -> None:
    """Run a Thue program."""
    _execute(code, io, rng)


if __name__ == "__main__":
    script_main(run)
