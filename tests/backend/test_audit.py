"""The audit (guide B6) must pass the demo fixtures except the 'not demo' checks, and catch tampering."""
import pytest

import audit


def fails(path):
    return {name for name, ok, _ in audit.run(path) if ok is False}


def test_demo_fails_only_the_not_demo_checks(demo_dir):
    assert fails(demo_dir) == {"metrics not demo", "insights not demo"}


@pytest.mark.parametrize("edit, check", [
    (lambda m: m["test"].update(skill=m["test"]["skill"] + 0.01), "skill = 1 - mae_model/mae_base"),
    (lambda m: m["loyo"].update(skill=m["loyo"]["skill"] + 0.01), "LOYO skill"),
    (lambda m: m["data"].update(in_scope=m["data"]["raw"] + 1), "filter log never increases"),
])
def test_audit_catches_tampered_metrics(copy_of, edit, check):
    assert check in fails(copy_of(edit=edit))


@pytest.mark.parametrize("edit, check", [
    (lambda i: i.update(model_version="older"), "insights built on current model"),
    (lambda i: i["drought"].update(skill_drought=0.99), "drought skill"),
    (lambda i: i["top_vulnerable"].reverse(), "top_vulnerable = vulnerability.csv head"),
])
def test_audit_catches_tampered_insights(copy_of, edit, check):
    assert check in fails(copy_of(edit_ins=edit))
