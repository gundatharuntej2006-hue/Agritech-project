"""Export the built report and deck to submission formats (Role B, guide B8).

    py scripts/build_report.py            # first: report/build/report.md (numbers traced, audit + tests run)
    py scripts/build_report.py --slides   #        slides/build/deck.md
    py scripts/export_report.py           # report/build/report.docx (+ .pdf on Windows with Word)
                                          # slides/build/deck.pptx (EVS slide template)

Needs pandoc on PATH, or `pip install pypandoc_binary`. This script only changes layout and never
touches a number. It refuses a demo build, drops HTML comments and the number-trace appendix (that
appendix stays in report.md for the row-by-row check), and turns slide "Notes:" into speaker notes.
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
SLIDE_TEMPLATE = ROOT / "slides" / "evs-reference.pptx"
COMMENT = re.compile(r"<!--.*?-->\n?", re.S)
APPENDIX = re.compile(r"^## Appendix - number trace.*", re.S | re.M)
SLIDE_TITLE = re.compile(r"^## Slide \d+[A-Z]? - (.+?)(?: - (Atul|Tharun|Ritika|Kunal)| \((all)\))?\s*$", re.M)
NUMERIC_MINUS = re.compile(r"(?<![\w-])-(?=\d)")


def pandoc_exe():
    exe = shutil.which("pandoc")
    if exe:
        return exe
    try:
        import pypandoc
        return pypandoc.get_pandoc_path()
    except (ImportError, OSError):
        sys.exit("pandoc not found: install it, or `pip install pypandoc_binary`")


def clean(md, what):
    if "DEMO LAYOUT PREVIEW" in md or re.search(r"model version demo-", md[:600], re.I):
        sys.exit(f"{what} is a demo preview - build it from the real artefacts first")
    if "(tests not run)" in md:
        sys.exit(f"{what} was built with --skip-tests - rebuild it so the test count is real")
    md = APPENDIX.sub("", COMMENT.sub("", md))
    return re.sub(r"\n{3,}", "\n\n", md).strip() + "\n"


def report_md(md):
    md = clean(md, "report.md")
    # the lines above the first chapter (title, course, team, model/audit line) become the cover,
    # which pandoc puts above the table of contents. Chapters start on a new page through the Heading 1
    # style in the Word step: a hard page break after a chapter that exactly fills its last page would
    # leave a blank page.
    i = md.index("\n## ")
    title, *lines = [l.strip() for l in md[:i].splitlines() if l.strip()]
    q = lambda s: '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
    meta = ["---", f"title: {q(title.lstrip('# '))}"]
    meta += [f"{k}: {q(v)}" for k, v in zip(("subtitle", "author", "date"), lines)]
    return "\n".join(meta + ["---", ""]) + md[i:]


def deck_md(md, figures=ROOT / "figures" / "out"):
    md = NUMERIC_MINUS.sub("−", clean(md, "deck.md"))
    md = md[md.index("## Slide 1"):]                       # drop the provenance line and the outline table
    slides = []
    for chunk in re.split(r"\n---\n", md):
        head, _, body = chunk.strip().partition("\n")
        m = SLIDE_TITLE.match(head)
        if not m:
            slides.append(chunk.strip())
            continue
        body, _, notes = body.partition("\nNotes: ")
        who = m.group(2) or m.group(3)
        notes = "\n\n".join(filter(None, [f"Presenter: {who}" if who else "", " ".join(notes.split())]))
        # the first figure named in the notes (figN_name.png from figures/out) goes beside the bullets;
        # pandoc's two-column layout holds one picture, so further figures stay named in the notes only
        figs = [figures / f for f in dict.fromkeys(re.findall(r"fig\d+_\w+\.png", notes))
                if (figures / f).exists()][:1]
        if figs:
            pics = "\n\n".join(f"![]({f.as_posix()})" for f in figs)
            body = (f':::::: {{.columns}}\n::: {{.column width="55%"}}\n{body.strip()}\n:::\n'
                    f'::: {{.column width="45%"}}\n{pics}\n:::\n::::::')
        slides.append(f"## {m.group(1)}\n\n{body.strip()}\n" + (f"\n::: notes\n{notes}\n:::\n" if notes else ""))
    return "\n\n---\n\n".join(slides) + "\n"


def run(args, cwd):
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"{args[0]} failed:\n{r.stderr}")
    if r.stderr.strip():
        print(r.stderr.strip())


def export_deck(pandoc, markdown, output):
    run([pandoc, str(markdown), "-o", str(output), "--from=markdown-implicit_figures", "--slide-level=2",
         "--reference-doc", str(SLIDE_TEMPLATE)], cwd=output.parent)
    # Pandoc keeps the slide master's image relationships but omits its media.
    with ZipFile(SLIDE_TEMPLATE) as reference, ZipFile(output, "a", ZIP_DEFLATED) as deck:
        for name in reference.namelist():
            if name.startswith("ppt/media/evs-emblem-") and name not in deck.namelist():
                deck.writestr(name, reference.read(name))


# Word finishing (layout only): cover on its own page, each chapter (Heading 1) on a new page, bordered tables with a bold repeating header row,
# justified body text (tables left-aligned and kept on one page), centred page numbers from page 2, then the table of contents is refreshed.
WORD_PS = r"""
$ErrorActionPreference = 'Stop'
$w = New-Object -ComObject Word.Application; $w.Visible = $false; $w.DisplayAlerts = 0
try {
  $d = $w.Documents.Open('__DOCX__')
  $d.Styles.Item(-2).ParagraphFormat.PageBreakBefore = $true   # wdStyleHeading1: each chapter on a new page
  foreach ($s in 'Body Text', 'First Paragraph') { try { $d.Styles.Item($s).ParagraphFormat.Alignment = 3 } catch {} }
  foreach ($t in $d.Tables) {
    $t.Borders.Enable = $true
    $t.Range.ParagraphFormat.Alignment = 0; $t.Range.ParagraphFormat.KeepWithNext = $true
    $t.Rows.AllowBreakAcrossPages = $false
    $h = $t.Rows.Item(1); $h.Range.Font.Bold = $true; $h.HeadingFormat = $true
    $h.Shading.BackgroundPatternColor = 15132390
    $t.AutoFitBehavior(1); $t.AutoFitBehavior(2)
  }
  foreach ($p in $d.Paragraphs) {
    if ($p.Range.Text.Trim() -eq 'Table of Contents') { $p.Format.PageBreakBefore = $true; break }
  }
  $d.Paragraphs.Item(1).SpaceBefore = 160
  $sec = $d.Sections.Item(1); $sec.PageSetup.DifferentFirstPageHeaderFooter = $true
  [void]$sec.Footers.Item(1).PageNumbers.Add(1, $false)
  foreach ($toc in $d.TablesOfContents) { $toc.Update() }
  $d.Save(); $d.SaveAs2('__PDF__', 17); $d.Close()
} finally { if ($d) { try { $d.Close([ref]0) } catch {} }; $w.Quit([ref]0) }
"""


def word_to_pdf(docx, pdf):
    """Finish the layout in Word (COM) and save the PDF. Skipped if Word is absent."""
    ps = WORD_PS.replace("__DOCX__", str(docx)).replace("__PDF__", str(pdf))
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                           timeout=300)
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        return f"PDF skipped ({type(e).__name__}); open the .docx in Word and save as PDF"
    if r.returncode or not Path(pdf).exists():
        return f"PDF skipped (Word step failed: {r.stderr.strip()[:300]}); save the .docx as PDF by hand"
    return f"wrote {Path(pdf).relative_to(ROOT)}"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--no-pdf", action="store_true", help="only write the .docx and .pptx")
    a = p.parse_args(argv)
    pandoc = pandoc_exe()
    out = []

    build = ROOT / "report" / "build"
    src = build / "report.md"
    if not src.exists():
        sys.exit("report/build/report.md missing - run py scripts/build_report.py first")
    with tempfile.TemporaryDirectory() as tmp:
        md = Path(tmp) / "report.md"
        md.write_text(report_md(src.read_text(encoding="utf-8")), encoding="utf-8")
        docx = build / "report.docx"
        # image paths in report.md are relative to report/build
        run([pandoc, str(md), "-o", str(docx),
             "--toc", "--toc-depth=1", "--shift-heading-level-by=-1", "--resource-path", str(build)], cwd=build)
        out.append(f"wrote {docx.relative_to(ROOT)}")
        if not a.no_pdf:
            out.append(word_to_pdf(docx, build / "report.pdf"))

        deck = ROOT / "slides" / "build" / "deck.md"
        if deck.exists():
            dmd = Path(tmp) / "deck.md"
            dmd.write_text(deck_md(deck.read_text(encoding="utf-8")), encoding="utf-8")
            pptx = deck.with_suffix(".pptx")
            export_deck(pandoc, dmd, pptx)
            out.append(f"wrote {pptx.relative_to(ROOT)}")
        else:
            out.append("slides/build/deck.md missing - run py scripts/build_report.py --slides for the .pptx")
    print("\n".join(out))


if __name__ == "__main__":
    main()
