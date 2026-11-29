"""StrML Boolean program generator: a decision tree of skipped groups.

The base header is one bit, ``B``; a leaf writes its bit over it unless it
is ``B``, then halts with ``;``.  A node at depth ``d > 0`` first steps the
input index to bit ``d``; ``0!{one}zero`` then runs the one-child as a
group or skips it for the zero-child.  The group holds whichever child is
spelled as one instruction (a bare ``;``), else the one-child, so the
braces drop where they can.  Constant subtrees are leaves and an ignored
input only steps the index.  The final instruction needs no ``;``.

Size:
    Worst 11T/2-5 chars, parity's; n=4 parity: 83 chars.

Decisions:
    ``B`` is the cheaper of the two headers, ties to ``0``
    ([ablations.header_choice_20261129]).
    A node steps the index before its test, not in both arms after it,
    and a bare ``;`` needs no braces: the screened build was 8T.
"""

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program


def _build(ids: tuple[tuple[int, ...], ...], base: int) -> str:
    """The program with header bit ``base``."""
    out = [str(base), "\n"]

    def emit(depth: int, block: int, *, last: bool) -> None:
        key = ids[depth][block]
        if key < 2:
            out.append(("" if key == base else str(key)) + ("" if last else ";"))
            return
        if depth:
            out.append("`")
        zero, one = 2 * block, 2 * block + 1
        below = ids[depth + 1]
        if below[zero] == below[one]:
            emit(depth + 1, zero, last=last)
        elif below[zero] == base:  # a bare ``;``: group it, skip it on 1
            out.append("1!;")
            emit(depth + 1, one, last=last)
        elif below[one] == base:
            out.append("0!;")
            emit(depth + 1, zero, last=last)
        else:
            out.append("0!{")
            emit(depth + 1, one, last=False)
            out.append("}")
            emit(depth + 1, zero, last=last)

    emit(0, 0, last=True)
    return "".join(out)


def strml(truth_table: str) -> str:
    """Build a StrML program printing ``truth_table[row]`` for the inputs."""
    _validate_truth_table(truth_table)
    ids = subtree_ids(truth_table)
    zero, one = _build(ids, 0), _build(ids, 1)
    return one if len(one) < len(zero) else zero


def strml_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return strml(request.table)
