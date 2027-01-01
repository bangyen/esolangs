"""Every audit retains its historical evidence or executes a measured replay."""

import copy
import json
import subprocess
import sys
import tempfile
import time
import tomllib
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

import esolangs
from esolangs.generation.grid import grid_area
from esolangs.registry import LANGUAGES
from scripts.docs import ablation_replay, ablations
from tests.support.reference import REFERENCE

_BASELINE = "c046a55d3e7bc330fdb775f2874e736a2bc67da7"
#: Each replays at ``_BASELINE``, so a language audited only since cannot be one.
#: Since 2027-01-01 an answer is read from the whole output, so a pilot's
#: baseline must print its answer bare: 2026-12-30's is the first that does
#: for every pilot.
_PILOTS = {
    next(
        name
        for name, lang in LANGUAGES.items()
        if lang.backend
        and predicate(lang)
        and (audit := ablations.load(name))
        and audit.context.get("audited")
    )
    for predicate in (
        lambda lang: lang.runtime.source_kind == "raster",
        lambda lang: lang.parameterized and lang.contract.answer_mode == "output",
        # The languages that moved to termination since _BASELINE (2027-01-01)
        # read no stdin; they printed there, so they cannot replay it.
        lambda lang: (
            lang.contract.answer_mode == "termination" and lang.runtime.reads_stdin
        ),
        lambda lang: lang.runtime.random and lang.contract.answer_mode == "output",
        lambda lang: lang.runtime.compressed_source,
    )
}


@pytest.mark.weekly
@pytest.mark.cost_evidence("107 ledger sizes went stale while this ran no cases")
@pytest.mark.parametrize("language", sorted(LANGUAGES))
@pytest.mark.usefixtures("retired_source_adapters")
def test_audit_evidence(language: str, tmp_path: Path, monkeypatch) -> None:
    audits = ablations.load_groups(language)
    if LANGUAGES[language].backend is not None:
        assert "ablations" in audits
        audit = audits["ablations"]
        assert audit.context.get("audited") or any(
            isinstance(r, ablation_replay.ReplayRecord) for r in audit.records.values()
        )
    for audit in audits.values():
        ablations.verify(audit, tmp_path)
    if language in _PILOTS:
        _pilot(language, tmp_path)
    if language == REFERENCE:
        _controls(tmp_path, monkeypatch)


def _controls(tmp_path, monkeypatch):
    archive = ablations.load(REFERENCE)
    assert archive is not None
    data = tomllib.loads((ablations.ROOT / archive.path).read_text())["ablations"]
    key = data["archive_refs"][0]
    compact = copy.deepcopy(data)
    for refs in (None, "record", [key, key], [""], [False], [{}]):
        with pytest.raises(ValueError, match="references"):
            ablations.parse_audits(
                REFERENCE, "ablations", compact | {"archive_refs": refs}
            )
    pinned = ablations._archive_source(REFERENCE, "ablations", archive.archive_revision)
    data = {k: v for k, v in data.items() if k != "archive_refs"} | {
        k: pinned[k] for k in data.get("archive_refs", [])
    }
    data = {
        k: pinned[k] if isinstance(v, dict) and v.get("kind") == "archive_ref" else v
        for k, v in data.items()
    }
    assert ablations.parse_audits(REFERENCE, "ablations", data) == archive
    detached = ablations._archive_source(
        REFERENCE, "ablations", archive.archive_revision
    )
    detached[key]["verdict"] = "mutated caller-owned mapping"
    assert (
        ablations._archive_source(REFERENCE, "ablations", archive.archive_revision)[
            key
        ]["verdict"]
        == archive.records[key].verdict
    )
    missing = copy.deepcopy(compact)
    missing["missing_control"] = {"kind": "archive_ref"}
    with pytest.raises(ablation_replay.AuditError, match="missing archived"):
        ablations.parse_audits(REFERENCE, "ablations", missing)
    override = copy.deepcopy(compact)
    override[key] = {"kind": "archive_ref", "verdict": "forged"}
    with pytest.raises(ValueError, match="references"):
        ablations.parse_audits(REFERENCE, "ablations", override)
    del missing["archive_revision"]
    with pytest.raises(ValueError, match="references"):
        ablations.parse_audits(REFERENCE, "ablations", missing)
    with pytest.raises(ablation_replay.AuditError, match="cannot read archived"):
        ablations.parse_audits(
            REFERENCE, "ablations", compact | {"archive_revision": "f" * 40}
        )
    removed = copy.deepcopy(compact)
    removed["archive_refs"].remove(key)
    with pytest.raises(ablation_replay.AuditError, match="records are missing"):
        ablations.verify_archive(
            ablations.parse_audits(REFERENCE, "ablations", removed)
        )
    broken = copy.deepcopy(data)
    broken[key]["verdict"] += " changed"
    with pytest.raises(ablation_replay.AuditError, match="values differ"):
        ablations.verify_archive(ablations.parse_audits(REFERENCE, "ablations", broken))
    retired_key = next(
        k for k, row in data.items() if isinstance(row, dict) and "retirement" in row
    )
    broken = copy.deepcopy(data)
    del broken[retired_key]["retirement"]
    with pytest.raises(ablation_replay.AuditError, match="values differ"):
        ablations.verify_archive(ablations.parse_audits(REFERENCE, "ablations", broken))
    for update in ({"version": True}, {"archive_revision": "main"}):
        with pytest.raises(ValueError, match="audit"):
            ablations.parse_audits(REFERENCE, "ablations", data | update)
    broken = copy.deepcopy(data)
    broken[key]["kind"] = "unverified"
    with pytest.raises(ValueError, match="kind"):
        ablations.parse_audits(REFERENCE, "ablations", broken)
    retired = {
        "version": 1,
        "archive_revision": data["archive_revision"],
        "archive_context": {},
        "control": {
            "kind": "archive",
            "verdict": "retired 2026-11-05: balanced area unchanged",
            "retirement": {"verb": "retired", "date": date(2026, 11, 5)},
        },
    }
    with pytest.raises(ValueError, match="balanced"):
        ablations.parse_audits(REFERENCE, "ablations", retired)
    retired["control"]["retirement"]["balanced"] = [20, 28]
    ablations.parse_audits(REFERENCE, "ablations", retired)
    retired["control"]["retirement"]["balanced"] = [0, 8]
    with pytest.raises(ValueError, match="source anchor"):
        ablations.parse_audits(REFERENCE, "ablations", retired)
    revision = _BASELINE
    source = esolangs.generate(REFERENCE, "0110").source
    balanced = esolangs.generate(REFERENCE, "0110", balance=True).source
    generate = LANGUAGES[REFERENCE].backend.generate
    raw = {
        "kind": "replay",
        "construction": f"{generate.__module__}:{generate.__name__}",
        "audited": date(2026, 11, 5),
        "witness": {"arity": 2, "rule": "parity"},
        "baseline_revision": revision,
        "source": {"unit": "chars", "before": 53, "after": len(source)},
        "balanced": {
            "unit": "cells",
            "before": 55,
            "after": grid_area(balanced),
        },
        "scale": 1,
        "budget": 5,
        "band": "medium",
    }
    record = ablation_replay.parse_replay(REFERENCE, raw)
    archives, builds = [], []
    run = subprocess.run

    def observe(command, *args, **options):
        if command[:2] == ["git", "archive"]:
            archives.append(command[2])
        elif command[:2] == [sys.executable, "-c"] and "input" in options:
            builds.append((options["cwd"], json.loads(options["input"])["balanced"]))
        return run(command, *args, **options)

    monkeypatch.setattr(subprocess, "run", observe)
    ablation_replay.verify_replay(REFERENCE, record, tmp_path)
    checkout = builds[0][0]
    assert archives == [revision]
    assert builds == [(checkout, False), (checkout, True)]
    assert not checkout.exists()
    initial = copy.deepcopy(raw)
    initial["kind"] = "measurement"
    del initial["baseline_revision"]
    initial["source"] = {"unit": "chars", "value": len(source)}
    initial["balanced"] = {"unit": "cells", "value": grid_area(balanced)}
    ablation_replay.verify_replay(
        REFERENCE, ablation_replay.parse_replay(REFERENCE, initial), tmp_path
    )
    assert archives == [revision]
    for change in (
        {"budget": True},
        {"budget": 61},
        {"scale": 2},
        {"rows": []},
        {"rows": [4]},
        {"seed": 0},
        {"witness": {"arity": 2, "rule": "random"}},
        {"witness": {"arity": 21, "rule": "parity"}},
    ):
        with pytest.raises(ValueError, match=r"replay|audit|witness"):
            ablation_replay.parse_replay(REFERENCE, raw | change)
    with pytest.raises(ablation_replay.AuditError, match="source size"):
        ablation_replay.verify_replay(
            REFERENCE,
            replace(
                record, source=replace(record.source, after=record.source.after + 1)
            ),
            tmp_path,
        )
    next_checkout, balanced_build = builds[2]
    assert archives == [revision, revision]
    assert len(builds) == 3
    assert not balanced_build
    assert next_checkout != checkout
    assert not next_checkout.exists()
    monkeypatch.setattr(
        esolangs,
        "generate",
        lambda *_args, **_kwargs: esolangs.ProgramArtifact(".", REFERENCE),
    )
    with pytest.raises(ablation_replay.AuditError, match=r"answer|execution|input"):
        ablation_replay.verify_replay(REFERENCE, record, tmp_path)
    skipped = copy.deepcopy(initial)
    skipped["witness"] = {"arity": 1, "rule": "zero"}
    skipped["source"] = {"unit": "chars", "value": 49}
    del skipped["balanced"]
    monkeypatch.setattr(
        esolangs,
        "generate",
        lambda *_args, **_kwargs: esolangs.ProgramArtifact("+" * 48 + ".", REFERENCE),
    )
    with pytest.raises(ablation_replay.AuditError, match="input-consumption"):
        ablation_replay.verify_replay(
            REFERENCE, ablation_replay.parse_replay(REFERENCE, skipped), tmp_path
        )


def _pilot(language, tmp_path):
    lang = LANGUAGES[language]
    generate = lang.backend.generate
    candidate = esolangs.generate(language, "01")
    unit = (
        "codels"
        if lang.runtime.source_kind == "raster"
        else ("cells" if lang.backend.grid else "chars")
    )
    raw = {
        "kind": "replay",
        "audited": date(2026, 11, 5),
        "construction": f"{generate.__module__}:{generate.__name__}",
        "witness": {"arity": 1, "rule": "parity"},
        "baseline_revision": _BASELINE,
        "source": {"unit": unit, "before": 1, "after": _units(candidate, unit)},
        "scale": 1,
        "budget": 5,
        "band": "medium",
    }
    if lang.runtime.random and lang.contract.answer_mode != "termination":
        raw["seed"] = 0
    draft = ablation_replay.parse_replay(language, raw)
    assert draft.baseline is not None
    with tempfile.TemporaryDirectory(dir=tmp_path) as folder:
        deadline = time.monotonic() + 5
        checkout = Path(folder)
        ablation_replay._extract_baseline(draft.baseline, checkout, deadline)
        baseline = ablation_replay._baseline(
            language, "01", checkout, deadline, balanced=False
        )
        raw["source"]["before"] = _units(baseline, unit)
    ablation_replay.verify_replay(
        language, ablation_replay.parse_replay(language, raw), tmp_path
    )


def _units(artifact, unit):
    program = artifact.source
    if isinstance(program, esolangs.Raster):
        return len(program.rows) * len(program.rows[0])
    if unit == "chars":
        return len(program)
    return grid_area(program)
