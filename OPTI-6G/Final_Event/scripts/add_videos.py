"""Adds the two videos of Photos_Videos/ to the OPTI-6G Final Event deck, each on its own slide in the deck style
(copy of a neighbouring slide: same title placeholder and footers, no other text):
  * 3D simulation with a single AP (Photos_Videos/Simulation_SingleAP.mp4, compressed by PowerPoint to
    media/simulation_single_ap.mp4 with CAMBRIDGE/PPTs/final_meeting/compress_video.ps1) after "Broadcast Mode for
    Several UEs";
  * experimental demonstration (OPTI-6G YouTube video -m0vmUtaj6s, media/experimental_demo.mp4) after the 2D
    experimental validation slide.
Run once, from this folder, after backing up the deck: py -3.14 add_videos.py
"""
import copy
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.oxml.ns import qn
from pptx.util import Inches

# ---- hyperparameters --------------------------------------------------------------------------
HERE = Path(__file__).resolve().parent
MEDIA = HERE.parent / "media"
DECK = HERE.parent.parent / "OPTI-6G_Final_Event_UVSQ.pptx"
TOP, MAX_H = 1.95, 4.85                       # video box under the title, above the footers [in]
SLIDE_W = 13.333
VIDEOS = (  # (slide after which it goes, new title, video, poster, aspect w/h)
    ("2D Experimental Validation (ICC 2026)", "Experimental Demonstration",
     "experimental_demo.mp4", "experimental_demo_poster.jpg", 1920 / 1080),
    ("Broadcast Mode for Several UEs", "3D Localisation in Simulation",
     "simulation_single_ap.mp4", "simulation_single_ap_poster.jpg", 1920 / 1200),
)
KEEP = (PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.DATE, PP_PLACEHOLDER.FOOTER, PP_PLACEHOLDER.SLIDE_NUMBER)
# ------------------------------------------------------------------------------------------------


def slide_by_title(prs, title):
    found = [s for s in prs.slides if s.shapes.title is not None and s.shapes.title.text_frame.text.strip() == title]
    if len(found) != 1:
        raise RuntimeError(f"slide '{title}': {len(found)} matches")
    return found[0]


def title_and_footers_after(prs, src):
    """New slide right after src with copies of its title and footer placeholders only."""
    new = prs.slides.add_slide(src.slide_layout)
    for sh in list(new.shapes):
        sh._element.getparent().remove(sh._element)
    for sh in src.shapes:
        if sh.is_placeholder and sh.placeholder_format.type in KEEP:
            new.shapes._spTree.append(copy.deepcopy(sh._element))
    ids = prs.slides._sldIdLst
    new_id = ids[-1]
    ids.remove(new_id)
    ids.insert(list(prs.slides).index(src) + 1, new_id)
    return new


def main():
    prs = Presentation(str(DECK))
    for after, title, video, poster, aspect in VIDEOS:
        s = title_and_footers_after(prs, slide_by_title(prs, after))
        run = s.shapes.title.text_frame.paragraphs[0].runs[0]
        run.text = title
        for r in s.shapes.title.text_frame.paragraphs[0].runs[1:]:
            r._r.getparent().remove(r._r)
        h = MAX_H
        w = h * aspect
        s.shapes.add_movie(str(MEDIA / video), Inches((SLIDE_W - w) / 2), Inches(TOP), Inches(w), Inches(h),
                           poster_frame_image=str(MEDIA / poster), mime_type="video/mp4")
        print(f"added after '{after}': {title}")
    prs.save(str(DECK))
    print(f"{DECK.name}: {len(prs.slides)} slides ({DECK.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
