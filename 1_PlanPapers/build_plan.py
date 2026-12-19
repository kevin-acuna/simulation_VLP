"""Publication strategy after the 09/12/2026 meeting: extraction of the 09/12 paper slides (Slides.pptx, kept as
the user saved it) and three scenarios (titles, narratives, reference figures).
Meeting outcome (user, 13/12): one single paper discarded; the 09/12 two-paper split kept as an alternative; the
advisors want the main paper centred on localizing several receivers at the same time (new receivers will be built),
broadcast being the means. Goal: most publications without weaker papers, one story per paper, no paper waiting for
the review of another.
User edits of 13/12 23:24 (backup in _backup/), ported here: no building-blocks / comparison / timeline slides, no
"new contributions" and "rules" boxes on the starting point, scenario A with two journals only.
User decisions of 13/12 (second round): no machine learning at all (separate, complete journal); the dataset of the
3D campaign goes to Zenodo and every paper cites it (so the direction paper is a journal in every scenario); the old
scenario B is discarded and replaced by "broadcast conference first, on arXiv, cited by the journals".
The three scenarios differ only in where the broadcast method is published; the direction journal is common.
Same look as the Cambridge / 09/12 decks (master of the UVSQ follow-up deck, Helvetica titles, Arial text).
Run from this folder:  py -3.14 build_plan.py
"""
import re
from pathlib import Path

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.enum.shapes import MSO_CONNECTOR
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

# ---- hyperparameters --------------------------------------------------------------------------
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
A = HERE / "assets"
TEMPLATE = ROOT / "CAMBRIDGE/PPTs/2026-11-03 UVSQ Follow-up Meeting.pptx"
OUTPUT = HERE / "2026-12-13 Publication strategy - Scenarios.pptx"
DATE = "13/12/2026"
AUTHOR = "Kevin Jose ACUNA CONDORI"
TITLE_FONT, BODY_FONT, COVER_FONT = "Helvetica", "Arial", "Times New Roman"
AUTHOR_BLUE = RGBColor(0x29, 0x77, 0xA0)
RED = RGBColor(0xFF, 0x00, 0x00)
DARK = RGBColor(0x40, 0x40, 0x40)
GREY = RGBColor(0x80, 0x80, 0x80)
LINE_GREY = RGBColor(0xBF, 0xBF, 0xBF)
HL = "FFFF00"                                 # yellow highlight, as in the user's edit of the 09/12 slides
SW = 13.333                                   # slide width [in]
M = 0.4                                       # side margin [in]
FIG_MAX_SIDE = 1000                           # reference figures are only shown as thumbnails [px]
# reference figures: name: (path from the repository root, crop box or None)
FIGURES = {
    "tilt.png": ("Sumary_2026/assets/fig_exp3_tilt.png", None),             # direction, tilted vs vertical PD
    "led_pattern.png": ("Sumary_2026/assets/fig_led_pattern.png", None),    # measured pattern vs Lambertian
    "bound_k.png": ("Sumary_2026/assets/fig_bcast_peb_k.png", None),        # broadcast vs cooperative PEB
    "three_ues.png": ("Sumary_2026/assets/fig_bcast_users.png", None),      # simulation, three UEs, one sweep
    "map3d.png": ("Sumary_2026/assets/fig_exp3_map.png", None),             # 3D error, 774 zone positions
    "robots.png": ("CAMBRIDGE/PPTs/final_meeting/assets/proroklab.png", None),   # use case: robot teams
}
# ------------------------------------------------------------------------------------------------
NBSP = "\u00a0"


def prepare_assets():
    A.mkdir(exist_ok=True)
    for name, (src, box) in FIGURES.items():
        im = Image.open(ROOT / src)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, "white")
            bg.paste(im, mask=im.getchannel("A"))
            im = bg
        im = im.convert("RGB")
        if box:
            im = im.crop(box)
        if max(im.size) > FIG_MAX_SIDE:
            k = FIG_MAX_SIDE / max(im.size)
            im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        im.save(A / name)


# ---- helpers (same conventions as Sumary_2026/build_deck.py) ------------------------------------
def typo(s):
    """Non-breaking spaces between numbers and units, around '=' after K and around 'x'."""
    s = re.sub(r"(\d) (cm|m|ms|mm|°|pages|kHz)\b", r"\1" + NBSP + r"\2", s)
    s = re.sub(r"(\d) %", r"\1" + NBSP + "%", s)
    s = re.sub(r"\bK = ", "K" + NBSP + "=" + NBSP, s)
    s = re.sub(r"\bP90 (?=\d)", "P90" + NBSP, s)
    return s.replace(" × ", NBSP + "×" + NBSP).replace(" → ", NBSP + "→ ")


def color(font, c):
    if c == "accent":
        font.color.theme_color = MSO_THEME_COLOR.ACCENT_1
        font.color.brightness = 0.4
    elif isinstance(c, RGBColor):
        font.color.rgb = c


def add_runs(p, runs):
    """runs: (text, size, {bold, italic, color, font, highlight})."""
    for t, size, *opt in runs:
        o = opt[0] if opt else {}
        r = p.add_run()
        r.text = typo(t)
        f = r.font
        f.size = Pt(size)
        f.name = o.get("font", BODY_FONT)
        f.bold = o.get("bold", False)
        f.italic = o.get("italic", False)
        color(f, o.get("color"))
        if o.get("highlight"):                           # rPr: ... highlight before latin
            hl = etree.Element(qn("a:highlight"))
            etree.SubElement(hl, qn("a:srgbClr"), val=o["highlight"])
            r._r.get_or_add_rPr().find(qn("a:latin")).addprevious(hl)


def bullet(p, char="-", indent=0.25):
    ppr = p._p.get_or_add_pPr()
    ppr.set("marL", str(Inches(indent)))
    ppr.set("indent", str(-Inches(indent)))
    etree.SubElement(ppr, qn("a:buFont"), typeface="Arial")
    etree.SubElement(ppr, qn("a:buChar"), char=char)


def text(slide, x, y, w, h, paras, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, space_after=0, bullets=()):
    """paras: list of paragraphs, each a list of runs; bullets: indices of the paragraphs drawn with a dash."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for i, runs in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        add_runs(p, runs)
        if i in bullets:
            bullet(p)
    return tb


def title(slide, key, rest=""):
    runs = [(key, 24, {"bold": True, "color": "accent", "font": TITLE_FONT})]
    if rest:
        runs.append(("  " + rest, 24, {"font": TITLE_FONT}))
    text(slide, 0, 0, 13.0, 0.55, [runs])


def size_of(path):
    return Image.open(path).size


def outline(shape, rgb=LINE_GREY, width=0.75):
    shape.line.color.rgb = rgb
    shape.line.width = Pt(width)


def thumb(slide, path, x, y, w, h, label=None, size=11):
    """Reference figure fitted and centred in the box (x, y, w, h) [in], thin frame, short label below."""
    iw, ih = size_of(path)
    k = min(w / iw, h / ih)
    pw, ph = iw * k, ih * k
    outline(slide.shapes.add_picture(str(path), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2),
                                     Inches(pw), Inches(ph)))
    if label:
        text(slide, x - 0.1, y + h + 0.02, w + 0.2, 0.3, [[(label, size, {"color": GREY})]], align=PP_ALIGN.CENTER)


def line(slide, x1, y1, x2, y2, rgb=LINE_GREY, width=0.75):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb
    c.line.width = Pt(width)
    return c


# ---- slides -----------------------------------------------------------------------------------
def slide_cover(prs):
    s = prs.slides.add_slide(BLANK)
    text(s, 1.0, 2.85, 11.33, 1.3, [[("Publication Strategy", 20, {"bold": True, "font": COVER_FONT})],
                                    [("Scenarios after the 09/12 meeting", 24,
                                      {"bold": True, "font": COVER_FONT, "color": RED})]],
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.BOTTOM, space_after=6)
    text(s, 1.0, 4.82, 11.33, 0.37, [[(AUTHOR, 16, {"font": COVER_FONT, "color": AUTHOR_BLUE})]],
         align=PP_ALIGN.CENTER)
    text(s, 1.0, 5.1, 11.33, 0.37, [[(DATE, 16, {"font": COVER_FONT})]], align=PP_ALIGN.CENTER)


def slide_starting_point(prs):
    """Extraction of the 09/12 slides (Slides.pptx) with what matters for the strategy highlighted; ML removed
    (separate journal)."""
    s = prs.slides.add_slide(BLANK)
    title(s, "STARTING POINT", "The 09/12 slides and the meeting")
    h = {"highlight": HL}
    groups = (("Broadcast draft (simulation)",
               (("T1", [("One sweep for any number of UEs", 14, h)]),
                ("T2", [("Distance from the K powers and the UE orientation", 14)]),
                ("T3", [("Broadcast PEB: 1.3–1.5 × the cooperative PEB", 14)]),
                ("T4", [("NLS on the bound; trends vs K, tilt, SNR", 14)]))),
              ("3D campaign (LISV, 2026)",
               (("E1", [("1,036 positions × 4 PD attitudes, 8 heights", 14)]),
                ("E2", [("No training: direction 1.1°, P90 6.3 cm", 14)]),
                ("E3", [("Accuracy vs number of reorientations K (to do)", 14)]),
                ("E4", [("Receiver tilt: ", 14), ("direction unchanged", 14, h)]),
                ("E5", [("Lambertian vs measured LED pattern (partly)", 14)]))),
              ("Globecom 2026 (rejected)",
               (("G", [("First 3D validation, ", 14), ("text reusable", 14, h)]),)))
    paras, bul = [[("Contributions (09/12)", 17, {"bold": True})]], []
    for head, items in groups:
        paras.append([(head, 14, {"bold": True})])
        for code, runs in items:
            bul.append(len(paras))
            paras.append([(code + "  ", 13, {"color": GREY})] + runs)
    text(s, M + 0.05, 0.8, 7.2, 6.4, paras, space_after=4, bullets=bul)
    xr = 8.1
    line(s, xr - 0.3, 0.95, xr - 0.3, 6.9)
    right = [[("Meeting of 09/12", 17, {"bold": True})],
             [("One single paper: discarded", 14)],
             [("Two papers (09/12 split): alternative", 14)],
             [("Several receivers localized at the same time", 14, h),
              (": the problem to centre on; new receivers will be built", 14)],
             [("Broadcast: the means, not the goal", 14)],
             [(" ", 8)],
             [("Since then", 17, {"bold": True})],
             [("3D campaign dataset on Zenodo (DOI), cited by every paper", 14, h)],
             [("ML correction: separate journal, not in these scenarios", 14)]]
    text(s, xr, 0.8, SW - M - xr, 6.4, right, space_after=4, bullets=(1, 2, 3, 4, 7, 8))


def paper_column(s, x, w, img_h, tag, kind, when, title_, imgs, narrative, footer):
    """One proposed paper: tag + kind + timing, title, two reference figures, narrative, contributions and venue."""
    text(s, x, 1.0, w, 0.6, [[(f"{tag}  {kind}", 16, {"bold": True})], [(when, 12, {"color": GREY})]])
    text(s, x, 1.62, w, 0.85, [[(title_, 14, {"italic": True, "color": DARK})]])
    iw = (w - 0.15) / 2
    for k, (img, label) in enumerate(imgs):
        thumb(s, img, x + k * (iw + 0.15), 2.55, iw, img_h, label)
    text(s, x, 2.55 + img_h + 0.4, w, 6.2 - (2.55 + img_h + 0.4), [[(narrative, 13)]])
    text(s, x, 6.3, w, 0.8, [[(footer, 12, {"color": GREY})]])


def scenario(prs, key, rest, principle, papers):
    s = prs.slides.add_slide(BLANK)
    title(s, key, rest)
    text(s, M + 0.05, 0.55, SW - 2 * M, 0.4, [[(principle, 14, {"color": GREY})]])
    gap = 0.45
    w = (SW - 2 * M - gap * (len(papers) - 1)) / len(papers)
    img_h = 1.35 if len(papers) > 2 else 1.75
    for i, p in enumerate(papers):
        x = M + i * (w + gap)
        if i:
            line(s, x - gap / 2, 1.1, x - gap / 2, 7.0)
        paper_column(s, x, w, img_h, *p)


DIRECTION = ("Experimental Direction Finding With a Single Beam-Steered LED: Receiver-Tilt Invariance and "
             "Non-Lambertian Emission")
FLAGSHIP = "Simultaneous 3-D Localization of Multiple Receivers With a Single Beam-Steered LED"
BROADCAST = "Broadcast 3-D Positioning With a Single Beam-Steered LED: Error Bound and Experimental Validation"
IMG_DIRECTION = ((A / "tilt.png", "tilted vs vertical PD"), (A / "led_pattern.png", "measured LED pattern"))
IMG_FLAGSHIP = ((A / "three_ues.png", "simulation, three UEs"), (A / "robots.png", "use case: robot teams"))
IMG_BROADCAST = ((A / "bound_k.png", "bound vs K"), (A / "map3d.png", "3D campaign"))
VENUE_DIRECTION = "E1–E5 (direction part), G\nJLT, IEEE Photonics Journal or IEEE Sensors Journal"
VENUE_FLAGSHIP = "IEEE Internet of Things Journal or IEEE TWC"


def slide_scenario_a(prs):
    """As edited by the user (13/12 23:24): two journals; footers without the deleted block / M codes."""
    scenario(prs, "SCENARIO A", "Two independent journals",
             "Split by what each paper estimates: the direction needs only TCOM; the positions of many receivers "
             "need the broadcast distance",
             (("A1", "Journal", "submission Q1 2027 (data ready)", DIRECTION, IMG_DIRECTION,
               "Beam alignment needs the direction of the user, not its position. Power ratios cancel the distance "
               "and the PD attitude: 1.1° over 1,036 positions × 4 attitudes, and 0.1° of change when the PD tilts. "
               "The rest comes off-axis, where the LED is not Lambertian; the measured pattern is tested in NLS.",
               VENUE_DIRECTION),
              ("A2", "Journal (flagship)", "after the new receivers", FLAGSHIP, IMG_FLAGSHIP,
               "Cooperative ranging needs an aligned measurement and an uplink per receiver, so its cost grows "
               "with the number of users. One sweep serves them all: each receiver gets its distance from the same "
               "K powers and its own orientation, at 1.3–1.5 × the cooperative bound. Shown with N receivers at "
               "the same time.",
               "T1–T4, E2–E4 (3D part), new receivers\n" + VENUE_FLAGSHIP)))


def slide_scenario_b(prs):
    """New scenario B (13/12): broadcast conference first, on arXiv at submission, cited by both journals."""
    scenario(prs, "SCENARIO B", "Broadcast conference first, then two journals",
             "The broadcast method goes out early in a fast conference and on arXiv; the journals cite it",
             (("B1", "Conference (on arXiv)", "deadline mid-January 2027, decision in March",
               "Broadcast 3-D Indoor Positioning With a Single Beam-Steered LED",
               ((A / "bound_k.png", "bound vs K"), (A / "three_ues.png", "simulation, three UEs")),
               "The broadcast draft, almost ready: one sweep serves any number of receivers, each one getting its "
               "distance from the same K powers and its own orientation, with a bound 1.3–1.5 × the cooperative "
               "one and NLS on the bound. On arXiv at submission, so B2 and B3 can cite it at once.",
               "T1–T4 (simulation)\nICC 2027 workshop (17 Jan., decision 7 Mar.) or EuCNC 2027"),
              ("B2", "Journal (= A1)", "submission Q1 2027 (data ready)", DIRECTION, IMG_DIRECTION,
               "Same paper as A1: direction only, on the Zenodo dataset; it does not need B1.", VENUE_DIRECTION),
              ("B3", "Journal (flagship)", "after the new receivers; cites B1", FLAGSHIP,
               ((A / "map3d.png", "3D campaign"), (A / "robots.png", "use case: robot teams")),
               "Builds on B1: the 3D campaign (K, tilt) and N receivers localized at the same time, with "
               "scalability against cooperative ranging and the orientation and gain of each receiver. The theory "
               "is summarized and cited, so the paper stays on several receivers.",
               "T1–T4 cited from B1, E2–E4 (3D part), new receivers\n" + VENUE_FLAGSHIP)))


def slide_scenario_c(prs):
    """09/12 split with the dataset on Zenodo: C2 becomes the direction journal (= A1), the 3D effect of the tilt
    moves to C1, C3 cites C1 on arXiv."""
    scenario(prs, "SCENARIO C", "Two journals now, several receivers later",
             "The 09/12 split with the dataset on Zenodo: both journals use it; a third paper for several receivers",
             (("C1", "Journal", "submission Q2 2027", BROADCAST, IMG_BROADCAST,
               "Paper 1 of 09/12: broadcast method and bound, simulation, 3D campaign with accuracy vs K and the "
               "effect of the receiver tilt on the distance, which uses the UE orientation.",
               "T1–T4, E1–E4 (3D part)\nIEEE Internet of Things Journal, JLT or IEEE TWC"),
              ("C2", "Journal (= A1)", "submission Q1 2027 (data ready)", DIRECTION, IMG_DIRECTION,
               "With the dataset on Zenodo and the direction only, Paper 2 of 09/12 becomes A1: a journal that does "
               "not need C1.", VENUE_DIRECTION),
              ("C3", "Letter or conference", "after the new receivers; cites C1 (arXiv)",
               "Experimental Demonstration of Simultaneous Multi-Receiver Localization With a Single "
               "Beam-Steered LED", IMG_FLAGSHIP,
               "N receivers on the same sweep. Mostly experimental, it relies on C1 for the method: the step the "
               "advisors found most interesting becomes the shortest paper.",
               "New receivers\nIEEE Communications Letters or ICC 2028")))


def main():
    global BLANK
    prepare_assets()
    prs = Presentation(str(TEMPLATE))
    ids = prs.slides._sldIdLst
    for sid in list(ids):
        prs.part.drop_rel(sid.rId)
        ids.remove(sid)
    BLANK = next(l for l in prs.slide_layouts if l.name == "Blank")
    for make in (slide_cover, slide_starting_point, slide_scenario_a, slide_scenario_b, slide_scenario_c):
        make(prs)
    prs.core_properties.title = "Publication strategy - scenarios (13/12/2026)"
    prs.save(str(OUTPUT))
    print(f"{OUTPUT.name} ({OUTPUT.stat().st_size / 1e6:.1f} MB, {len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
