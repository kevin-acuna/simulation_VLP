"""Two summary slides (white background) of Kevin's PhD results, for L. Chassagne to merge into a laboratory
deck, in French and in English (one .pptx per language, texts in CONTENT).
Run from this folder after make_figures.py and make_3d_figures.m:  py -3.14 build_slides.py
Results-oriented (user, 2026-12-08): photo | 3D error map | CDF, two one-line bullets, no footer, no reference
line, no speaker notes.
Slide 1: beam-steered single LED + single PD, UVSQ-LISV 3D campaign, ML correction (OPTI-6G).
Slide 2: dual architecture (fixed LED, reorientable PD) validated at the LiFi R&D Centre, Cambridge.
Numbers: OPTI-6G/Final_Event/results (zone-only, as in the Final Event deck and D4.3) and the TIM manuscript
(CAMBRIDGE/manuscript/figures/paper_numbers.json); they are printed by make_figures.py / make_3d_figures.m.
"""
import re
from pathlib import Path

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

# ---- hyperparameters ---------------------------------------------------------------------------------
HERE = Path(__file__).resolve().parent
A = HERE / "assets"
SW, SH = 13.333, 7.5                     # 16:9
M = 0.45                                 # side margin
Y0, Y1 = 1.5, 7.05                       # content top / bottom
PW = 2.75                                # photo width (photo crops have aspect 0.5 -> height 5.5)
MAP_W = 5.05                             # 3D error map width
CDF_W = 4.1                              # = make_figures.FIG_W_IN (inserted at 100 %)
GAP = 0.25
FONT = "Arial"
NAVY = RGBColor(0x1F, 0x38, 0x64)
DARK = RGBColor(0x26, 0x26, 0x26)
GREY = RGBColor(0x59, 0x59, 0x59)
LIGHT = RGBColor(0xBF, 0xBF, 0xBF)
LABEL_RED = RGBColor(0xC0, 0x00, 0x00)
BODY_PT, LABEL_PT = 15, 10
# ------------------------------------------------------------------------------------------------------

MAP_X = M + PW + GAP
CDF_X = SW - M - CDF_W
NBSP = "\u00a0"
TOKEN = re.compile(r"(\*\*.+?\*\*)")


LANG = "fr"                              # language being built (set by main)


def typo(s):
    """Non-breaking spaces inside numbers with units / K = n / P90 n; French: also before : ; % ? ! »."""
    if LANG == "fr":
        s = re.sub(r" ([:;%?!»])", NBSP + r"\1", s)
        s = s.replace("« ", "«" + NBSP)
    s = re.sub(r"(\d) (cm|m|ms|mm|°)\b", r"\1" + NBSP + r"\2", s)
    s = re.sub(r"(\d) (cm|m)(?=[\s,.;)])", r"\1" + NBSP + r"\2", s)
    s = re.sub(r"\b(K|P90) = ", r"\1" + NBSP + "=" + NBSP, s)
    s = re.sub(r"\bP90 (?=\d)", "P90" + NBSP, s)
    s = s.replace("≤ ", "≤" + NBSP).replace("≈ ", "≈" + NBSP).replace(" × ", NBSP + "×" + NBSP)
    s = s.replace("OPTI-6G", "OPTI\u20116G")             # non-breaking hyphen
    return s


def runs(p, text, size, color=DARK, bold=False):
    """Add runs; **...** = bold navy."""
    for tok in TOKEN.split(typo(text)):
        if not tok:
            continue
        r = p.add_run()
        strong = tok.startswith("**") and tok.endswith("**")
        r.text = tok[2:-2] if strong else tok
        f = r.font
        f.name, f.size = FONT, Pt(size)
        f.bold = bold or strong
        f.color.rgb = NAVY if strong else color
        r.font._rPr.set("lang", CONTENT[LANG]["locale"])


def bullet(p, indent=0.25):
    ppr = p._p.get_or_add_pPr()
    ppr.set("marL", str(Inches(indent)))
    ppr.set("indent", str(-Inches(indent)))
    clr = etree.SubElement(ppr, qn("a:buClr"))
    etree.SubElement(clr, qn("a:srgbClr")).set("val", str(NAVY))
    etree.SubElement(ppr, qn("a:buFont")).set("typeface", FONT)
    etree.SubElement(ppr, qn("a:buChar")).set("char", "•")


def textbox(slide, x, y, w, h, paras, size, color=DARK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
            space_after=0, bullets=False, bold=False):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.03)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    for i, txt in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        if bullets:
            bullet(p)
        runs(p, txt, size, color, bold)
    return tb


def line(slide, x1, y1, x2, y2, color, width_pt, dot_end=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(width_pt)
    if dot_end:
        ln = c.line._get_or_add_ln()
        etree.SubElement(ln, qn("a:tailEnd")).attrib.update({"type": "oval", "w": "med", "len": "med"})
    return c


def picture(slide, path, x, y, w):
    """Picture of width w (inches); returns its height (inches)."""
    iw, ih = Image.open(path).size
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w))
    return w*ih/iw


def photo_with_labels(slide, path, labels):
    """Photo in the left column; labels = (text, box x, box y, box w, box h, target px x, target px y),
    box position in inches relative to the photo, target in pixels of the photo."""
    ph = picture(slide, path, M, Y0, PW)
    iw, ih = Image.open(path).size
    for txt, bx, by, bw, bh, tx, ty in labels:
        x, y = M + bx, Y0 + by
        px, py = M + tx*PW/iw, Y0 + ty*ph/ih
        # the line starts on the box edge facing the target
        sx = min(max(px, x), x + bw)
        sy = y + bh if py > y + bh else (y if py < y else y + bh/2)
        if y <= py <= y + bh:
            sx = x + bw if px > x + bw else x
        line(slide, sx, sy, px, py, LABEL_RED, 1.25, dot_end=True)
        box = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(bw), Inches(bh))
        box.fill.solid()
        box.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        box.line.color.rgb = LABEL_RED
        box.line.width = Pt(1)
        box.shadow.inherit = False
        tf = box.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = Inches(0.04)
        tf.margin_top = tf.margin_bottom = Inches(0.02)
        for i, t in enumerate(txt.split("\n")):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.CENTER
            runs(p, t, LABEL_PT)


def common(slide, title, subtitle, map3d, cdf, bullets):
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    textbox(slide, M, 0.32, SW - 2*M, 0.5, [title], 24, NAVY, anchor=MSO_ANCHOR.BOTTOM, bold=True)
    textbox(slide, M, 0.84, SW - 2*M, 0.34, [subtitle], 14, GREY)
    line(slide, M, 1.27, SW - M, 1.27, LIGHT, 0.75)
    h_map = picture(slide, map3d, MAP_X, Y0, MAP_W)
    h_cdf = picture(slide, cdf, CDF_X, Y0, CDF_W)
    y = Y0 + max(h_map, h_cdf) + 0.2
    textbox(slide, MAP_X, y, SW - M - MAP_X, Y1 - y, bullets, BODY_PT, bullets=True, space_after=6,
            anchor=MSO_ANCHOR.MIDDLE)


# photo labels: (text, box x, box y, box w, box h) in inches relative to the photo; targets in photo pixels
LISV_TARGETS = [(680, 345), (622, 1300)]
CAM_TARGETS = [(380, 145), (425, 1115), (860, 1335)]
CONTENT = {
    "fr": {
        "locale": "fr-FR",
        "file": "2026-12-08 Kevin Acuna-Condori - Principaux resultats.pptx",
        "doc_title": "Principaux résultats de thèse - K. Acuna-Condori",
        "lisv_labels": [("LED IR orientable\n(cardan 2 axes)", 0.12, 1.75, 1.45, 0.42),
                        ("Photodiode\nsur bras UR5", 0.12, 3.05, 1.2, 0.42)],
        "lisv_title": "Localisation 3D avec une seule LED orientable et une seule photodiode",
        "lisv_subtitle": "Validation expérimentale sur le banc 3D de l'UVSQ-LISV (projet OPTI-6G)",
        "lisv_bullets": ["Une LED orientable, une photodiode, aucun apprentissage : erreur médiane **3,4 cm**",
                         "Avec correction ML : **P90 1,8 cm**"],
        "cam_labels": [("LED (plafond, 3 m)", 1.25, 0.75, 1.35, 0.27),
                       ("Photodiode +\nplatine de rotation", 0.08, 2.3, 1.45, 0.42),
                       ("Portique cartésien", 1.35, 3.2, 1.3, 0.27)],
        "cam_title": "Configuration duale : LED fixe au plafond, photodiode réorientable",
        "cam_subtitle": "Séjour de recherche au LiFi R&D Centre, Université de Cambridge (sept.–nov. 2026)",
        "cam_bullets": ["LED fixe à 3 m, photodiode réorientée, aucun apprentissage : **3,7 cm** de moyenne",
                        "**4,1 cm** en direct ; calibration avec 9 mesures, 10 ms par orientation"],
    },
    "en": {
        "locale": "en-GB",
        "file": "2026-12-08 Kevin Acuna-Condori - Main results.pptx",
        "doc_title": "Main PhD results - K. Acuna-Condori",
        "lisv_labels": [("Steerable IR LED\n(2-axis gimbal)", 0.12, 1.75, 1.45, 0.42),
                        ("Photodiode on\nUR5 robot arm", 0.12, 3.05, 1.3, 0.42)],
        "lisv_title": "3D Positioning With a Single Steerable LED and a Single Photodiode",
        "lisv_subtitle": "Experimental validation on the UVSQ-LISV 3D testbed (OPTI-6G project)",
        "lisv_bullets": ["One steerable LED, one photodiode, no training: median error **3.4 cm**",
                         "With ML correction: **P90 1.8 cm**"],
        "cam_labels": [("LED (ceiling, 3 m)", 1.25, 0.75, 1.35, 0.27),
                       ("Photodiode +\nrotation stage", 0.08, 2.3, 1.3, 0.42),
                       ("Cartesian gantry", 1.35, 3.2, 1.25, 0.27)],
        "cam_title": "Dual Configuration: Fixed Ceiling LED, Reorientable Photodiode",
        "cam_subtitle": "Research visit at the LiFi R&D Centre, University of Cambridge (Sep.–Nov. 2026)",
        "cam_bullets": ["Fixed LED at 3 m, reoriented photodiode, no training: **3.7 cm** mean error",
                        "**4.1 cm** in live operation; calibration with 9 measurements, 10 ms per orientation"],
    },
}


def slide_lisv(prs, c, lang):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    photo_with_labels(s, A / "photo_lisv.jpg", [lab + tgt for lab, tgt in zip(c["lisv_labels"], LISV_TARGETS)])
    common(s, c["lisv_title"], c["lisv_subtitle"], A / f"map3d_lisv_{lang}.png", A / f"cdf_lisv_{lang}.png",
           c["lisv_bullets"])


def slide_cambridge(prs, c, lang):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    photo_with_labels(s, A / "photo_cambridge.jpg", [lab + tgt for lab, tgt in zip(c["cam_labels"], CAM_TARGETS)])
    common(s, c["cam_title"], c["cam_subtitle"], A / f"map3d_cambridge_{lang}.png", A / f"cdf_cambridge_{lang}.png",
           c["cam_bullets"])


def main():
    global LANG
    for LANG, c in CONTENT.items():
        prs = Presentation()
        prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)    # standard 16:9 (13.333 x 7.5 in)
        slide_lisv(prs, c, LANG)
        slide_cambridge(prs, c, LANG)
        cp = prs.core_properties
        cp.author = cp.last_modified_by = "Kevin Acuna-Condori"
        cp.title = c["doc_title"]
        cp.language = c["locale"]
        prs.save(HERE / c["file"])
        print(HERE / c["file"])


if __name__ == "__main__":
    main()
