"""Follow-up meeting with Luc, Bastien and Hongyu (09/12/2026): recap of the last three months (Cambridge visit,
events, hackathon, OPTI-6G final event), current work, and the decision on the broadcast / 3D-experiment
paper(s) requested by Bastien (contributions + outline of both scenarios).
Same look as the Cambridge decks: master of the UVSQ follow-up deck, cover and "Thank you" in Times New Roman,
section titles in Helvetica 24 (accent colour), Arial text.
Run from this folder after make_assets.py:  py -3.14 build_deck.py
Numbers: OPTI-6G/Final_Event/results (zone-only, as in the Final Event deck and D4.3), F_broadcast_Konly/paper,
GLOBECOM_2026/main.tex and the TIM manuscript (CAMBRIDGE/manuscript).
"""
import re
from pathlib import Path

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE, MSO_THEME_COLOR
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

# ---- hyperparameters --------------------------------------------------------------------------
HERE = Path(__file__).resolve().parent
A = HERE / "assets"
P = HERE / "photos"
TEMPLATE = HERE.parent / "CAMBRIDGE/PPTs/2026-11-03 UVSQ Follow-up Meeting.pptx"
OUTPUT = HERE / "2026-12-09 Follow-up meeting - Recap and next steps.pptx"
DATE = "09/12/2026"
AUTHOR = "Kevin Jose ACUNA CONDORI"
TITLE_FONT, BODY_FONT, COVER_FONT = "Helvetica", "Arial", "Times New Roman"
AUTHOR_BLUE = RGBColor(0x29, 0x77, 0xA0)
RED = RGBColor(0xFF, 0x00, 0x00)
DARK = RGBColor(0x40, 0x40, 0x40)
GREY = RGBColor(0x80, 0x80, 0x80)
LINE_GREY = RGBColor(0xBF, 0xBF, 0xBF)
SW = 13.333                                   # slide width [in]
M = 0.4                                       # side margin [in]
NO_STYLE_TABLE = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"   # "No Style, No Grid"
# ------------------------------------------------------------------------------------------------
NBSP = "\u00a0"


def typo(s):
    """Non-breaking spaces between numbers and units, around '=' after K and around 'x'."""
    s = re.sub(r"(\d) (cm|m|ms|mm|°|pages|kHz)\b", r"\1" + NBSP + r"\2", s)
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
        if o.get("highlight"):                           # text highlight (rPr: ... highlight before latin)
            hl = etree.Element(qn("a:highlight"))
            etree.SubElement(hl, qn("a:srgbClr"), val=o["highlight"])
            r._r.get_or_add_rPr().find(qn("a:latin")).addprevious(hl)


def bullet(p, char="-", indent=0.25):
    ppr = p._p.get_or_add_pPr()
    ppr.set("marL", str(Inches(indent)))
    ppr.set("indent", str(-Inches(indent)))
    if char:
        etree.SubElement(ppr, qn("a:buFont"), typeface="Arial")
        etree.SubElement(ppr, qn("a:buChar"), char=char)


def text(slide, x, y, w, h, paras, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, space_after=0, bullets=(),
         hanging=(), hang=0.55):
    """paras: list of paragraphs, each a list of runs (text, size, {bold, italic, color, font});
    bullets: indices of the paragraphs drawn with a dash; hanging: indices with a hanging indent of
    hang [in] (number, tab, text)."""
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
        elif i in hanging:
            bullet(p, char=None, indent=hang)
    return tb


def title(slide, key, rest="", extra=()):
    runs = [(key, 24, {"bold": True, "color": "accent", "font": TITLE_FONT})]
    if rest:
        runs.append(("  " + rest, 24, {"font": TITLE_FONT}))
    text(slide, 0, 0, 13.0, 0.55, [runs + list(extra)])


def size_of(path):
    return Image.open(path).size


def outline(shape, rgb=LINE_GREY, width=0.75):
    shape.line.color.rgb = rgb
    shape.line.width = Pt(width)


def picture(slide, path, x, y, w=None, h=None, framed=False):
    """Picture of width w or height h [in], keeping its aspect ratio; returns (w, h)."""
    iw, ih = size_of(path)
    w, h = (w, w * ih / iw) if w else (h * iw / ih, h)
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    if framed:
        outline(pic)
    return w, h


def movie(slide, video, poster, x, y, h):
    """Video of height h [in] with the aspect ratio of its poster frame; returns (w, h)."""
    iw, ih = size_of(poster)
    w = h * iw / ih
    mv = slide.shapes.add_movie(str(video), Inches(x), Inches(y), Inches(w), Inches(h),
                                poster_frame_image=str(poster), mime_type="video/mp4")
    outline(mv)
    return w, h


def line(slide, x1, y1, x2, y2, rgb=LINE_GREY, width=0.75):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb
    c.line.width = Pt(width)
    return c


def thumb(slide, path, x, y, w, h, label=None, size=12):
    """Reference figure fitted and centred in the box (x, y, w, h) [in], thin frame, short label below."""
    iw, ih = size_of(path)
    k = min(w / iw, h / ih)
    pw, ph = iw * k, ih * k
    outline(slide.shapes.add_picture(str(path), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2),
                                     Inches(pw), Inches(ph)))
    if label:
        text(slide, x - 0.1, y + h + 0.02, w + 0.2, 0.3, [[(label, size, {"color": DARK})]], align=PP_ALIGN.CENTER)


def box(slide, x, y, w, h, label="", size=13, dashed=False, color_=DARK, italic=False):
    """Rectangle with a thin grey border, no fill, centred label."""
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.background()
    outline(s, LINE_GREY, 1.0)
    if dashed:
        s.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    s.shadow.inherit = False
    tf = s.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for side in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, side, Inches(0.04))
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    add_runs(p, [(label, size, {"color": color_, "italic": italic})])
    return s


def placeholder(slide, x, y, w, h, label=None, size=12):
    """Figure still to be produced: dashed box 'to do' in the place of a thumbnail."""
    box(slide, x, y, w, h, "to do", 13, dashed=True, color_=GREY, italic=True)
    if label:
        text(slide, x - 0.1, y + h + 0.02, w + 0.2, 0.3, [[(label, size, {"color": DARK})]], align=PP_ALIGN.CENTER)


def figure_grid(slide, x, y, w, items, cols, cell_h, gap=0.2, row_gap=0.45, size=12):
    """items: (label, path or None for 'to do'); thumbnails of height cell_h in a grid of `cols` columns."""
    cw = (w - gap * (cols - 1)) / cols
    for k, (label, path) in enumerate(items):
        r, c = divmod(k, cols)
        cx, cy = x + c * (cw + gap), y + r * (cell_h + row_gap)
        if path:
            thumb(slide, path, cx, cy, cw, cell_h, label, size)
        else:
            placeholder(slide, cx, cy, cw, cell_h, label, size)


def cell_border(cell, top=None, bottom=None):
    """Plain table look, no vertical lines; top / bottom = (width pt, RGBColor) or None (no line)."""
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        old = tcPr.find(qn(tag))
        if old is not None:
            tcPr.remove(old)
    for i, (tag, spec) in enumerate((("a:lnL", None), ("a:lnR", None), ("a:lnT", top), ("a:lnB", bottom))):
        ln = etree.Element(qn(tag), w=str(Pt(spec[0]) if spec else 0), cap="flat", cmpd="sng", algn="ctr")
        if spec:
            fill = etree.SubElement(ln, qn("a:solidFill"))
            etree.SubElement(fill, qn("a:srgbClr"), val=str(spec[1]))
        else:
            etree.SubElement(ln, qn("a:noFill"))
        tcPr.insert(i, ln)


def table(slide, x, y, widths, rows, size=12, row_h=0.36, groups=(), merge_first=False):
    """rows[0] = header (bold). groups: first row of each group (thin grey line above it);
    merge_first: merge the first column over each group. Both cells of an edge get the same line
    (otherwise PowerPoint may keep the 'no line' of one of them)."""
    n, m = len(rows), len(widths)
    gf = slide.shapes.add_table(n, m, Inches(x), Inches(y), Inches(sum(widths)), Inches(row_h * n))
    tbl = gf.table
    tbl._tbl.tblPr.find(qn("a:tableStyleId")).text = NO_STYLE_TABLE
    tbl.first_row = tbl.horz_banding = False
    for j, w in enumerate(widths):
        tbl.columns[j].width = Inches(w)
    for i in range(n):
        tbl.rows[i].height = Inches(row_h)
    starts = sorted(set(groups) | {1})

    def edge(i):                                     # line between rows i - 1 and i (i = 0 .. n)
        return (1.0, DARK) if i in (0, 1, n) else ((0.75, LINE_GREY) if i in starts else None)

    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = tbl.cell(i, j)
            c.fill.background()
            c.margin_left = c.margin_right = Inches(0.06)
            c.margin_top = c.margin_bottom = Inches(0.03)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            add_runs(c.text_frame.paragraphs[0], [(val, size, {"bold": i == 0})])
            c.text_frame.word_wrap = True
            cell_border(c, edge(i), edge(i + 1))
    if merge_first:
        bounds = starts + [n]
        for a, b in zip(bounds[:-1], bounds[1:]):
            if b - a > 1:
                tbl.cell(a, 0).merge(tbl.cell(b - 1, 0))
                tbl.cell(a, 0).vertical_anchor = MSO_ANCHOR.TOP
                for i in range(a, b):                # the merged cell spans the whole group
                    cell_border(tbl.cell(i, 0), edge(a), edge(b))
    return gf


def cover(prs, heading, sub):
    """Title slide of the 24/11 deck."""
    s = prs.slides.add_slide(BLANK)
    text(s, 1.0, 2.85, 11.33, 1.3, [[(heading, 20, {"bold": True, "font": COVER_FONT})],
                                    [(sub, 24, {"bold": True, "font": COVER_FONT, "color": RED})]],
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.BOTTOM, space_after=6)
    text(s, 1.0, 4.82, 11.33, 0.37, [[(AUTHOR, 16, {"font": COVER_FONT, "color": AUTHOR_BLUE})]],
         align=PP_ALIGN.CENTER)
    text(s, 1.0, 5.1, 11.33, 0.37, [[(DATE, 16, {"font": COVER_FONT})]], align=PP_ALIGN.CENTER)


# ---- recap of the last three months ------------------------------------------------------------
def slide_title(prs):
    cover(prs, "Single-Source 3D Optical Wireless Positioning", "Recap and next steps")


def slide_overview(prs):
    s = prs.slides.add_slide(BLANK)
    title(s, "OVERVIEW", "Visiting PhD at the LiFi R&D Centre, Cambridge")
    pw, _ = picture(s, A / "cambridge.jpg", M, 0.75, h=6.5)
    x0 = M + pw + 0.45
    text(s, x0, 0.8, SW - M - x0, 0.4, [[("September to November 2026, host: Dr Iman Tavakkolnia", 15, {"color": GREY})]])
    months = (("September", ["Research plan with Iman (02/09)",
                             "Receiver-diversity simulations: bounds and coverage",
                             "Meeting with Steve Hranilovic (17/09)"]),
              ("October", ["Testbed: gantry, rotation stage and four LEDs",
                           "Databases D1–D3 and live demo (13–16/10)",
                           "IEEE TCOM paper published"]),
              ("November", ["UVSQ follow-up meeting (03/11)",
                            "IEEE TIM manuscript; ISAC measurements with Rizwana",
                            "Final meeting with Iman (24/11)"]),
              ("December", ["OPTI-6G final event, Brunel University London (01/12)",
                            "D4.3 sections; reviews for IEEE ICC 2027 (ISAC track)"]))
    y, step = 1.45, 1.42
    for name, items in months:
        line(s, x0, y, SW - M, y)
        text(s, x0, y + 0.1, 1.7, 0.4, [[(name, 16, {"bold": True})]])
        text(s, x0 + 1.8, y + 0.1, SW - M - x0 - 1.8, step - 0.15, [[(t, 15)] for t in items],
             space_after=3, bullets=range(len(items)))
        y += step


def slide_events(prs):
    s = prs.slides.add_slide(BLANK)
    title(s, "EVENTS", "Symposium and talks attended")
    tiles = [A / "titan.jpg", A / "jian_song.jpg", A / "steve.jpg", A / "msr_photo.jpg", A / "msr_video_poster.png"]
    gap, label_h = 0.14, 1.35
    aspects = [w / h for w, h in map(size_of, tiles)]
    h = (SW - 2 * M - gap * (len(tiles) - 1)) / sum(aspects)
    y = 0.75 + (7.3 - 0.75 - h - 0.12 - label_h) / 2          # block centred below the title
    xs, x = [], M
    for path, a in zip(tiles[:-1], aspects):
        picture(s, path, x, y, h=h, framed=True)
        xs.append((x, a * h))
        x += a * h + gap
    movie(s, P / "MicrosoftResearch.mp4", tiles[-1], x, y, h)
    xs.append((x, aspects[-1] * h))
    labels = ((0, 1, "TITAN Symposium", "EPSRC telecoms hub led by the University of Cambridge", None),
              (1, 1, "Prof. Jian Song", "Tsinghua University",
               "Heterogeneous VLC-RF Networks for the Internet of Vehicles"),
              (2, 1, "Prof. Steve Hranilovic", "McMaster University, Canada",
               "A Canadian Perspective on Optical Wireless Communications Research"),
              (3, 2, "Dr Francesca Parmigiani", "Microsoft Research Cambridge", "Analog Optical Computing for AI"))
    for i, span, name, org, talk in labels:
        lx = xs[i][0]
        lw = xs[i + span - 1][0] + xs[i + span - 1][1] - lx
        paras = [[(name, 15, {"bold": True})], [(org, 14)]]
        if talk:
            paras.append([(talk, 14, {"italic": True, "color": DARK})])
        text(s, lx, y + h + 0.12, lw, label_h, paras, space_after=2)


def slide_hackathon(prs):
    s = prs.slides.add_slide(BLANK)
    title(s, "HACKATHON", "2026 UK EduX Hackathon")
    pw, _ = picture(s, A / "hackathon.jpg", M, 0.75, h=6.5)
    x0 = M + pw + 0.8
    picture(s, A / "edu_logo.png", x0, 1.35, w=3.2)
    text(s, x0, 3.3, SW - M - x0, 3.0, [
        [("Winners of Challenge 1", 22, {"bold": True})],
        [("Team “The San Marcos Rangers”", 18)],
        [(" ", 10)],
        [("Organised by InCubed and the Cambridge University EdTech Society", 16)],
        [("Faculty of Education, University of Cambridge", 16)],
    ], space_after=6)


def slide_cambridge_work(prs):
    s = prs.slides.add_slide(BLANK)
    title(s, "SCIENTIFIC WORK", "LiFi R&D Centre, University of Cambridge")
    vw, _ = movie(s, P / "setup.mp4", A / "setup_poster.png", M, 0.75, 6.5)
    x1, w1 = M + vw + 0.3, 4.3
    _, ch = picture(s, A / "paper_cdf.png", x1, 0.85, w=w1)
    picture(s, A / "digital_twin_poster.png", x1, 0.85 + ch + 0.35, w=w1, framed=True)
    x2 = x1 + w1 + 0.35
    items = (("IEEE TIM manuscript: ", "3-D position with one LED and one reorientable PD; mean error 3.7 cm "
                                       "(grid) and 4.1 cm (live test), no training data"),
             ("Databases D1–D3: ", "21,786 records, to be published on Zenodo"),
             ("Software: ", "acquisition tool (GitHub) and web digital twin of the testbed"),
             ("ISAC with Rizwana: ", "positioning pilot and OFDM data on one waveform"))
    text(s, x2, 0.85, SW - M - x2, 6.2, [[(k, 15, {"bold": True}), (v, 15)] for k, v in items],
         space_after=12, bullets=range(len(items)))


def slide_opti6g(prs):
    s = prs.slides.add_slide(BLANK)
    title(s, "OPTI-6G", "Final event, Brunel University London, 01/12/2026")
    h, gap = 4.85, 0.25
    photos = (A / "brunel_setup.jpg", A / "brunel_baby.jpg")
    ws = [h * iw / ih for iw, ih in map(size_of, photos)]
    x0 = x = (SW - sum(ws) - gap) / 2
    for path, w in zip(photos, ws):
        picture(s, path, x, 0.8, h=h)
        x += w + gap
    text(s, x0, 0.8 + h + 0.25, sum(ws) + gap, 1.6, [
        [("Technical part of the beam-steering positioning method, presented with Bastien", 16)],
        [("3D campaign at LISV: 774 positions in the 2 m × 2 m zone, 8 heights, vertical and tilted PD", 16)],
        [("No training: median error 3.4 cm, P90 6.3 cm; with the ML correction: P90 1.8 cm", 16)],
    ], space_after=4, bullets=range(3))


def slide_thanks(prs):
    s = prs.slides.add_slide(BLANK)
    text(s, 1.0, 2.9, 11.33, 1.2, [[("Thank you for the opportunity", 40, {"bold": True, "font": COVER_FONT})]],
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


# ---- current work ------------------------------------------------------------------------------
def slide_current(prs):
    """Text as edited by the user (09/12 00:17), with one reference figure per pending line."""
    s = prs.slides.add_slide(BLANK)
    title(s, "CURRENT WORK", "Main pending lines")
    groups = (("Papers and data", ["PhD manuscript",
                                   "IEEE TIM manuscript (Cambridge)",
                                   "“Broadcast method” and 3D experiment: one or two papers (next slides)",
                                   "Databases D1–D3 on Zenodo"]),
              ("Follow-ups of the Cambridge visit", ["ISAC with a single LED (with Rizwana)",
                                                     "PCB receiver for robots and drones (ProrokLab)",
                                                     "VCSEL-based positioning (with Hossein)"]))
    paras, bul = [], []
    for g, (name, items) in enumerate(groups):
        if g:
            paras.append([(" ", 16)])
        paras.append([(name, 18, {"bold": True})])
        for t in items:
            bul.append(len(paras))
            paras.append([(t, 16)])
    text(s, M + 0.05, 0.85, 7.55, 4.2, paras, space_after=5, bullets=bul)
    x0 = 8.45
    line(s, x0 - 0.3, 0.95, x0 - 0.3, 6.7)
    figure_grid(s, x0, 0.95, SW - M - x0, (("TIM manuscript", A / "fig_tim_testbed.jpg"),
                                         ("3D campaign", A / "fig_exp3_map.png"),
                                         ("Database D1", A / "fig_d1.png"),
                                         ("ISAC", A / "fig_isac.png"),
                                         ("PCB receiver", A / "fig_drone.jpg"),
                                         ("VCSEL", A / "fig_vcsel.png")),
                cols=2, cell_h=1.5, gap=0.3, row_gap=0.62)


# ---- decision on the broadcast / 3D-experiment paper(s) -----------------------------------------
def slide_contributions(prs):
    """One line per contribution (user edits of 09/12 00:17 kept: T4 without numbers, E4 done, highlighted
    'contributions'); one reference figure per source, aligned with its rows."""
    s = prs.slides.add_slide(BLANK)
    title(s, "PAPERS", "Broadcast method and 3D experiment: ",
          extra=[("contributions", 24, {"bold": True, "highlight": "FFFF00", "font": TITLE_FONT})])
    D = "●"
    rows = [["Source", "", "Contribution", "Status", "A", "B"],
            ["Broadcast draft\n(simulation)", "T1", "Broadcast operation: one sweep for any number of UEs",
             "done", D, "P1"],
            ["", "T2", "Distance from the K powers and the UE orientation", "done", D, "P1"],
            ["", "T3", "Broadcast PEB: 1.3–1.5 × the cooperative PEB", "done", D, "P1"],
            ["", "T4", "Simulation: NLS on the bound; trends vs K, tilt, SNR", "done", D, "P1"],
            ["3D campaign\n(LISV, 2026)", "E1", "1,036 positions, 8 heights, vertical + 3 tilted PD", "done", D,
             "P1, P2"],
            ["", "E2", "No training: direction 1.1°, median 3.4 cm, P90 6.3 cm", "done", D, "P1"],
            ["", "E3", "Accuracy vs number of reorientations K", "to do", D, "P1"],
            ["", "E4", "Receiver tilt: direction unchanged, P90 6.3 → 6.9 cm", "done", D, "P2"],
            ["", "E5", "Lambertian vs measured LED pattern", "partly", D, "P2"],
            ["", "E6", "ML correction: P90 1.8 cm (Extra-Trees), 2.2 cm (MLP)", "done", "?", "?"],
            ["Globecom 2026\n(rejected)", "G", "First 3D validation: 300 positions, GLS vs WLS", "text reusable",
             D, "P2"]]
    y0, rh, rh_g = 0.8, 0.42, 1.15                      # top, row height, height of the Globecom row [in]
    widths = [1.6, 0.45, 5.2, 0.95, 0.45, 0.75]
    gf = table(s, M, y0, widths, rows, size=13, row_h=rh, groups=(1, 5, 11), merge_first=True)
    gf.table.rows[11].height = Inches(rh_g)
    xi = M + sum(widths) + 0.3
    y = y0 + rh
    for path, h in ((A / "fig_bcast_users.png", 4 * rh), (A / "fig_exp3_map.png", 6 * rh),
                    (A / "fig_globecom_cdf.png", rh_g)):
        thumb(s, path, xi, y + 0.07, SW - M - xi, h - 0.14)
        y += h
    text(s, M, y + 0.15, SW - 2 * M, 0.4, [[("A: one journal paper.  B: Paper 1 (journal) and Paper 2 "
                                             "(conference or journal).", 13, {"color": GREY})]])


def outline_block(s, x, y, w, head, draft, sections, size=15, h=4.0):
    """head (bold), draft title (italic), numbered sections (number, text, contribution tags in grey)."""
    paras = [[(head, size + 2, {"bold": True})], [(draft, size - 1, {"italic": True, "color": DARK})], [(" ", 6)]]
    first = len(paras)
    for num, t, tags in sections:
        runs = [(f"{num}\t{t}", size)]
        if tags:
            runs.append(("  " + tags, size - 2, {"color": GREY}))
        paras.append(runs)
    text(s, x, y, w, h, paras, space_after=4, hanging=range(first, first + len(sections)))


def slide_scenario_a(prs):
    s = prs.slides.add_slide(BLANK)
    title(s, "SCENARIO A", "One journal paper")
    wl = 5.7
    outline_block(s, M + 0.05, 0.85, wl, "Outline (draft)",
                  "Broadcast 3-D Optical Wireless Positioning With a Single Beam-Steered LED: "
                  "Error Bound and Experimental Validation",
                  (("I", "Introduction", ""),
                   ("II", "System model and broadcast operation", "T1, T2"),
                   ("III", "Broadcast PEB vs cooperative PEB", "T3, T4"),
                   ("IV", "Test bench and 3D campaign", "E1"),
                   ("V", "Accuracy: GLS, WLS, NLS vs bound", "E2"),
                   ("VI", "Number of reorientations K", "E3"),
                   ("VII", "Receiver tilt", "E4"),
                   ("VIII", "Lambertian vs real LED pattern", "E5, G"),
                   ("IX", "Conclusion", "")), size=15, h=5.0)
    text(s, M + 0.05, 6.2, wl, 0.8, [[("Journal, about 14 pages: IEEE IoT Journal, JLT or IEEE TWC", 13,
                                       {"color": GREY})],
                                     [("ML correction (E6) to place", 13, {"color": GREY})]], space_after=2)
    x0 = M + wl + 0.65
    line(s, x0 - 0.3, 0.95, x0 - 0.3, 6.7)
    figure_grid(s, x0, 1.15, SW - M - x0, (("III  Bound vs K", A / "fig_bcast_peb_k.png"),
                                         ("IV  Test bench", A / "fig_testbed_lisv.jpg"),
                                         ("V  Accuracy", A / "fig_exp3_map.png"),
                                         ("VI  Accuracy vs K", None),
                                         ("VII  Receiver tilt", A / "fig_exp3_tilt.png"),
                                         ("VIII  LED pattern", A / "fig_led_pattern.png")),
                cols=3, cell_h=1.95, gap=0.2, row_gap=0.65)


def slide_scenario_b(prs):
    s = prs.slides.add_slide(BLANK)
    title(s, "SCENARIO B", "Two papers")
    w = (SW - 2 * M - 0.6) / 2
    papers = ((M + 0.05, "Paper 1: journal, about 10–12 pages",
               "Broadcast 3-D Optical Wireless Positioning With a Single Beam-Steered LED",
               (("I", "Introduction", ""),
                ("II", "System model and broadcast operation", "T1, T2"),
                ("III", "Broadcast PEB vs cooperative PEB", "T3"),
                ("IV", "Simulation: estimators vs bound, three UEs", "T4"),
                ("V", "Test bench and 3D campaign (vertical PD)", "E1"),
                ("VI", "Accuracy vs number of reorientations K", "E2, E3"),
                ("VII", "Conclusion", "")),
               (("III  Bound vs K", A / "fig_bcast_peb_k.png"),
                ("IV  Three UEs", A / "fig_bcast_users.png"),
                ("V–VI  3D campaign", A / "fig_exp3_map.png")),
               "Candidate journals: IEEE IoT Journal, JLT, IEEE TWC"),
              (M + w + 0.6, "Paper 2: conference (6 pages) or journal",
               "Receiver Tilt and Non-Lambertian Emission in Beam-Steered Optical Wireless Positioning",
               (("I", "Introduction", ""),
                ("II", "Model and estimators (short; Paper 1, TCOM)", ""),
                ("III", "Tilted-PD fixes and measured LED pattern", "E1"),
                ("IV", "Receiver tilt", "E4"),
                ("V", "Lambertian vs measured LED pattern", "E5, G"),
                ("VI", "Conclusion", "")),
               (("IV  Receiver tilt", A / "fig_exp3_tilt.png"),
                ("V  LED pattern", A / "fig_led_pattern.png"),
                ("G  Globecom 2026", A / "fig_globecom_offaxis.png")),
               "Candidate venues: Globecom 2027 (deadline expected early May), EuCNC 2027 (mid-January), "
               "or IEEE Photonics Journal"))
    for x, head, draft, sections, figs, venue in papers:
        outline_block(s, x, 0.85, w, head, draft, sections, size=14, h=3.4)
        figure_grid(s, x, 4.25, w, figs, cols=3, cell_h=1.45, gap=0.15)
        text(s, x, 6.2, w, 0.7, [[(venue, 13, {"color": GREY})]])
    line(s, M + w + 0.3, 0.95, M + w + 0.3, 6.7)


def slide_decision(prs):
    """Diagram of the two scenarios (replaces the 'Journal' and 'Length, focus' rows), short comparison table,
    the two open questions kept by the user (09/12 00:17; no proposal line)."""
    s = prs.slides.add_slide(BLANK)
    title(s, "DECISION", "Comparison and open questions")
    blocks = (("Method and bound", "T1–T4"), ("3D campaign", "E1, E2"), ("Accuracy vs K", "E3"),
              ("Receiver tilt", "E4"), ("LED pattern", "E5, G"))
    x0, bw, bg, bh = 1.2, 2.05, 0.32, 0.62          # first block x, block width, gap, block height [in]
    xs = [x0 + i * (bw + bg) for i in range(len(blocks))]

    def scenario(y, letter, frames):
        text(s, M, y + 0.3, 0.6, 0.5, [[(letter, 22, {"bold": True})]])
        for i0, i1, head in frames:                  # frame around the blocks i0 .. i1
            fx = xs[i0] - 0.1
            fw = xs[i1] + bw + 0.1 - fx
            box(s, fx, y, fw, 1.1)
            text(s, fx + 0.03, y + 0.02, fw, 0.3, [[(head, 13, {"color": GREY})]])
            for i in range(i0, i1 + 1):
                b = box(s, xs[i], y + 0.38, bw, bh, blocks[i][0], 14)
                p = b.text_frame.add_paragraph()
                p.alignment = PP_ALIGN.CENTER
                add_runs(p, [(blocks[i][1], 11, {"color": GREY})])

    scenario(0.8, "A", ((0, 4, "One journal paper, about 14 pages"),))
    scenario(2.05, "B", ((0, 2, "Paper 1: journal, about 10–12 pages"), (3, 4, "Paper 2: conference or journal")))
    rows = [["", "Scenario A", "Scenario B"],
            ["Conferences", "None from this work", "Paper 2: Globecom 2027 or EuCNC 2027"],
            ["First submission", "After the K, tilt and pattern studies",
             "Paper 1 after the K study; Paper 2 reuses the Globecom text"],
            ["Main risk", "Dense paper, longer review",
             "Paper 1 reviewers may ask for tilt and pattern; same dataset in both papers"]]
    table(s, M, 3.45, [2.1, 5.2, 5.2], rows, size=13, row_h=0.42)
    qs = ("Receiver tilt in Paper 1? The broadcast distance uses the UE orientation",
          "ML correction (P90 1.8 cm): Paper 1, Paper 2, or its own conference paper?")
    text(s, M + 0.05, 5.55, SW - 2 * M, 1.4,
         [[("Open questions", 17, {"bold": True})]] + [[(f"{i}\t{q}", 16)] for i, q in enumerate(qs, 1)],
         space_after=5, hanging=range(1, 1 + len(qs)), hang=0.35)


def main():
    global BLANK
    prs = Presentation(str(TEMPLATE))
    ids = prs.slides._sldIdLst
    for sid in list(ids):
        prs.part.drop_rel(sid.rId)
        ids.remove(sid)
    BLANK = next(l for l in prs.slide_layouts if l.name == "Blank")
    for make in (slide_title, slide_overview, slide_events, slide_hackathon, slide_cambridge_work, slide_opti6g,
                 slide_thanks, slide_current, slide_contributions, slide_scenario_a, slide_scenario_b,
                 slide_decision):
        make(prs)
    prs.core_properties.title = "Follow-up meeting 09/12/2026 - Recap and next steps"
    prs.save(str(OUTPUT))
    print(f"{OUTPUT.name} ({OUTPUT.stat().st_size / 1e6:.1f} MB, {len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
