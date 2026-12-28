"""/// execution, dialects, and linear source regressions."""

import json
import random

import pytest

import esolangs
from esolangs import serialization
from esolangs._bindings import TEMPLATE_CHAR, fill_runs
from esolangs.exceptions import TemplateError
from esolangs.languages.slashes import interpreter as native
from esolangs.languages.slashes.generator import (
    _decode,
    _entries,
    _unary,
    slashes,
)
from esolangs.languages.slashes.tests.template_shape import _is_unfilled_template
from esolangs.runtime.io import ScriptedIO
from tests.support.vm_support import assert_rejected_output_retry
from tests.support.witness_tables import witnesses


@pytest.mark.medium
def test_all_three_input_tables() -> None:
    for n in range(1, 4):
        for table in witnesses(n):
            code = slashes(table)
            for row in range(1 << n):
                bits = [int(c) for c in f"{row:0{n}b}"]
                io = ScriptedIO("")
                native.run(fill_runs(code, TEMPLATE_CHAR, (("a", "b"),) * n, bits), io)
                assert io.getvalue() == table[row]


def test_rendered_scaling() -> None:
    sizes = []
    for n in (8, 10, 12):
        rng = random.Random(1729)
        table = "".join(str(rng.randrange(2)) for _ in range(1 << n))
        sizes.append(len(slashes(table)))
    assert (sizes[2] - sizes[1]) / (sizes[1] - sizes[0]) <= 4.4


@pytest.mark.parametrize(
    ("code", "expected"),
    [(r"a\/b\\", "a/b\\"), ("/a/b/aaa", "bbb"), ("/a/", ""), ("/a", "")],
)
def test_slashes_conventions(code: str, expected: str) -> None:
    io = ScriptedIO()
    native.run(code, io)
    assert io.getvalue() == expected


def test_slashes_escaped_pattern() -> None:
    io = ScriptedIO()
    native.run(r"/a\/b/c/a/b", io)
    assert io.getvalue() == "c"
    native.run("/a\\", io)
    assert io.getvalue() == "c"


def test_slashes_divergence_controls() -> None:
    from esolangs.languages.slashes.tests.oracle_checks import check_raw_slashes

    check_raw_slashes()
    empty = native._Machine("///", ScriptedIO())
    empty.step()
    before = empty.snapshot()
    empty.step()
    assert empty.snapshot() == before
    assert not empty.halted
    growth = native._Machine("/a/aa/a", ScriptedIO())
    growth.step()
    growth.step()
    assert growth.state[0] == "aa"
    assert not growth.halted


def test_slashes_trailing_escape(monkeypatch: pytest.MonkeyPatch) -> None:
    io = ScriptedIO()
    native.run("\\", io)
    assert io.getvalue() == ""
    native.run("/a/\\", io)
    assert io.getvalue() == ""
    for source, first, remaining in (("a", "a", ()), (r"\!B", "!", ("B",))):
        assert_rejected_output_retry(
            "///",
            source,
            first,
            first + "".join(remaining),
            prefix=0,
            monkeypatch=monkeypatch,
            unchanged_if_unwritten=True,
            following_writes=remaining,
        )


def test_slashes_literal_dollar_and_serialized_template() -> None:
    assert esolangs.run("///", "/a/$/a").unwrap().output == "$"
    assert (
        esolangs.run("Slashalash", "$", limits=esolangs.ExecutionLimits(max_steps=20))
        .unwrap()
        .output
        == "$"
    )
    template = esolangs.generate("///", "01")
    restored = serialization.from_json("///", serialization.to_json("///", template))
    with pytest.raises(TemplateError, match="fill the template"):
        esolangs.run("///", restored).unwrap()
    partial = esolangs.generate("///", "0110").source.replace("$", "a", 1)
    io = ScriptedIO()
    native.run(partial, io)
    assert esolangs.run("///", partial).unwrap().output == io.getvalue()

    # dump_program("///", generate("///", "01")) at 517ab78cf predates spans.
    legacy = (
        '{"char":"$","format":"esolangs.program","kind":"template","language":"///",'
        '"setters":[["a","b"]],"settings":null,"source":'
        r'"/b/a*//*a/a**//a///*\\>qA/>//*\\>qB/>//>qA/C//>qB/D//qA///qB///C/0//D/1/$>qAqB",'
        '"version":1}'
    )
    api = esolangs.Language("///")
    with pytest.raises(esolangs.ProgramError, match="unexpected or missing fields"):
        api.from_json(legacy)
    value = json.loads(legacy)
    start = value["source"].index("$")
    value["spans"] = [[start, start + 1]]
    artifact = api.from_json(json.dumps(value))
    assert isinstance(artifact, esolangs.TemplateArtifact)
    assert artifact.spans == ((start, start + 1),)
    for bit in (0, 1):
        assert api.run(artifact.fill([bit])).unwrap().output == str(bit)
    canonical = api.to_json(artifact)
    assert json.loads(canonical) == value
    assert api.to_json(api.from_json(canonical)) == canonical
    for spans in (None, [], [[True, start + 1]], [[start + 1, start + 2]]):
        with pytest.raises(esolangs.ProgramError, match="span"):
            api.from_json(json.dumps({**value, "spans": spans}))


def test_slashes_template_recognition_rejects_noncanonical_tails(
    subtests: pytest.Subtests,
) -> None:
    zero, one = entries = _entries()
    pair = zero + one
    tails = ["$", ">" + pair, "x>" + pair, "$>" + pair + "q", "$>" + pair + "Z"]
    for tail in [*tails, "$>" + zero]:
        with subtests.test(tail=tail):
            assert not _is_unfilled_template(_unary(entries) + _decode(entries) + tail)


def test_slashes_template_recognition_rejects_changed_prefix() -> None:
    assert not _is_unfilled_template("x" + slashes("01"))


def test_literal_output_avoids_copying_the_unread_suffix() -> None:
    class Source(str):
        def __getitem__(self, index):
            assert not isinstance(index, slice), "literal step sliced the source"
            return super().__getitem__(index)

    io = ScriptedIO()
    native.run(Source("A" * 2000 + r"\/"), io)
    assert io.getvalue() == "A" * 2000 + "/"


def test_deletions_can_reach_back_into_the_preserved_prefix():
    prefix = "." * 300
    machine = native._Machine("/ab//" + prefix + "aaaaabbbbb!", ScriptedIO())
    machine.step()
    for left in reversed(range(5)):
        machine.step()
        assert machine.state == (prefix + "a" * left + "b" * left + "!", ("ab", ""))
    machine.step()
    assert machine.state == (prefix + "!", None)


def _assert_steps_match_replace(text: str) -> None:
    """Compare up to 300 steps with ``str.replace`` on the whole text."""
    machine, rule = native._Machine(text, ScriptedIO()), None
    for _ in range(300):
        # An empty pattern matches forever.
        if not (rule[0] if rule else text):
            break
        if rule is not None:
            if rule[0] in text:
                text = text.replace(*rule, 1)
            else:
                rule = None
        elif text.startswith("/"):
            _, pattern, replacement, text = text.split("/", 3)
            rule = pattern, replacement
        else:
            text = text[1:]
        machine.step()
        assert machine.state == (text, rule)


@pytest.mark.medium
def test_tracked_rewrites_match_searching_the_whole_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Rules reuse patterns, and texts cross ``_SHORT`` in mid-rule."""
    monkeypatch.setattr(native, "_EDITED", 0)
    monkeypatch.setattr(native, "_SHORT", 60)
    # Keeping the old rule's bounds below ``_SHORT`` missed a match here.
    _assert_steps_match_replace(
        "/c///ba///cd/egeffef//eef///cd/egeffef//bb/edegfe//cd/egeffef//d/fhfhg/"
        "cbcabbcaacbacbcbccabcbacaa"
    )
    rng = random.Random(20261209)
    for edited, short in ((0, 0), (2, 24), (native._EDITED, native._SHORT)):
        monkeypatch.setattr(native, "_EDITED", edited)
        monkeypatch.setattr(native, "_SHORT", short)
        for _ in range(500):
            rules = [
                (
                    "".join(rng.choices("ab", k=rng.randint(2, 4))),
                    rng.choice(("", "a", "b", "ba")),
                )
                for _ in range(4)
            ]
            text = "".join(f"/{p}/{r}/" for p, r in rng.choices(rules, k=8))
            _assert_steps_match_replace(text + "".join(rng.choices("ab", k=30)))
