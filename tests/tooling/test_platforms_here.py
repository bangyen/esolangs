"""The local platform check runs CI's own steps and reports a failing one."""

import pytest
import yaml

from scripts.ci import platforms_here


def test_every_ci_step_is_run_with_its_version_filled_in() -> None:
    jobs = yaml.safe_load(platforms_here.WORKFLOW.read_text())["jobs"]
    wheel = platforms_here.commands(jobs["distribution"], "3.12")
    assert len(wheel) == 2
    assert "uv build --python 3.12" in wheel[0]
    sync, tests = platforms_here.commands(jobs["execution-platform"], "3.15")
    assert sync.endswith("--python 3.15")
    assert "tests/runtime/test_run_bounded.py" in tests
    with pytest.raises(ValueError, match="does not fill in"):
        platforms_here.commands({"steps": [{"run": "echo ${{ matrix.os }}"}]}, "3.12")


@pytest.mark.parametrize(
    ("last", "passed"), [('test "$SAID" = yes', True), ("false | true", False)]
)
def test_a_failing_step_fails_the_job(tmp_path, *, last: str, passed: bool) -> None:
    steps = [{"run": 'echo SAID=yes >> "$GITHUB_ENV"'}, {"run": last}]
    workflow = {"env": {}, "jobs": {"job": {"steps": steps}}}
    assert platforms_here.run(tmp_path, workflow, "job", "3.12") is passed
