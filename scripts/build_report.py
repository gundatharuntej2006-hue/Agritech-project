"""Step B8 - assemble the report from every role's chapters and fill in every number (Role B).

Rule for the whole project: no number is typed into the report. Chapters write placeholders

    {{metrics:test.skill:pct}}                      -> artifacts/metrics.json, key test.skill, as a percentage
    {{metrics:test.skill_ci_district:ci_pct}}       -> "a% to b%"
    {{insights:scenarios[name=T+2,P-20].median_impact_pct:pct_signed}}
    {{insights:top_vulnerable.0.district}}
    {{audit:passed}}  {{tests:passed}}              -> computed while building

and this script replaces them from the audited files, then appends a number-trace table (every number,
its source file and key) for the final row-by-row check (guide B8).

    py scripts/build_report.py                      # artifacts/ -> report/build/report.md (refuses demo data)
    py scripts/build_report.py artifacts_demo --demo --skip-tests   # layout preview, stamped DEMO
    py scripts/build_report.py --final              # also fails if any chapter is still missing
    py scripts/build_report.py --slides             # slides/deck.md -> slides/build/deck.md, same rules

Formats: raw, int (thousands separator), f2, f3, f4, pct (x100, 1 decimal, %), pct2 (2 decimals),
pct_signed / pct2_signed (+/-), pct_value (value already in %, 1 decimal), pct_value_signed,
pct_value2_signed (value already in %, 2 decimals), ci_pct,
ci_pct2, ci_f3, list (comma-separated). A value that rounds to zero is printed without a sign.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

# (file relative to report/, owner, heading used while the chapter is missing) - guide B8 table
CHAPTERS = [
    ("chapters/00_abstract.md", "B drafts, all review", "Abstract"),
    ("chapters/01_introduction.md", "B", "1. Introduction"),
    ("chapters/02_literature_survey.md", "B", "2. Literature survey"),
    ("chapters/03_problem_statement.md", "B", "3. Problem statement and objectives"),
    ("chapters/04_methodology.md", "A (Atul)", "4. Methodology"),
    ("chapters/05_1_model_results.md", "A (Atul)", "5.1 Model results"),
    ("chapters/05_2_climate_impact.md", "C (Ritika)", "5.2 Climate impact results"),
    ("chapters/05_3_software_and_tests.md", "B (backend) + D (interface)", "5.3 Software and tests"),
    ("chapters/05_3_user_interface.md", "D (Kunal)", "5.3 User interface"),
    ("chapters/06_outcomes.md", "C leads, all agree", "6. Outcomes and remaining work"),
    ("chapters/references.md", "B", "References"),
]
PH = re.compile(r"\{\{\s*(\w+):([^}]+?)\s*\}\}")


def _unsign_zero(s):
    """'-0.0%' / '+0.00' -> '0.0%' / '0.00': a value that rounds to zero carries no sign.
    A remaining minus is the typographic minus sign (U+2212), as typed in the chapters ('−20%')."""
    s = s[1:] if s[:1] in "+-" and not any(c in "123456789" for c in s) else s
    return s.replace("-", "−")


class NullValue(ValueError):
    """The key exists but its value is null (e.g. an importance group the model does not use)."""


def fmt(v, how):
    if v is None:
        raise NullValue("value is null")
    if how in ("ci_pct", "ci_pct2", "ci_f3"):
        lo, hi = v
        nd = 2 if how == "ci_pct2" else 1
        f = (lambda x: _unsign_zero(f"{100 * x:.{nd}f}%")) if how != "ci_f3" else (lambda x: _unsign_zero(f"{x:.3f}"))
        return f"{f(lo)} to {f(hi)}"
    if how == "list":
        return ", ".join(str(x) for x in v)
    if how == "raw":
        return str(v)
    x = float(v)
    return _unsign_zero({
        "int": lambda: f"{int(round(x)):,}", "f2": lambda: f"{x:.2f}", "f3": lambda: f"{x:.3f}",
        "f4": lambda: f"{x:.4f}", "pct": lambda: f"{100 * x:.1f}%", "pct2": lambda: f"{100 * x:.2f}%",
        "pct_signed": lambda: f"{100 * x:+.1f}%", "pct2_signed": lambda: f"{100 * x:+.2f}%",
        "pct_value": lambda: f"{x:.1f}%", "pct_value_signed": lambda: f"{x:+.1f}%",
        "pct_value2_signed": lambda: f"{x:+.2f}%"}[how]())


class NotInData(LookupError):
    """A list entry the data does not contain (index past the end, or a selector with no match)."""


def lookup(obj, path):
    """a.b.0.c and list selectors like scenarios[name=T+2,P-20].median_impact_pct"""
    for part in re.findall(r"[^.\[]+(?:\[[^\]]*\])?", path):
        m = re.fullmatch(r"([^\[]+)\[([^=\]]+)=([^\]]*)\]", part)
        if m:
            key, k, want = m.groups()
            hits = [d for d in obj[key] if str(d.get(k)) == want]
            if not hits:
                raise NotInData(f"{key}[{k}={want}] matched 0 entries")
            if len(hits) > 1:
                raise KeyError(f"{key}[{k}={want}] matched {len(hits)} entries")
            obj = hits[0]
        elif isinstance(obj, list):
            if int(part) >= len(obj):
                raise NotInData(f"index {part} but the list has {len(obj)} entries")
            obj = obj[int(part)]
        else:
            obj = obj[part]
    return obj


def run_tests():
    out = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=ROOT,
                         capture_output=True, text=True).stdout
    tail = out.strip().splitlines()[-1] if out.strip() else ""
    get = lambda w: int(m.group(1)) if (m := re.search(rf"(\d+) {w}", tail)) else 0  # noqa: E731
    return {"passed": get("passed"), "failed": get("failed") + get("error"), "summary": tail}


SLIDES = [("../slides/deck.md", "B assembles, D designs, all write", "Slides")]


def build(art, out, demo=False, final=False, skip_tests=False, chapters=None, title="report"):
    art = Path(art)
    from audit import run as audit_run
    sources = {"metrics": json.loads((art / "metrics.json").read_text(encoding="utf-8")),
               "insights": json.loads((art / "insights" / "insights.json").read_text(encoding="utf-8"))
               if (art / "insights" / "insights.json").exists() else {}}
    is_demo = sources["metrics"].get("is_demo") or sources["insights"].get("is_demo")
    if is_demo and not demo:
        sys.exit("refusing: these artefacts are DEMO data (use --demo only for a layout preview)")
    res = audit_run(art)
    fails = [n for n, ok, _ in res if ok is False]
    expected_demo = {"metrics not demo", "insights not demo"}
    if fails and not (demo and set(fails) <= expected_demo):
        sys.exit(f"refusing: audit fails {fails} - fix the artefacts first (owners: A / C)")
    sources["audit"] = {"passed": sum(ok is True for _, ok, _ in res), "failed": len(fails),
                        "skipped": sum(ok is None for _, ok, _ in res), "total": len(res)}
    if skip_tests:
        sources["tests"] = {"passed": "(tests not run)", "failed": "(tests not run)", "summary": ""}
    else:
        sources["tests"] = run_tests()
        if sources["tests"]["failed"] and not demo:
            sys.exit(f"refusing: tests fail ({sources['tests']['summary']})")

    parts, missing, trace, errors, demo_gaps = [], [], [], [], []
    for rel, owner, heading in (chapters or CHAPTERS):
        f = ROOT / "report" / rel
        if not f.exists():
            missing.append(f"{heading} ({owner})")
            parts.append(f"## {heading}\n\n> PENDING - chapter not delivered yet (writer: {owner}).\n")
            continue
        text = f.read_text(encoding="utf-8")

        def sub(m, rel=rel):
            src, spec = m.group(1), m.group(2).strip()
            path, _, how = spec.partition(":")  # key paths never contain ':'
            how = how or "raw"
            try:
                v = fmt(lookup(sources[src], path), how)
            except (NotInData, NullValue) as e:
                # the small demo cannot fill e.g. a top-10 table, Maize rows or a null group; only a layout
                # preview may skip it - real artefacts still refuse
                if is_demo and demo:
                    demo_gaps.append(f"{rel}: {src}:{spec}")
                    return "[demo: n/a]"
                errors.append(f"{rel}: {{{{{src}:{spec}}}}} -> {type(e).__name__}: {e}")
                return f"**[?? {src}:{spec}]**"
            except Exception as e:  # noqa: BLE001
                errors.append(f"{rel}: {{{{{src}:{spec}}}}} -> {type(e).__name__}: {e}")
                return f"**[?? {src}:{spec}]**"
            trace.append((v, f"{src}:{path}", how, rel))
            return v
        parts.append(PH.sub(sub, text).rstrip() + "\n")

    if errors:
        sys.exit("unresolved placeholders:\n  " + "\n  ".join(errors))
    if final and missing:
        sys.exit("refusing --final: missing chapters: " + "; ".join(missing))

    m = sources["metrics"]
    head = [f"<!-- generated by scripts/build_report.py from {art} - do not edit the {title} sources here -->",
            *(["# ML-Based Weather Impact Analysis for Agriculture", "",
                "BAIP508 Environmental Science Project - Dept. of AI & ML, BMSIT&M (batch 5A/A10)", "",
                "Atul Dhull, Tharun Tej, Ritika Girish Kulkarni, Kunal - Guide: Prof. Niranjanamurthy M.", ""]
              if title == "report" else []),
            f"Model version {m.get('version')} | insights model_version {sources['insights'].get('model_version', 'pending')}"
            f" | audit: {sources['audit']['passed']} passed, {sources['audit']['failed']} failed",
            ""]
    if is_demo:
        head += ["> **DEMO LAYOUT PREVIEW - every number below is synthetic. Never submit this file.**", ""]
    tbl = ["", "## Appendix - number trace (check row by row before submission)", "",
           "| # | Value | Source | Format | Chapter |", "|---|---|---|---|---|"]
    tbl += [f"| {i} | {v} | `{s}` | {h} | {c} |" for i, (v, s, h, c) in enumerate(trace, 1)]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(head) + "\n" + "\n".join(parts) + "\n".join(tbl) + "\n", encoding="utf-8")
    return {"out": out, "numbers": len(trace), "missing": missing, "audit": sources["audit"],
            "tests": sources["tests"], "demo": bool(is_demo), "demo_gaps": demo_gaps}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("artifacts", nargs="?", default=str(ROOT / "artifacts"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--demo", action="store_true", help="allow demo artefacts (output stamped DEMO)")
    ap.add_argument("--final", action="store_true", help="fail if any chapter is missing")
    ap.add_argument("--skip-tests", action="store_true")
    ap.add_argument("--slides", action="store_true", help="fill slides/deck.md instead of the report")
    a = ap.parse_args(argv)
    name, folder = ("deck", ROOT / "slides" / "build") if a.slides else ("report", ROOT / "report" / "build")
    out = Path(a.out) if a.out else folder / (f"{name}_DEMO.md" if a.demo else f"{name}.md")
    r = build(a.artifacts, out, a.demo, a.final, a.skip_tests,
              chapters=SLIDES if a.slides else None, title="slides" if a.slides else "report")
    print(f"wrote {r['out']}: {r['numbers']} numbers traced; audit {r['audit']['passed']} passed / "
          f"{r['audit']['failed']} failed; tests {r['tests']['passed']} passed")
    for c in r["missing"]:
        print(f"  pending: {c}")
    if r["demo_gaps"]:
        print(f"  {len(r['demo_gaps'])} list entries beyond the demo data shown as [demo: n/a]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
