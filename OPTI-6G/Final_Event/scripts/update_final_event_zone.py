"""Second update of the OPTI-6G Final Event deck (user request 2026-11-28): the 3D results are shown ONLY in the
2 m x 2 m target zone (|x|, |y| <= 1 m), and one new slide after "Error Analysis" shows what happens outside it.

Kevin's slides: 3D Measurement Campaign, 3D Localisation Results, ML Correction, Error Analysis (zone figures from
make_exp3_figures(true) and make_ml_figure with ml_positioning.py ZONE_ONLY = True) + new slide "Outside the
Coverage Area" (copy of the Error Analysis slide with the full-campaign figures). Bastien's slides (Accuracy and
Coverage, Additional Latency, Summary of the KPI Assessment, Main Achievements) only get the new numbers, inside the
existing runs. Run once, on the deck produced by update_final_event_deck.py (back it up first).
Run from this folder: py -3.14 update_final_event_zone.py
"""
import copy
import re
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Inches

# ---- hyperparameters --------------------------------------------------------------------------
HERE = Path(__file__).resolve().parent
EVENT = HERE.parent
DECK = EVENT.parent / "OPTI-6G_Final_Event_UVSQ.pptx"
FIG, RES = EVENT / "figures", EVENT / "results"
NEW_TITLE = "Outside the Coverage Area"
ARROW_TIP_Y = 2.245            # top edge of the zone square in the zone top view on the slide [in] (probe image)
NOTES = "NOTES"
# ------------------------------------------------------------------------------------------------


def ml_numbers():
    m = {}
    for line in (RES / "ml_metrics.txt").read_text(encoding="utf-8").splitlines():
        r = re.match(r"(\S+)\s+zone (vertical|tilt)\s+n=\s*\d+\s+median\s+([\d.]+)\s+P90\s+([\d.]+)", line)
        if r:
            m[(r[1], r[2])] = (float(r[3]), float(r[4]))
    loso = {}
    for line in (RES / "ml_split_check.txt").read_text(encoding="utf-8").splitlines():
        r = re.match(r"hybrid (ET|NN)\s+leave-one-session-out\s+zone vertical med\s+[\d.]+ P90\s+([\d.]+)", line)
        if r:
            loso[r[1]] = float(r[2])
    lat = dict(re.findall(r"(ExtraTrees|NeuralNet): median ([\d.]+) ms", (RES / "ml_latency.txt").read_text()))
    f = lambda v: f"{v:.1f}"
    return {
        "ETv": f(m[("hybrid_ET", "vertical")][1]), "ETv_med": f(m[("hybrid_ET", "vertical")][0]),
        "NNv": f(m[("hybrid_NN", "vertical")][1]), "NNv_med": f(m[("hybrid_NN", "vertical")][0]),
        "ETt": f(m[("hybrid_ET", "tilt")][1]), "NNt": f(m[("hybrid_NN", "tilt")][1]),
        "NLSv": f(m[("NLS", "vertical")][1]),
        "LOSO_ET": f(loso["ET"]), "LOSO_NN": f(loso["NN"]),
        "lat_ET": f(float(lat["ExtraTrees"])), "lat_NN": f(float(lat["NeuralNet"])),
    }


def slide_by_title(prs, title):
    found = [s for s in prs.slides if s.shapes.title is not None and s.shapes.title.text_frame.text.strip() == title]
    if len(found) != 1:
        raise RuntimeError(f"slide '{title}': {len(found)} matches")
    return found[0]


def frames(slide, name):
    if name == NOTES:
        return [slide.notes_slide.notes_text_frame]
    sh = next(s for s in slide.shapes if s.name == name.split("[")[0])
    if "[" in name:
        r, c = map(int, name[name.index("[") + 1:-1].split(","))
        return [sh.table.cell(r, c).text_frame]
    return [sh.text_frame]


def replace(slide, name, old, new):
    runs = [r for tf in frames(slide, name) for p in tf.paragraphs for r in p.runs if old in r.text]
    if len(runs) != 1 or runs[0].text.count(old) != 1:
        raise RuntimeError(f"{name}: '{old}' found {len(runs)} times")
    runs[0].text = runs[0].text.replace(old, new)


def set_picture(slide, name, path):
    """New image in an existing picture, fitted in its box (same top-left); the old image is no longer referenced."""
    pic = next(s for s in slide.shapes if s.name == name)
    old = pic._element.blipFill.blip.rEmbed
    _, rid = slide.part.get_or_add_image_part(str(path))
    pic._element.blipFill.blip.rEmbed = rid
    iw, ih = Image.open(path).size
    k = min(pic.width / iw, pic.height / ih)
    pic.width, pic.height = int(iw * k), int(ih * k)
    if old != rid and not any(b.get(qn("r:embed")) == old for b in slide.shapes._spTree.iter(qn("a:blip"))):
        slide.part.drop_rel(old)


def duplicate_after(prs, src):
    new = prs.slides.add_slide(src.slide_layout)
    for sh in list(new.shapes):
        sh._element.getparent().remove(sh._element)
    for el in src.shapes._spTree:
        if el.tag not in (qn("p:nvGrpSpPr"), qn("p:grpSpPr")):
            new.shapes._spTree.append(copy.deepcopy(el))
    for el in new.shapes._spTree.iter():
        for attr in (qn("r:embed"), qn("r:link"), qn("r:id")):
            rid = el.get(attr)
            if rid:
                rel = src.part.rels[rid]
                el.set(attr, new.part.relate_to(rel.target_ref if rel.is_external else rel.target_part, rel.reltype,
                                                is_external=rel.is_external))
    ids = prs.slides._sldIdLst
    new_id = ids[-1]
    ids.remove(new_id)
    ids.insert(list(prs.slides).index(src) + 1, new_id)
    return new


def main():
    n = ml_numbers()
    prs = Presentation(str(DECK))

    # ---------------------------------------------------------------- new slide: outside the coverage area
    err = slide_by_title(prs, "Error Analysis")
    out = duplicate_after(prs, err)
    out.shapes.title.text_frame.paragraphs[0].runs[0].text = NEW_TITLE
    for old, new in (
            ("The direction error stays around 1° at all angles: 1.5–3.7\xa0cm laterally.",
             "262 positions outside the zone, up to 64° from nadir (2\xa0m from the AP axis)."),
            ("Above about 45° from nadir the distance error dominates (12\xa0cm median between 55 and 70°).",
             "Model only: median 6.5\xa0cm, P90 13.6\xa0cm; above 55° the distance error dominates."),
            ("Likely causes: lower SNR and model mismatch at large angles (tails of the LED pattern, PD angular response, single C).",
             "Trained with these positions, the ML correction gives a P90 of 2.9–3.1\xa0cm: the bias is systematic."),
            ("Possible fixes: use the measured LED pattern, add outer beams, or rely on a neighbouring AP at the edges.",
             "To be evaluated: a neighbouring AP (one 2\xa0m\xa0×\xa02\xa0m cell per AP), outer beams, the measured LED pattern.")):
        replace(out, "TextBox 5", old, new)
    replace(out, "TextBox 3", "Median 3D error per (x, y) over the 8 heights.", "Whole campaign, median 3D error per (x, y).")
    out.notes_slide.notes_text_frame.text = (
        "As a complement, what happens outside the coverage area. We also measured 262 positions outside the 2 m by "
        "2 m zone, up to 2 m away from the AP axis, that is 64 degrees from nadir. There the model alone gives a median "
        "of 6.5 cm and a P90 of 13.6 cm, and beyond 55 degrees the distance error dominates. The bias is systematic: "
        "if we train the ML correction with positions there, the P90 comes back to about 3 cm. For a deployment the "
        "natural options are a neighbouring AP, so that each AP covers its own 2 m by 2 m cell, outer beams in the "
        "codebook, or the measured LED pattern instead of the Lambertian model. These still have to be evaluated.")

    # ---------------------------------------------------------------- Kevin's slides, target zone only
    s = slide_by_title(prs, "3D Measurement Campaign")
    set_picture(s, "Picture 2", FIG / "exp3_3D_error_map_zone.png")
    for name, old, new in (
            ("Rounded Rectangle 3", "1,036", "774"),
            ("Rounded Rectangle 3", "3D ground-truth positions", "3D ground-truth positions in the 2\xa0m\xa0×\xa02\xa0m zone"),
            ("Rounded Rectangle 5", "4,144", "3,096"),
            ("Rounded Rectangle 6", "49,728", "37,152"),
            ("TextBox 7", "0.2\xa0m grid, up to 2\xa0m from the AP axis (64° from nadir); 774 positions are inside the 2\xa0m\xa0×\xa02\xa0m target zone (dashed box).",
             "0.2\xa0m grid over the 2\xa0m\xa0×\xa02\xa0m target zone under the AP (dashed box), up to 57° from nadir."),
            ("TextBox 7", "larger towards the edges", "larger towards the corners")):
        replace(s, name, old, new)
    s.notes_slide.notes_text_frame.text = (
        "The campaign: 774 positions on a 0.2 m grid covering the 2 m by 2 m target zone, shown by the dashed box, at "
        "eight heights between 0.9 and 1.6 m below the AP, so up to 57 degrees from its axis. With the four receiver "
        "orientations this gives 3,096 fixes. The colour is the 3D error: a few centimetres under the AP, larger "
        "towards the corners. We also measured some positions outside the zone; I come back to them at the end.")

    s = slide_by_title(prs, "3D Localisation Results")
    set_picture(s, "Picture 2", FIG / "exp3_cdf_direction_position_zone.png")
    for name, old, new in (
            ("Rounded Rectangle 3", "mean direction error (all 1,036 positions)", "mean direction error"),
            ("Rounded Rectangle 4", "4.0\xa0cm", "3.4\xa0cm"),
            ("Rounded Rectangle 4", "median 3D error (all 1,036 positions)", "median 3D error"),
            ("Rounded Rectangle 5", "3.4 / 6.3\xa0cm", "6.3\xa0cm"),
            ("Rounded Rectangle 5", "median / P90 in the 2\xa0m\xa0×\xa02\xa0m target zone", "P90 3D error, model only"),
            ("Rounded Rectangle 6", "8.2\xa0cm", "77\xa0%"),
            ("Rounded Rectangle 6", "P90 including the positions outside the target zone", "of the positions below 5\xa0cm"),
            ("TextBox 7", "Target zone: |x|, |y| ≤ 1\xa0m under the AP (774 of 1,036 positions).",
             "Target zone |x|, |y| ≤ 1\xa0m under the AP: 774 positions at 8 heights.")):
        replace(s, name, old, new)
    s.notes_slide.notes_text_frame.text = (
        "The main numbers, all inside the 2 m by 2 m target zone. On the left, the direction error is about one "
        "degree, and the vertical and tilted receivers give almost the same curves. On the right, the 3D error: with "
        "NLS the median is 3.4 cm and the P90 6.3 cm, so the model alone is above the 5 cm target; 77 percent of the "
        "positions are below 5 cm. GLS gives almost the same result, with a P90 of 5.8 cm. On the next slide I show "
        "what a simple machine-learning correction adds.")

    s = slide_by_title(prs, "Machine-Learning Correction of the 3D Estimate")
    set_picture(s, "Picture 2", FIG / "exp3_ml_cdf.png")
    for name, old, new in (
            ("Rounded Rectangle 3", "1.8 cm", f"{n['ETv']} cm"),
            ("Rounded Rectangle 3", "median 0.8\xa0cm", f"median {n['ETv_med']}\xa0cm"),
            ("Rounded Rectangle 4", "2.3 cm", f"{n['NNv']} cm"),
            ("Rounded Rectangle 4", "median 1.2\xa0cm", f"median {n['NNv_med']}\xa0cm"),
            ("TextBox 5", "Training and test on different locations:", "Training and test on different locations of the zone:"),
            ("TextBox 5", "from 6.3 cm (model only) to 1.8 and 2.3 cm with a vertical PD, 2.5 and 3.1 cm",
             f"from {n['NLSv']} cm (model only) to {n['ETv']} and {n['NNv']} cm with a vertical PD, {n['ETt']} and {n['NNt']} cm"),
            ("TextBox 5", "P90 2.9 and 3.2 cm. Inference: 9.3 and 0.1 ms",
             f"P90 {n['LOSO_ET']} and {n['LOSO_NN']} cm. Inference: {n['lat_ET']} and {n['lat_NN']} ms")):
        replace(s, name, old, new)
    s.notes_slide.notes_text_frame.text = (
        "To close the gap to the 5 cm target we added a machine-learning step on top of the model. We kept it simple: "
        "two standard regressors, Extra-Trees and a small neural network. They take the NLS estimate, the nine beam "
        "powers and the receiver orientation, and they learn the correction of the NLS position. Only positions of the "
        "target zone are used, and training and test never share a location: five-fold cross-validation grouped by "
        f"location. The P90 goes from {n['NLSv']} cm to {n['ETv']} cm with Extra-Trees and {n['NNv']} cm with the "
        f"neural network; with a tilted receiver it is {n['ETt']} and {n['NNt']} cm. If we leave out whole measurement "
        f"sessions, which is a stricter test, we still get {n['LOSO_ET']} and {n['LOSO_NN']} cm. The inference takes "
        f"about {n['lat_ET']} ms with Extra-Trees and {n['lat_NN']} ms with the neural network.")

    s = err
    set_picture(s, "Picture 2", FIG / "exp3_topview_median_error_zone.png")
    set_picture(s, "Picture 4", FIG / "exp3_error_vs_offaxis_zone.png")
    arrow = next(sh for sh in s.shapes if sh.name == "Straight Arrow Connector 13")
    arrow.height = Inches(ARROW_TIP_Y) - arrow.top
    for old, new in (
            ("1.5–3.7\xa0cm laterally", "1.5–3.2\xa0cm laterally"),
            ("Above about 45° from nadir the distance error dominates (12\xa0cm median between 55 and 70°).",
             "Towards the corners (45–57° from nadir) the median 3D error reaches 4.8\xa0cm (P90 8.3\xa0cm), lateral and distance errors alike."),
            ("Possible fixes: use the measured LED pattern, add outer beams, or rely on a neighbouring AP at the edges.",
             f"This bias is systematic: it is what the ML correction removes (P90 {n['ETv']}–{n['NNv']}\xa0cm).")):
        replace(s, "TextBox 5", old, new)
    s.notes_slide.notes_text_frame.text = (
        "Where does the error come from inside the zone? The map shows the median error per position. If we split the "
        "error, the direction part stays around one degree everywhere, which is 1.5 to 3.2 cm laterally. Towards the "
        "corners, between 45 and 57 degrees from nadir, the median reaches about 5 cm, with lateral and distance errors "
        "of similar size. We think it comes from the model at large angles: weaker signal, the tails of the LED "
        "pattern, the PD angular response and the single calibration constant. Because it is systematic, the ML "
        "correction removes most of it.")

    # ---------------------------------------------------------------- Bastien's slides: numbers only
    s = slide_by_title(prs, "Accuracy and Coverage")
    for name, old, new in (
            ("accuracy-results[1,1]", "1.9 cm", f"{n['ETv']} cm"), ("accuracy-results[1,2]", "2.6 cm", f"{n['NNv']} cm"),
            ("accuracy-results[2,1]", "2.5 cm", f"{n['ETt']} cm"), ("accuracy-results[2,2]", "3.5 cm", f"{n['NNt']} cm"),
            ("model-only", "vertical PD: 5.5 cm P90", f"vertical PD: {n['NLSv']} cm P90"),
            ("model-only", "half-power cone: 4.8 cm P90", "half-power cone: 5.3 cm P90")):
        replace(s, name, old, new)
    s = slide_by_title(prs, "Additional Latency")
    replace(s, "latency-components[2,1]", "+0.1 ms", f"+{n['lat_NN']} ms")
    replace(s, "latency-components[3,1]", "+8.5 ", f"+{n['lat_ET']} ")
    s = slide_by_title(prs, "Summary of the KPI Assessment")
    replace(s, "Table 2[1,2]", "1.9\xa0cm", f"{n['ETv']}\xa0cm")
    replace(s, "Table 2[1,2]", "2.6\xa0cm", f"{n['NNv']}\xa0cm")
    replace(s, "Table 2[3,2]", "0.1\xa0", f"{n['lat_NN']}\xa0")
    replace(s, "Table 2[3,2]", "8.5\xa0", f"{n['lat_ET']}\xa0")
    s = slide_by_title(prs, "Main Achievements and Perspectives")
    replace(s, "Text 7", "1.9 cm", f"{n['ETv']} cm")

    prs.save(str(DECK))
    print(n)
    print(f"{DECK.name}: {len(prs.slides)} slides ({DECK.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
