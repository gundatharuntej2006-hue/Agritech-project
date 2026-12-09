"""EVS Review 2 deck in the official BAIP508 format (Role B).

    py scripts/make_evs_deck.py            # -> slides/build/EVS_Review2.pptx (+ slides/build/evs_review.md)

Fills slides/evs-review2-template.pptx (the department's 12-slide Review 2 format) with the content of
slides/evs_review.md. The numbers go through scripts/build_report.py first, so they come only from the
audited artefacts and the same refusals apply (demo data, failing audit, unknown key). Citations [@N]
use the report's reference numbers; they are renumbered in order of first citation and the last slide
lists them in IEEE style. Needs python-pptx (pip install python-pptx) and Pillow.
"""
import argparse
import copy
import re
import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_report as br  # noqa: E402

TEMPLATE = ROOT / "slides" / "evs-review2-template.pptx"
SOURCE = "../slides/evs_review.md"                       # relative to report/, as build_report expects
NAVY, BLUE, PALE, INK = RGBColor(26, 50, 96), RGBColor(69, 144, 184), RGBColor(232, 239, 246), RGBColor(38, 38, 38)
TOP, BOTTOM, LEFT, WIDTH = 2.12, 6.92, 0.49, 12.34       # content area under the title bar, above the footer

# IEEE entries for the report references used in this deck (report/chapters/references.md numbers)
IEEE = {
    2: 'W. Schlenker and M. J. Roberts, "Nonlinear temperature effects indicate severe damages to U.S. crop yields '
       'under climate change," Proc. Natl. Acad. Sci. USA, vol. 106, no. 37, pp. 15594–15598, 2009.',
    3: 'D. B. Lobell and M. B. Burke, "On the use of statistical models to predict crop yield responses to climate '
       'change," Agric. Forest Meteorol., vol. 150, no. 11, pp. 1443–1452, 2010.',
    4: 'D. B. Lobell, W. Schlenker, and J. Costa-Roberts, "Climate trends and global crop production since 1980," '
       'Science, vol. 333, no. 6042, pp. 616–620, 2011.',
    5: 'D. B. Lobell, A. Sibley, and J. I. Ortiz-Monasterio, "Extreme heat effects on wheat senescence in India," '
       'Nature Climate Change, vol. 2, no. 3, pp. 186–189, 2012.',
    6: 'M. Auffhammer, V. Ramanathan, and J. R. Vincent, "Integrated model shows that atmospheric brown clouds and '
       'greenhouse gases have reduced rice harvests in India," Proc. Natl. Acad. Sci. USA, vol. 103, no. 52, '
       'pp. 19668–19672, 2006.',
    7: 'D. S. Pai et al., "Development of a new high spatial resolution (0.25° × 0.25°) long period (1901–2010) daily '
       'gridded rainfall data set over India and its comparison with existing data sets over the region," Mausam, '
       'vol. 65, no. 1, pp. 1–18, 2014.',
    8: 'A. K. Srivastava, M. Rajeevan, and S. R. Kshirsagar, "Development of a high resolution daily gridded '
       'temperature data set (1969–2005) for the Indian region," Atmos. Sci. Lett., vol. 10, no. 4, pp. 249–254, 2009.',
    9: 'P. K. Sen, "Estimates of the regression coefficient based on Kendall\'s tau," J. Amer. Statist. Assoc., '
       'vol. 63, no. 324, pp. 1379–1389, 1968.',
    11: 'D. R. Roberts et al., "Cross-validation strategies for data with temporal, spatial, hierarchical, or '
        'phylogenetic structure," Ecography, vol. 40, no. 8, pp. 913–929, 2017.',
    12: 'T. van Klompenburg, A. Kassahun, and C. Catal, "Crop yield prediction using machine learning: A systematic '
        'literature review," Comput. Electron. Agric., vol. 177, Art. no. 105709, 2020.',
    14: 'IPCC, Climate Change 2021: The Physical Science Basis. Contribution of Working Group I to the Sixth '
        'Assessment Report. Cambridge, U.K.: Cambridge Univ. Press, 2021, doi: 10.1017/9781009157896.',
    15: 'NASA Langley Research Center, "POWER (Prediction Of Worldwide Energy Resources) project: Daily '
        'agroclimatology data." [Online]. Available: https://power.larc.nasa.gov',
    16: 'Directorate of Economics and Statistics, Ministry of Agriculture & Farmers Welfare, Govt. of India, '
        '"District-wise crop area, production and yield (APY) statistics, 1997–98 onwards," India Data Portal.',
    17: 'GADM, "Database of Global Administrative Areas, version 4.1, India level 2," 2022. [Online]. '
        'Available: https://gadm.org',
    18: 'B. Efron and R. J. Tibshirani, An Introduction to the Bootstrap. New York, NY, USA: Chapman & Hall, 1993.',
    19: 'L. Breiman, "Random forests," Mach. Learn., vol. 45, no. 1, pp. 5–32, 2001.',
    21: 'United Nations, "Transforming our world: The 2030 Agenda for Sustainable Development," UN General '
        'Assembly Resolution A/RES/70/1, 2015.',
    23: 'R. Gupta, E. Somanathan, and S. Dey, "Global warming and local air pollution have reduced wheat yields in '
        'India," Climatic Change, vol. 140, no. 3–4, pp. 593–604, 2017.',
}
CITE = re.compile(r"\[(@\d+(?:\s*,\s*@\d+)*)\]")


# ---------------------------------------------------------------- source

def parse(md):
    """Built evs_review.md -> {slide number: {title, sub, bullets[(level, text)], table, flow, pics, notes, meta}}"""
    md = br_clean(md)
    slides = {}
    for chunk in re.split(r"^# ", md, flags=re.M)[1:]:
        head, _, body = chunk.partition("\n")
        num, _, title = head.strip().partition(" ")
        s = {"title": title, "sub": None, "bullets": [], "table": [], "flow": [], "pics": [], "notes": "", "meta": {}}
        body, _, notes = body.partition("\nNotes: ")
        s["notes"] = " ".join(notes.split())
        for line in body.splitlines():
            if not line.strip():
                continue
            if m := re.match(r"(title|member|guide|guide_dept): (.*)", line):
                s["meta"].setdefault(m[1], []).append(m[2].strip())
            elif line.startswith("sub: "):
                s["sub"] = line[5:].strip()
            elif line.startswith("flow: "):
                s["flow"] = [tuple(x.strip() for x in box.split("::", 1)) for box in line[6:].split(" -> ")]
            elif line.startswith("|"):
                s["table"].append([c.strip() for c in line.strip().strip("|").split("|")])
            elif m := re.match(r"!\[(.*?)\]\((.+?)\)", line.strip()):
                s["pics"].append((m[1], ROOT / m[2]))
            elif m := re.match(r"( *)- (.*)", line):
                s["bullets"].append((1 if m[1] else 0, m[2]))
            elif s["bullets"]:                              # continuation line
                lvl, t = s["bullets"][-1]
                s["bullets"][-1] = (lvl, t + " " + line.strip())
        slides[int(num)] = s
    return slides


def br_clean(md):
    if "DEMO LAYOUT PREVIEW" in md:
        sys.exit("refusing: evs_review.md was built from demo artefacts")
    md = re.sub(r"<!--.*?-->\n?", "", md, flags=re.S)
    return re.sub(r"^## Appendix - number trace.*", "", md, flags=re.S | re.M)


def renumber(slides):
    """[@N] -> [k] in order of first citation across the deck; returns the IEEE list in that order."""
    order = []

    def sub(m):
        out = []
        for n in (int(x.strip().lstrip("@")) for x in m[1].split(",")):
            if n not in IEEE:
                sys.exit(f"reference [{n}] has no IEEE entry in make_evs_deck.py")
            if n not in order:
                order.append(n)
            out.append(order.index(n) + 1)
        return ", ".join(f"[{k}]" for k in sorted(out))
    for k in sorted(slides):
        s = slides[k]
        s["bullets"] = [(lvl, CITE.sub(sub, t)) for lvl, t in s["bullets"]]
        s["table"] = [[CITE.sub(sub, c) for c in row] for row in s["table"]]
        s["flow"] = [tuple(CITE.sub(sub, x) for x in box) for box in s["flow"]]
    return [IEEE[n] for n in order]


# ---------------------------------------------------------------- drawing helpers

def add_runs(para, text, size, color=INK, bold=False):
    for i, part in enumerate(re.split(r"\*\*(.+?)\*\*", text)):
        if part:
            r = para.add_run()
            r.text = part
            r.font.size, r.font.bold = Pt(size), bold or i % 2 == 1
            r.font.color.rgb = color


def fill_text(shape, bullets, size, x=None, w=None, top=TOP, bottom=BOTTOM):
    shape.left, shape.top = Inches(LEFT if x is None else x), Inches(top)
    shape.width, shape.height = Inches(WIDTH if w is None else w), Inches(bottom - top)
    tf = shape.text_frame
    tf.clear()
    tf.auto_size, tf.word_wrap = MSO_AUTO_SIZE.NONE, True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    for i, (lvl, text) in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.level = lvl
        p.space_after = Pt(5)
        add_runs(p, text, size - 2 * lvl)


def add_table(slide, rows, top, bottom, widths, size):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(LEFT), Inches(top), Inches(WIDTH),
                                   Inches(bottom - top))
    t = shape.table
    for j, w in enumerate(widths):
        t.columns[j].width = Inches(WIDTH * w / sum(widths))
    for i, row in enumerate(rows):
        for j, text in enumerate(row):
            c = t.cell(i, j)
            c.fill.solid()
            c.fill.fore_color.rgb = NAVY if i == 0 else (PALE if i % 2 else RGBColor(255, 255, 255))
            c.margin_left = c.margin_right = Inches(0.08)
            c.margin_top = c.margin_bottom = Inches(0.04)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = c.text_frame
            tf.clear()
            tf.word_wrap = True
            add_runs(tf.paragraphs[0], text, size, RGBColor(255, 255, 255) if i == 0 else INK, bold=i == 0)
    return shape


def add_picture(slide, path, x, y, w, h, caption=None):
    """Largest picture with the image's aspect ratio inside the box (x, y, w, h inches), centred, captioned."""
    cap_h = 0.3 if caption else 0
    iw, ih = Image.open(path).size
    scale = min(w / iw, (h - cap_h) / ih)
    pw, ph = iw * scale, ih * scale
    px, py = x + (w - pw) / 2, y + (h - cap_h - ph) / 2
    pic = slide.shapes.add_picture(str(path), Inches(px), Inches(py), Inches(pw), Inches(ph))
    pic.line.color.rgb, pic.line.width = RGBColor(190, 198, 208), Pt(0.75)
    if caption:
        tb = slide.shapes.add_textbox(Inches(x), Inches(py + ph + 0.02), Inches(w), Inches(cap_h))
        p = tb.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        add_runs(p, caption, 11, RGBColor(90, 90, 90))
        tb.text_frame.paragraphs[0].runs[0].font.italic = True


def add_flow(slide, boxes, top, height):
    """Snake flowchart: first half left to right, second half right to left under it, block arrows between."""
    per_row = (len(boxes) + 1) // 2
    gap, row_gap = 0.42, 0.42
    bw = (WIDTH - gap * (per_row - 1)) / per_row
    bh = (height - row_gap) / 2
    pos = []
    for i in range(len(boxes)):
        r, c = divmod(i, per_row)
        c = c if r == 0 else per_row - 1 - c
        pos.append((LEFT + c * (bw + gap), top + r * (bh + row_gap)))
    for i, ((title, detail), (x, y)) in enumerate(zip(boxes, pos)):
        b = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(bw), Inches(bh))
        b.fill.solid()
        b.fill.fore_color.rgb = NAVY if i % 2 == 0 else BLUE
        b.line.fill.background()
        b.adjustments[0] = 0.12
        tf = b.text_frame
        tf.word_wrap, tf.auto_size = True, MSO_AUTO_SIZE.NONE
        tf.margin_left = tf.margin_right = Inches(0.07)
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        add_runs(p, f"{i + 1}. {title}", 12.5, RGBColor(255, 255, 255), bold=True)
        q = tf.add_paragraph()
        q.alignment = PP_ALIGN.CENTER
        add_runs(q, detail, 10.5, RGBColor(255, 255, 255))
    for i in range(len(boxes) - 1):
        (x0, y0), (x1, y1) = pos[i], pos[i + 1]
        if y1 > y0:                                            # down to the next row
            kind, ax, ay, aw, ah = MSO_SHAPE.DOWN_ARROW, x0 + bw / 2 - 0.16, y0 + bh + 0.04, 0.32, row_gap - 0.08
        elif x1 > x0:
            kind, ax, ay, aw, ah = MSO_SHAPE.RIGHT_ARROW, x0 + bw + 0.05, y0 + bh / 2 - 0.15, gap - 0.1, 0.3
        else:
            kind, ax, ay, aw, ah = MSO_SHAPE.LEFT_ARROW, x1 + bw + 0.05, y0 + bh / 2 - 0.15, gap - 0.1, 0.3
        a = slide.shapes.add_shape(kind, Inches(ax), Inches(ay), Inches(aw), Inches(ah))
        a.fill.solid()
        a.fill.fore_color.rgb = RGBColor(150, 159, 167)
        a.line.fill.background()


def placeholder(slide, idx):
    return next(sh for sh in slide.placeholders if sh.placeholder_format.idx == idx)


def set_notes(slide, text):
    if text:
        slide.notes_slide.notes_text_frame.text = text


# ---------------------------------------------------------------- slides

def title_slide(slide, meta):
    head = next(sh for sh in slide.placeholders if sh.placeholder_format.idx == 1)
    line = next(p for p in head.text_frame.paragraphs if "Title:" in "".join(r.text for r in p.runs))
    line.runs[0].text = f"Title: {meta['title'][0]}"
    for r in line.runs[0:1]:
        r.font.size = Pt(26)
    body = next(sh for sh in slide.shapes if sh.has_text_frame and "Presented By" in sh.text_frame.text)
    body.top = Inches(3.8)                                     # clear of the title line
    paras = body.text_frame.paragraphs
    template_line = paras[2]._p
    for p in paras[1:5]:                                       # blank line + the three "Mr. X ... USN" lines
        p._p.getparent().remove(p._p)
    anchor = body.text_frame.paragraphs[0]._p
    for m in reversed(meta["member"]):
        name, _, usn = (x.strip() for x in m.partition("|"))
        p = copy.deepcopy(template_line)
        for r in p.findall(qn("a:r"))[1:]:
            p.remove(r)
        p.find(qn("a:r")).find(qn("a:t")).text = f"{name}\t{usn}"
        ppr = p.find(qn("a:pPr"))
        if ppr is None:
            ppr = p.makeelement(qn("a:pPr"), {})
            p.insert(0, ppr)
        ppr.set("marL", str(Inches(1.6)))
        tabs = ppr.makeelement(qn("a:tabLst"), {})
        tabs.append(tabs.makeelement(qn("a:tab"), {"pos": str(Inches(4.6)), "algn": "l"}))
        ppr.insert(0, tabs)
        anchor.addnext(p)
    paras = body.text_frame.paragraphs
    guide = next(i for i, p in enumerate(paras) if "guidance" in "".join(r.text for r in p.runs))
    paras[guide + 1].runs[0].text = meta["guide"][0]
    paras[guide + 2].runs[0].text = meta["guide_dept"][0]
    for r in paras[guide + 2].runs[1:]:
        r.text = ""


def content_slide(slide, s, footer):
    body = placeholder(slide, 1)
    if s["sub"]:
        box = next((sh for sh in slide.shapes if sh.name.startswith("TextBox")), None)
        if box is not None:
            box.text_frame.paragraphs[0].runs[0].text = s["sub"]
            for r in box.text_frame.paragraphs[0].runs[1:]:
                r.text = ""
    has_sub_box = any(sh.name.startswith("TextBox") for sh in slide.shapes)
    top = TOP + (0.35 if has_sub_box else 0)
    if s["flow"]:
        add_flow(slide, s["flow"], top + 0.05, 2.75)
        fill_text(body, s["bullets"], 15, top=top + 3.0)
    elif s["table"]:
        n = len(s["bullets"])
        tb = BOTTOM - (0.5 * n if n else 0)
        widths = [1, 1.25, 1.45] if len(s["table"][0]) == 3 else [1] * len(s["table"][0])
        add_table(slide, s["table"], top + 0.05, tb, widths, 13 if len(s["table"]) > 4 else 14)
        if n:
            fill_text(body, s["bullets"], 14, top=tb + 0.1)
        else:
            body._element.getparent().remove(body._element)
    elif s["pics"]:
        text_w = 6.55
        fill_text(body, s["bullets"], 15 if len(s["bullets"]) > 4 else 17, w=text_w, top=top)
        x0, w = LEFT + text_w + 0.2, WIDTH - text_w - 0.2
        pics = s["pics"]
        if len(pics) == 1:
            add_picture(slide, pics[0][1], x0, top, w, BOTTOM - top, pics[0][0])
        else:
            cols, rows = 2, (len(pics) + 1) // 2
            cw, ch = w / cols, (BOTTOM - top) / rows
            for i, (cap, path) in enumerate(pics):
                r, c = divmod(i, cols)
                if r == rows - 1 and len(pics) % 2 and c == 0:  # centre a last odd picture
                    c = 0.5
                add_picture(slide, path, x0 + c * cw + 0.05, top + r * ch, cw - 0.1, ch - 0.05, cap)
    else:
        n_chars = sum(len(t) for _, t in s["bullets"])
        fill_text(body, s["bullets"], 18 if n_chars < 700 else 17 if n_chars < 900 else 16, top=top)
    if footer is not None and not any(sh.shape_type == 6 for sh in slide.shapes):
        slide.shapes._spTree.append(copy.deepcopy(footer))
    set_notes(slide, s["notes"])


def references_slide(slide, refs):
    body = placeholder(slide, 1)
    fill_text(body, [], 10)
    tf = body.text_frame
    body_pr = tf._txBody.find(qn("a:bodyPr"))                  # two columns: the IEEE list fits one slide
    body_pr.set("numCol", "2")
    body_pr.set("spcCol", str(Inches(0.3)))
    for i, ref in enumerate(refs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(2)
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(Inches(0.45)))
        pPr.set("indent", str(-Inches(0.45)))
        pPr.insert(0, pPr.makeelement(qn("a:buNone"), {}))
        add_runs(p, f"[{i + 1}]\t{ref}", 10.5 if len(refs) <= 14 else 9.5)


def make(art, out_pptx, skip_tests=True):
    built = ROOT / "slides" / "build" / "evs_review.md"
    built.parent.mkdir(parents=True, exist_ok=True)
    br.build(art, built, skip_tests=skip_tests,
             chapters=[(SOURCE, "B writes, all check", "EVS Review 2")], title="slides")
    slides = parse(built.read_text(encoding="utf-8"))
    refs = renumber(slides)
    prs = Presentation(str(TEMPLATE))
    footer = next(sh for sh in prs.slides[2].shapes if sh.shape_type == 6)._element
    title_slide(prs.slides[0], slides[1]["meta"])
    for k in range(3, 12):
        content_slide(prs.slides[k - 1], slides[k], footer)
    references_slide(prs.slides[11], refs)
    prs.save(str(out_pptx))
    return len(prs.slides), len(refs)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("artifacts", nargs="?", default=str(ROOT / "artifacts"))
    p.add_argument("--out", default=str(ROOT / "slides" / "build" / "EVS_Review2.pptx"))
    a = p.parse_args(argv)
    n, r = make(a.artifacts, Path(a.out))
    print(f"wrote {Path(a.out).relative_to(ROOT)}: {n} slides, {r} IEEE references")


if __name__ == "__main__":
    main()
