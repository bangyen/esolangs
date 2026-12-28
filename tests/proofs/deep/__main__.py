"""Run the deep proofs of one cost band."""

from __future__ import annotations

import argparse
import importlib
import pkgutil
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

# Run as a script, the repo root is not on the path.
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

#: Bands from most to least often run.  Selecting one runs it and everything
#: before it, so ``ci`` includes ``verify``.
BANDS = ("verify", "ci", "by-hand")

#: What each band is allowed to cost in total, in seconds.  ``test_bands``
#: checks the declared costs against these; the declarations are hand-kept and
#: only as honest as the last person to time the band (``ci`` measured ~36s;
#: ``by-hand`` 431s on 2026-12-21, once execution and workspace measured each
#: row past its last route change and Markont's to n=13).  ``by-hand`` took
#: FRACTRAN's every-row proof from ``ci`` on 2026-12-28 (636 s), after CI run
#: 52397006636 ran the ``ci`` band in 671 s against its 37.
BUDGET = {"verify": 5.0, "ci": 37.0, "by-hand": 1290.0}


#: A leading underscore means a helper, not a proof -- ``_lemmas`` today.  The
#: rule is a convention rather than a list so that adding a second helper does
#: not fail discovery with a confusing "declares no BAND"; the flip side, a
#: proof named with an underscore being skipped, is caught by
#: ``test_bands.py``, which checks the plain-named files are all registered.
def _is_helper(name: str) -> bool:
    """Whether a module under ``deep/`` is support code rather than a proof."""
    return name.startswith("_")


@dataclass(frozen=True)
class Proof:
    """One deep proof and the band it declares."""

    name: str
    band: str
    cost: float
    module: ModuleType


def discover() -> list[Proof]:
    """Every deep proof, in band order then by cost."""
    package = importlib.import_module("tests.proofs.deep")
    found = []
    modules = [
        (info.name, f"tests.proofs.deep.{info.name}")
        for info in pkgutil.iter_modules(package.__path__)
        if not _is_helper(info.name) and not info.name.startswith("test_")
    ]
    source = Path(__file__).resolve().parents[3] / "src"
    modules += [
        (
            path.stem.removeprefix("proof_"),
            ".".join(path.relative_to(source).with_suffix("").parts),
        )
        for path in sorted((source / "esolangs/languages").glob("*/tests/proof_*.py"))
        if not _is_helper(path.stem) and not path.stem.startswith("test_")
    ]
    for name, reference in modules:
        module = importlib.import_module(reference)
        band = getattr(module, "BAND", None)
        cost = getattr(module, "COST", None)
        assert band is not None, (
            f"{name} declares no BAND -- a proof with no band runs nowhere, "
            "which is exactly the silent skip this runner exists to prevent"
        )
        assert band in BANDS, f"{name}: unknown band {band!r}, expected {BANDS}"
        assert isinstance(cost, int | float), f"{name} declares no COST"
        assert callable(getattr(module, "main", None)), (
            f"{name} has no main() -- every deep proof returns an exit code"
        )
        found.append(Proof(name, band, float(cost), module))
    return sorted(found, key=lambda p: (BANDS.index(p.band), p.cost))


def selected(band: str) -> list[Proof]:
    """Every proof in ``band`` or a band that runs more often."""
    if band == "all":
        return discover()
    assert band in BANDS, f"unknown band {band!r}, expected one of {BANDS} or 'all'"
    ceiling = BANDS.index(band)
    return [p for p in discover() if BANDS.index(p.band) <= ceiling]


def main(argv: list[str] | None = None) -> int:
    """Run one band and summarize."""
    parser = argparse.ArgumentParser(prog="python -m tests.proofs.deep")
    parser.add_argument("band", nargs="?", default="all", choices=[*BANDS, "all"])
    parser.add_argument(
        "--list", action="store_true", help="print the registry and run nothing"
    )
    parser.add_argument("--only", action="append", default=[], metavar="PROOF")
    parser.add_argument("--skip", action="append", default=[], metavar="PROOF")
    args = parser.parse_args(argv)

    proofs = selected(args.band)
    if unknown := {*args.only, *args.skip} - {p.name for p in proofs}:
        parser.error(f"no such proof in band {args.band!r}: {sorted(unknown)}")
    proofs = [
        p
        for p in proofs
        if p.name not in args.skip and p.name in (args.only or [p.name])
    ]
    if args.list:
        for proof in discover():
            print(f"{proof.band:8s} {proof.cost:6.1f}s  {proof.name}")
        return 0

    budget = sum(p.cost for p in proofs)
    print(f"deep proofs: band {args.band!r}, {len(proofs)} proofs, ~{budget:.0f}s\n")

    failed = []
    band_start = time.time()
    for proof in proofs:
        print(f"{'=' * 70}\n=== {proof.name}  [{proof.band}]\n{'=' * 70}")
        start = time.time()
        # A proof that reads sys.argv must not see the band name: one that
        # took flags of its own exited 2 on "verify" before a single lemma
        # ran.
        saved, sys.argv = sys.argv, [proof.name]
        try:
            code = proof.module.main()
        except Exception as exc:  # report and keep going
            # Proofs use bare ``assert``; without this a single failure would
            # abort the band and hide every proof after it, which this runner
            # promises cannot happen.
            code = 1
            print(f"    raised {type(exc).__name__}: {exc}")
        finally:
            sys.argv = saved
        elapsed = time.time() - start
        if code:
            failed.append(proof.name)
        print(f"--- {proof.name}: {'FAILED' if code else 'ok'} in {elapsed:.1f}s\n")

    wall = time.time() - band_start
    if failed:
        print(f"{len(failed)} of {len(proofs)} deep proofs failed: {', '.join(failed)}")
        return 1
    # The declared costs are hand-kept; this is the only place the band's real
    # wall time is compared to its budget.  A warning rather than a failure,
    # because a loaded CI box would otherwise turn a cost overrun into a flake.
    ceiling = BUDGET.get(args.band, budget)
    if wall > ceiling:
        print(
            f"warning: band {args.band!r} took {wall:.1f}s, over its {ceiling}s "
            "budget -- raise BUDGET or the proofs' COST"
        )
    print(
        f"all {len(proofs)} deep proofs in band {args.band!r} passed "
        f"({wall:.1f}s, budget {ceiling}s)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
