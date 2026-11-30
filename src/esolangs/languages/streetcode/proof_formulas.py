"""Executed command and snapshot-bit bounds."""

from collections.abc import Mapping
from typing import Literal

from esolangs.languages.streetcode.interpreter import _execute, _Machine, _u_turn
from esolangs.languages.streetcode.interpreter._steering import _drive
from esolangs.languages.streetcode.interpreter.geometry import _State


# Sharing the floor and kerb removes two vertical road cells per room;
# it adds no commands, tape cells or coordinate bits, so these bounds remain.
# Flat: each marked entry costs a step, the minority polarity (at most T/2),
# so T/2 + 1 ones, marked as the T/2 - 1 zeros, is the worst; the tail's 51
# columns are crossed once.  A tree (the only program with the
# setup ring's ``U``) runs a fixed setup, 294 steps an input, then drives
# only east or south from row 2 past the setup's 4n + 16 columns, short of
# the bottom and east walls, and halts in place.
def _constant_carets(n: int, rows: list[str]) -> int | None:
    """Count carets for a four-row constant layout."""
    if len(rows) == 4 and rows[2].startswith("|C" + "I" * n + "="):
        return rows[2].count("^")
    return None


def execution_terms(n: int, program: str) -> dict[str, int]:
    """Extract the route, constant fill and tree dimensions."""
    rows = program.splitlines()
    carets = _constant_carets(n, rows)
    constant = carets is not None
    tree = not constant and "U" in program
    return {
        "C": int(constant),
        "Q": carets or 0,
        "U": int(tree),
        "H": len(rows) if tree else 0,
        "W": max(map(len, rows)) if tree else 0,
    }


def _width(value: int) -> int:
    return max(1, value.bit_length()) + (value < 0)


def _steering_bits(car: _State) -> int:
    latch = car.latches
    bits = _width(car.row) + _width(car.col) + 8 + _width(latch.skip_hug)
    if latch.merging_heading is not None:
        bits += 8
    if (merge := latch.merge) is not None:
        bits += (
            _width(merge.target_row)
            + _width(merge.target_col)
            + 8 * (len(merge.turn) + len(merge.latched_heading))
            + 1
        )
    return bits


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Count joint steering, pointer and tape peaks on feasible streets."""
    grid, start, graph = _Machine._compile(tuple(program.splitlines()))  # noqa: SLF001
    cells: dict[int, int] = {}
    strips: dict[_State, tuple[_State, int, int, int]] = {}

    def successors(
        car: _State,
    ) -> Mapping[tuple[int, int], _State | Literal["halt"] | None] | None:
        return graph.get(car) if graph is not None else None

    def strip(car: _State) -> tuple[_State, int, int, int]:
        # A tape-independent strip with no writes has only a net displacement,
        # a greatest prefix displacement and a steering peak.
        path: list[tuple[_State, int]] = []
        while car not in strips:
            op = grid.op_at(car.row, car.col)
            edges = successors(car)
            if op not in ("NOP", "LEFT", "RIGHT") or edges is None:
                break
            targets = set(edges.values())
            if len(targets) != 1:
                break
            following = targets.pop()
            if not isinstance(following, _State):
                break
            offset = int(op == "RIGHT") - int(op == "LEFT")
            path.append((car, offset))
            car = following
        end, delta, highest, steering = strips.get(car, (car, 0, 0, 0))
        for car, offset in reversed(path):
            delta += offset
            highest = max(0, offset + highest)
            steering = max(steering, _steering_bits(car))
            strips[car] = end, delta, highest, steering
        return end, delta, highest, steering

    def follow(
        car: _State,
        pointer: int,
        tape: int,
        peaks: tuple[int, int, int],
        read: int | None = None,
    ) -> int:
        undo: list[tuple[int, int | None]] = []
        steering_peak, pointer_peak, tape_peak = peaks
        while True:
            steering_peak = max(steering_peak, _steering_bits(car))
            pointer_peak = max(pointer_peak, pointer.bit_length())
            tape_peak = max(tape_peak, tape)
            end, delta, highest, steering = strip(car)
            if end != car:
                steering_peak = max(steering_peak, steering)
                pointer_peak = max(pointer_peak, (pointer + highest).bit_length())
                pointer += delta
                car = end
                continue
            op = grid.op_at(car.row, car.col)
            if op == "HALT":
                best = steering_peak + pointer_peak + tape_peak
                break
            if op == "IN" and read is None:
                # Each new read supplies one independent bit. Roll back
                # descendant writes before following the other branch.
                best = max(
                    follow(
                        car,
                        pointer,
                        tape,
                        (steering_peak, pointer_peak, tape_peak),
                        ord(bit),
                    )
                    for bit in "01"
                )
                break
            before = cells.get(pointer, 0)
            if op == "TURN":
                car = _u_turn(grid, car, before)
                continue
            writes = op in ("INC", "DEC", "IN")
            if writes:
                old = cells.get(pointer)
                undo.append((pointer, old))
                if old is not None:
                    tape -= _width(pointer) + _width(old)
            pointer = _execute(op, pointer, cells, read)
            read = None
            after = cells.get(pointer, 0)
            if writes:
                tape += _width(pointer) + _width(after)
            edges = successors(car)
            following = (
                _drive(grid, car, before, after)
                if edges is None
                else edges[int(before != 0), int(after != 0)]
            )
            if not isinstance(following, _State):
                best = (
                    steering_peak
                    + max(pointer_peak, pointer.bit_length())
                    + max(tape_peak, tape)
                )
                break
            car = following
        for address, previous in reversed(undo):
            if previous is None:
                del cells[address]
            else:
                cells[address] = previous
        return best

    return {"P": follow(start, 0, 0, (0, 0, 0))}
