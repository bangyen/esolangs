"""Execution cost of the default diagram, expression and lookup forms."""

import re


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Price a longest decision path or the all-one stored input."""
    tokens = re.findall(r"[0-9]+|[^\s]", program)
    definitions: dict[str, int] = {}
    closers: dict[int, int] = {}
    opens: list[int] = []
    for index, token in enumerate(tokens):
        if token == "[":
            opens.append(index)
        elif token == "]":
            closers[opens.pop()] = index

    def operand(start: int) -> tuple[int, int, int]:
        if tokens[start] == "[":
            stop = closers[start]
            return 1, count(start + 1, stop), stop + 1
        return 2, definitions[tokens[start]], start + 2

    def count(index: int, end: int) -> int:
        total = 0
        while index < end:
            if tokens[index : index + 4] == ["^", "1", "&", "$"]:
                # Fresh reads choose either arm independently. Both lambda
                # operands are loaded, and exactly one body executes.
                one_load, one, index = operand(index + 4)
                zero_load, zero, index = operand(index + 3)
                total += 8 + one_load + zero_load + max(zero, one)
                index += 1
            elif (
                tokens[index + 1 : index + 5] == [";", "0", "=", "["]
                and (zero_stop := closers[index + 4]) + 4 < end
                and tokens[zero_stop : zero_stop + 5]
                == ["]", "?", tokens[index], ";", "["]
            ):
                # Mutually exclusive x;0=[zero]?x;[one]? runs at most one arm.
                one_open = zero_stop + 4
                one_stop = closers[one_open]
                zero = count(index + 5, zero_stop)
                one = count(one_open + 1, one_stop)
                total += 10 + max(zero, one)
                assert tokens[one_stop + 1] == "?"
                index = one_stop + 2
            elif tokens[index] == "[":
                stop = closers[index]
                body = count(index + 1, stop)
                index = stop + 1
                if tokens[index + 1 : index + 2] == [":"]:
                    definitions[tokens[index]] = body
                    total += 3
                    index += 2
                else:
                    # Each expression or lookup conditional tests a stored
                    # input bit directly. All ones executes every body.
                    assert tokens[index] == "?"
                    total += 2 + body
                    index += 1
            elif tokens[index + 1 : index + 3] == [";", "!"]:
                total += 3 + definitions[tokens[index]]
                index += 3
            else:
                total += 1
                index += 1
        return total

    return {"E": count(0, len(tokens))}
