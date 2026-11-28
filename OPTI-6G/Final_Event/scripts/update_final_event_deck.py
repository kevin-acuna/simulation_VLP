"""Updates the 3D-experiment slides of the OPTI-6G Final Event deck with the full exp3 campaign (Jul.-Nov. 2026).

Only the four slides of the technical part are touched (found by their title): 3D Measurement Campaign,
3D Localisation Results, Machine-Learning Correction of the 3D Estimate, Error Analysis. Their figures are
replaced in place (same size and position) and the numbers are replaced inside the existing runs, so the
formatting is kept. The other slides (edited by Bastien) are not modified. Back up the deck first.
Inputs: Final_Event/figures (make_exp3_figures.m, make_ml_figure.m) and the metrics in Final_Event/results.
Run from this folder: py -3.14 update_final_event_deck.py
"""
from pathlib import Path

from pptx import Presentation

# ---- hyperparameters --------------------------------------------------------------------------
HERE = Path(__file__).resolve().parent
EVENT = HERE.parent
DECK = EVENT.parent / "OPTI-6G_Final_Event_UVSQ.pptx"
FIG = EVENT / "figures"
NOTES = "NOTES"
SLIDES = {
    "3D Measurement Campaign": {
        "figures": {"Picture 2": "exp3_3D_error_map.png"},
        "text": [
            ("Rounded Rectangle 3", "808", "1,036"),
            ("Rounded Rectangle 5", "3,232", "4,144"),
            ("Rounded Rectangle 6", "38,784", "49,728"),
            ("Rounded Rectangle 6", "22 sessions", "26 sessions"),
            ("TextBox 7", "577 positions are inside", "774 positions are inside"),
            ("TextBox 8", "Jul.-Sep. 2026", "Jul.-Nov. 2026"),
            (NOTES, "808 positions", "1,036 positions"),
            (NOTES, "577 of them", "774 of them"),
            (NOTES, "3,232 fixes", "4,144 fixes"),
        ],
    },
    "3D Localisation Results": {
        "figures": {"Picture 2": "exp3_cdf_direction_position.png"},
        "text": [
            ("Rounded Rectangle 3", "1.0°", "1.1°"),
            ("Rounded Rectangle 3", "all 808 positions", "all 1,036 positions"),
            ("Rounded Rectangle 4", "3.7\xa0cm", "4.0\xa0cm"),
            ("Rounded Rectangle 4", "all 808 positions", "all 1,036 positions"),
            ("Rounded Rectangle 5", "2.9 / 5.5\xa0cm", "3.4 / 6.3\xa0cm"),
            ("TextBox 7", "Jul.–Sep. 2026", "Jul.–Nov. 2026"),
            ("TextBox 7", "(577 of 808 positions)", "(774 of 1,036 positions)"),
            (NOTES, "the median is 3.7 cm and the P90 8.2 cm", "the median is 4.0 cm and the P90 8.2 cm"),
            (NOTES, "Inside the 2 m by 2 m zone the median is 2.9 cm and the P90 is 5.5 cm, so just above the 5 cm "
                    "target; 84 percent of the positions are below 5 cm. NLS is the best estimator, with GLS close behind.",
             "Inside the 2 m by 2 m zone, now measured on both sides of the AP, the median is 3.4 cm and the P90 is "
             "6.3 cm, above the 5 cm target; 77 percent of the positions are below 5 cm. Over all positions NLS is the "
             "best estimator; inside the zone GLS is as good, with a P90 of 5.8 cm."),
        ],
    },
    "Machine-Learning Correction of the 3D Estimate": {
        "figures": {"Picture 2": "exp3_ml_cdf.png"},
        "text": [
            ("Rounded Rectangle 3", "1.9 cm", "1.8 cm"),
            ("Rounded Rectangle 4", "2.6 cm", "2.3 cm"),
            ("Rounded Rectangle 4", "median 1.3\xa0cm", "median 1.2\xa0cm"),
            ("TextBox 5", "from 5.5 cm (model only) to 1.9 and 2.6 cm with a vertical PD, 2.5 and 3.5 cm",
             "from 6.3 cm (model only) to 1.8 and 2.3 cm with a vertical PD, 2.5 and 3.1 cm"),
            ("TextBox 5", "P90 3.0 and 3.5 cm. Inference: 8.5 and 0.1 ms", "P90 2.9 and 3.2 cm. Inference: 9.3 and 0.1 ms"),
            ("TextBox 6", "Jul.–Sep. 2026", "Jul.–Nov. 2026"),
            ("TextBox 6", "577 positions (vertical PD), 1,731 tilted fixes", "774 positions (vertical PD), 2,322 tilted fixes"),
            (NOTES, "goes from 5.5 cm to 1.9 cm with Extra-Trees and 2.6 cm", "goes from 6.3 cm to 1.8 cm with Extra-Trees and 2.3 cm"),
            (NOTES, "it is 2.5 and 3.5 cm", "it is 2.5 and 3.1 cm"),
            (NOTES, "we still get 3.0 and 3.5 cm", "we still get 2.9 and 3.2 cm"),
            (NOTES, "The inference takes a few milliseconds at most.",
             "The inference takes about 9 ms with Extra-Trees and 0.1 ms with the neural network."),
        ],
    },
    "Error Analysis": {
        "figures": {"Picture 2": "exp3_topview_median_error.png", "Picture 4": "exp3_error_vs_offaxis.png"},
        "text": [
            ("TextBox 5", "at all angles, i.e. a lateral error of 1.5–3\xa0cm", "at all angles: 1.5–3.7\xa0cm laterally"),
            (NOTES, "which is 1.5 to 3 cm laterally", "which is 1.5 to 3.7 cm laterally"),
        ],
    },
}
# ------------------------------------------------------------------------------------------------


def slide_by_title(prs, title):
    found = [s for s in prs.slides if s.shapes.title is not None and s.shapes.title.text_frame.text.strip() == title]
    if len(found) != 1:
        raise RuntimeError(f"slide '{title}': {len(found)} matches")
    return found[0]


def replace(text_frame, old, new, where):
    runs = [r for p in text_frame.paragraphs for r in p.runs if old in r.text]
    if len(runs) != 1 or runs[0].text.count(old) != 1:
        raise RuntimeError(f"{where}: '{old}' found {len(runs)} times")
    runs[0].text = runs[0].text.replace(old, new)


def main():
    prs = Presentation(str(DECK))
    for title, spec in SLIDES.items():
        s = slide_by_title(prs, title)
        shapes = {sh.name: sh for sh in s.shapes}
        for name, fig in spec["figures"].items():
            pic = shapes[name]
            s.part.related_part(pic._element.blipFill.blip.rEmbed)._blob = (FIG / fig).read_bytes()
        for name, old, new in spec["text"]:
            tf = s.notes_slide.notes_text_frame if name == NOTES else shapes[name].text_frame
            replace(tf, old, new, f"{title} / {name}")
        print(f"updated: {title}")
    prs.save(str(DECK))
    print(f"{DECK.name} ({DECK.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
