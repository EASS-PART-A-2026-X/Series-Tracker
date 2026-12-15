"""The eval harness itself must keep working (CI runs it with the offline baseline)."""

from evals.run_evals import load_dataset, run


def test_dataset_has_enough_cases():
    cases = load_dataset().cases
    assert 8 <= len(cases) <= 10
    injection_cases = [c for c in cases if c.metadata.get("slice") == "injection"]
    assert len(injection_cases) >= 2


def test_baseline_run_scores_every_case():
    report = run("test")
    assert report.failures == []
    assert len(report.cases) == len(load_dataset().cases)
    assert report.averages() is not None
