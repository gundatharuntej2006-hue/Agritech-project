"""Report builder (B8): numbers come only from the audited files; demo, failing audit and unknown keys refuse."""
import json

import pytest

import build_report as br


def test_lookup_paths_and_selectors():
    d = {"a": {"b": [10, 20]}, "s": [{"name": "T+2,P-20", "v": -3.0}, {"name": "T+1", "v": -1.0}]}
    assert br.lookup(d, "a.b.1") == 20
    assert br.lookup(d, "s[name=T+2,P-20].v") == -3.0
    with pytest.raises(br.NotInData):
        br.lookup(d, "s[name=nope].v")
    with pytest.raises(br.NotInData):
        br.lookup(d, "a.b.5")
    with pytest.raises(KeyError):                       # ambiguous selector is always an error
        br.lookup({"s": [{"k": 1}, {"k": 1}]}, "s[k=1]")


def test_formats():
    assert br.fmt(0.1234, "pct") == "12.3%" and br.fmt(0.05, "pct_signed") == "+5.0%"
    assert br.fmt(-4.26, "pct_value_signed") == "−4.3%"           # typographic minus, as in the chapters
    assert br.fmt(-0.043, "pct_value2_signed") == "−0.04%"
    assert br.fmt(-0.004, "pct_value2_signed") == "0.00%"
    assert br.fmt([-0.0123, 0.004], "ci_pct2") == "−1.23% to 0.40%" and br.fmt(-0.0004, "f4") == "−0.0004"
    assert br.fmt([0.01, 0.2], "ci_pct") == "1.0% to 20.0%" and br.fmt(174647, "int") == "174,647"
    assert br.fmt(0.00555, "pct2") == "0.56%" and br.fmt([0.00328, 0.00774], "ci_pct2") == "0.33% to 0.77%"
    # a value that rounds to zero has no sign (no "-0.0%" in the report)
    assert br.fmt(-0.043, "pct_value_signed") == "0.0%" and br.fmt(-0.00004, "pct2_signed") == "0.00%"
    assert br.fmt(-0.0004, "f3") == "0.000" and br.fmt(0.05, "pct2_signed") == "+5.00%"
    with pytest.raises(ValueError):
        br.fmt(None, "pct")


def test_refuses_demo_without_flag(demo_dir, tmp_path):
    with pytest.raises(SystemExit, match="DEMO"):
        br.build(demo_dir, tmp_path / "r.md", skip_tests=True)


def test_demo_preview_fills_and_traces(demo_dir, tmp_path):
    r = br.build(demo_dir, tmp_path / "r.md", demo=True, skip_tests=True)
    text = r["out"].read_text(encoding="utf-8")
    m = json.loads((demo_dir / "metrics.json").read_text(encoding="utf-8"))
    assert "{{" not in text and "DEMO LAYOUT PREVIEW" in text and r["numbers"] > 10
    assert "# ML-Based Weather Impact Analysis for Agriculture" in text   # title block (loop must not shadow it)
    assert br.fmt(m["test"]["skill"], "pct2") in text and "number trace" in text


def test_refuses_when_audit_fails(copy_of, tmp_path):
    art = copy_of(edit=lambda m: m["test"].update(skill=0.99))   # a number that does not recompute
    with pytest.raises(SystemExit, match="audit fails"):
        br.build(art, tmp_path / "r.md", demo=True, skip_tests=True)


def test_unknown_placeholder_stops_build(demo_dir, tmp_path, monkeypatch):
    ch = tmp_path / "report" / "chapters"
    ch.mkdir(parents=True)
    (ch / "x.md").write_text("value {{metrics:test.no_such_key:pct}}", encoding="utf-8")
    monkeypatch.setattr(br, "ROOT", tmp_path)
    monkeypatch.setattr(br, "CHAPTERS", [("chapters/x.md", "B", "X")])
    with pytest.raises(SystemExit, match="unresolved"):
        br.build(demo_dir, tmp_path / "r.md", demo=True, skip_tests=True)


def test_missing_or_null_values_only_tolerated_in_demo_preview(demo_dir, tmp_path, monkeypatch):
    """Rows the small demo lacks (top-10, Maize) and null values show as [demo: n/a] in a --demo
    preview; the same placeholders stop a real build."""
    import json as _j
    import shutil
    ch = tmp_path / "ch.md"
    ch.write_text("{{insights:top_vulnerable.99.district}} {{metrics:per_crop[crop=Maize].skill:pct2}} "
                  "{{metrics:importance.timing:f4}}", encoding="utf-8")
    chapters = [(str(ch), "test", "T")]

    def copy(name, is_demo):
        d = tmp_path / name
        shutil.copytree(demo_dir, d)
        for f in (d / "metrics.json", d / "insights" / "insights.json"):
            j = _j.loads(f.read_text(encoding="utf-8")); j["is_demo"] = is_demo
            if f.name == "metrics.json":
                j["importance"]["timing"] = None
            f.write_text(_j.dumps(j), encoding="utf-8")
        return d

    r = br.build(copy("dm", True), tmp_path / "r.md", demo=True, skip_tests=True, chapters=chapters)
    assert r["out"].read_text(encoding="utf-8").count("[demo: n/a]") == 3 and len(r["demo_gaps"]) == 3

    monkeypatch.setattr(br, "run_tests", lambda: {"passed": 1, "failed": 0, "summary": ""})
    with pytest.raises(SystemExit) as e:
        br.build(copy("real", False), tmp_path / "r2.md", skip_tests=True, chapters=chapters)
    assert "NotInData" in str(e.value) and "NullValue" in str(e.value)
