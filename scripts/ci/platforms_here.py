"""Run the jobs of platforms.yml on this machine, for the release's macOS check.

GitHub's macOS runners went unassigned in run 51818925589, three attempts in a
row, so no workflow asks for one.  The steps are read from the workflow, not
copied, and run on a fresh clone of ``HEAD``: uncommitted work is not checked.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github/workflows/platforms.yml"


def commands(job: dict[str, Any], version: str) -> list[str]:
    """Return the shell commands of ``job``, the setup action's sync among them."""
    found = []
    for step in job["steps"]:
        if step.get("uses", "").endswith("/actions/setup"):
            if step["with"].get("sync") != "false":
                found.append(f"uv sync -q --group dev --python {version}")
        elif "run" in step:
            found.append(step["run"].replace("${{ matrix.python-version }}", version))
    if any("${{" in command for command in found):
        raise ValueError("a step uses an expression this script does not fill in")
    return found


def run(clone: Path, workflow: dict[str, Any], job: str, version: str) -> bool:
    """Run one job in ``clone``, a variable it exports reaching the next step."""
    exported = clone / "github-env"
    exported.touch()
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    env |= {"RUNNER_OS": "local", "GITHUB_ENV": str(exported)}
    env |= workflow["env"] | workflow["jobs"][job].get("env", {})
    for command in commands(workflow["jobs"][job], version):
        env |= dict(line.split("=", 1) for line in exported.read_text().splitlines())
        shell = ["bash", "-eo", "pipefail", "-c", command]
        if subprocess.run(shell, cwd=clone, env=env, check=False).returncode:
            return False
    return True


def main() -> int:
    """Run every job on every version; return 1 if any failed."""
    workflow = yaml.safe_load(WORKFLOW.read_text())
    results = {}
    for job, spec in workflow["jobs"].items():
        for version in spec["strategy"]["matrix"]["python-version"]:
            with tempfile.TemporaryDirectory() as scratch:
                clone = Path(scratch) / "esolangs"
                subprocess.run(["git", "clone", "-q", ROOT, clone], check=True)
                results[job, version] = run(clone, workflow, job, version)
    for (job, version), passed in results.items():
        print(f"{job} {version}: {'passed' if passed else 'FAILED'}")
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
