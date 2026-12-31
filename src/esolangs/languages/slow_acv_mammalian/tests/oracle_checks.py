"""Mutable array model for both jump readings."""

from itertools import product

from esolangs.languages.slow_acv_mammalian.interpreter import _Machine
from tests.support import workspace_oracle as workspace

_WORKSPACE = workspace.workspace_model(
    "slow-acv-mammalian-v1",
    "instruction arrays pointer accumulator input_cursor stopped",
)

_COMMANDS = (
    "SEED",
    "CONFLAGRATE",
    "EXCRETE",
    "CONSUME",
    "FISSION",
    "DIGEST",
    "SPRINT",
    "LEAPFROG",
    "ACCEPT",
    "PRONOUNCE",
)


def _mix(arrays):
    positions = [(a, b) for a, row in enumerate(arrays) for b in range(len(row))]
    for (a, b), (c, d) in zip(
        positions[: len(positions) // 2], reversed(positions), strict=False
    ):
        x, y = arrays[a][b], arrays[c][d]
        if x > y > 0:
            transfer = x // y
            arrays[a][b], arrays[c][d] = x - transfer, (y + transfer) % 256
        elif y > x > 0:
            transfer = y % x
            arrays[a][b], arrays[c][d] = x + transfer, y - transfer


def _model(code, stdin, resume):
    arrays = [[0] for _ in range(23)]
    pc = pointer = acc = cursor = 0
    output = ""
    stopped = False
    trace = []
    for step in range(25):
        halted = stopped or pc >= len(code)
        row = (
            (tuple(map(tuple, arrays)), pointer, acc, pc, stopped),
            halted,
            output,
            cursor,
            cursor,
        )
        trace.append(row)
        if halted:
            return None, trace + [row] * 3
        if step == 24:
            break
        current = arrays[pointer]
        following = pc + 1
        match code[pc]:
            case "SEED":
                for number, array in enumerate(arrays, 1):
                    if array:
                        array[0] = (array[0] + number) % 256
            case "CONFLAGRATE":
                _mix(arrays)
            case "EXCRETE":
                current.append(acc % 255)
                acc = 0
            case "CONSUME" if current:
                acc = current.pop((len(current) - 1) // 2)
            case "FISSION" if current:
                half = current.pop((len(current) - 1) // 2) // 2
                current.insert(0, half)
                current.append(half)
            case "DIGEST":
                acc ^= sum(current)
            case "SPRINT" if acc < len(current):
                pointer = (pointer + current[acc]) % len(arrays)
            case "LEAPFROG" if current and current[-1]:
                target = acc - current[0]
                if target < 1:
                    stopped = True
                    continue
                following = target - (resume == "at")
            case "ACCEPT":
                if cursor == len(stdin):
                    return "input", [*trace, row]
                arrays[0].append((ord(stdin[cursor]) ^ acc) % 256)
                cursor += 1
            case "PRONOUNCE":
                output += chr(acc % 255)
        pc = following
    return None, trace


def _check(factory, code, stdin, resume):
    def build(source, io, resume=resume):
        return factory(source, io, resume_after=resume == "after")

    workspace.agrees(
        _model(code, stdin, resume),
        (build, " ".join(code), stdin),
        (_WORKSPACE, lambda row: (row[0][3], *row[0][:3], row[-1], row[0][4])),
        lambda m: (m.lst, m.ptr, m.acc, m.ind, m._halted_by_command),
        cap=24,
        context=(code, stdin),
    )


def check_raw_slow_acv_mammalian():
    for tail, stdin, resume in product(
        product(_COMMANDS, repeat=2), ("", "ÿΩ"), ("at", "after")
    ):
        code = ("SEED", "ACCEPT", "FISSION", "DIGEST", *tail)
        if not stdin:
            code = code[2:]

        _check(_Machine, code, stdin, resume)

    witness = ("SEED", "SPRINT", "ACCEPT", "DIGEST", "LEAPFROG")
    workspace.check_erasures(_WORKSPACE, _check, _Machine, witness, "A", "after")
