"""A comment takes no step (docs/limitations.md, "Interpreter conventions").

Each language's own tests call :func:`assert_comment_takes_no_step` with one
program whose ``~`` marks stand before the first command, between commands,
inside a loop body and after the last command.  A machine that charged a step
per comment (16 did, until 2027-01-01) fails it.
"""

import esolangs

#: A letter no case uses as a command, a space, a newline and a non-ASCII
#: character, with their parametrize ids.
COMMENTS = ("z", " ", "\n", "\u00a7")
COMMENT_IDS = ("letter", "space", "newline", "other")

_LIMITS = esolangs.ExecutionLimits(max_steps=10_000)


def _run(name: str, source: str, stdin: str) -> tuple[str, int | None]:
    result = esolangs.run(name, source, stdin=stdin, limits=_LIMITS).unwrap()
    return result.output, result.steps


def assert_comment_takes_no_step(
    name: str, marked: str, comment: str, stdin: str = "", *, letter: str = "z"
) -> None:
    """The program with ``comment`` at every ``~`` prints the same and takes
    the same steps as the bare one; ``letter`` stands in for ``z`` where a
    letter is a command."""
    bare = marked.replace("~", "")
    commented = marked.replace("~", letter if comment == "z" else comment)
    base = _run(name, bare, stdin)
    assert base[1], "the bare program takes steps"
    assert _run(name, commented, stdin) == base, (name, commented)
