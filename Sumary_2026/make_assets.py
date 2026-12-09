"""Assets of the 09/12/2026 follow-up deck (recap of Sep.-Dec. 2026 + next steps), from the photos and videos
of photos/ (supplied by the user) and from the Cambridge final-meeting assets.
Run from this folder:  py -3.14 make_assets.py   (needs Pillow and ffmpeg on the PATH)
"""
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageOps

# ---- hyperparameters --------------------------------------------------------------------------
HERE = Path(__file__).resolve().parent
SRC = HERE / "photos"
OUT = HERE / "assets"
CAM_ASSETS = HERE.parent / "CAMBRIDGE/PPTs/final_meeting/assets"
MAX_SIDE = 1600                     # longest side of the resized photos [px]
JPEG_QUALITY = 88
POSTER_TIME_S = 1.0                 # time of the video frame used as poster
FIG_MAX_SIDE = 1000                 # reference figures are only shown as thumbnails [px]
# name: (source, crop box in source pixels after EXIF rotation or None)
PHOTOS = {
    "cambridge.jpg": ("Cambridge_1.jpeg", None),
    "titan.jpg": ("Titan.jpeg", None),
    "jian_song.jpg": ("jianSong.jpg", None),
    "steve.jpg": ("Steve.jpeg", (0, 150, 1536, 1536)),      # podium, speaker and screen; ceiling cut
    "msr_photo.jpg": ("Microsoft.jpeg", None),
    "hackathon.jpg": ("EduTech.jpeg", None),                # EXIF orientation 8: rotated here
    "brunel_setup.jpg": ("Opti6g_2.jpeg", None),
    "brunel_baby.jpg": ("Opti6g_1.jpeg", None),
    "edu_logo.png": ("logo.jpg", None),
}
VIDEOS = {"setup_poster.png": "setup.mp4", "msr_video_poster.png": "MicrosoftResearch.mp4"}
COPIES = ("paper_cdf.png", "digital_twin_poster.png")      # from the Cambridge final-meeting deck
# reference figures of the paper / pending-work slides: name: (path from the repository root, crop box or None);
# two-panel figures are cropped to the panel without the OPTI-6G target line
ROOT = HERE.parent
FIGURES = {
    "fig_bcast_users.png": ("OPTI-6G/ArchWG_Presentation/figures/bcast_multiuser_3D.png", None),
    "fig_bcast_peb_k.png": ("OPTI-6G/ArchWG_Presentation/figures/bcast_PEB_vs_K.png", None),
    "fig_testbed_lisv.jpg": ("OPTI-6G/ArchWG_Presentation/figures/testbed_3D_photo.png", None),
    "fig_exp3_map.png": ("OPTI-6G/Final_Event/figures/exp3_3D_error_map_zone.png", None),
    "fig_exp3_tilt.png": ("OPTI-6G/Final_Event/figures/exp3_tilt_robustness.png", (0, 90, 1081, 1056)),  # (a), no title
    "fig_led_pattern.png": ("OPTI-6G/ArchWG_Presentation/figures/led_pattern_fit.png", None),
    "fig_globecom_cdf.png": ("GLOBECOM_2026/figures/Fig_CDF_N9_GLS_vs_WLS.png", None),
    "fig_globecom_offaxis.png": ("GLOBECOM_2026/figures/Fig_error_vs_offaxis.png", None),
    "fig_tim_testbed.jpg": ("CAMBRIDGE/PPTs/final_meeting/assets/testbed_annotated.png", None),
    "fig_d1.png": ("CAMBRIDGE/PPTs/final_meeting/assets/d1_heatmaps.png", None),
    "fig_isac.png": ("CAMBRIDGE/PPTs/final_meeting/assets/isac_record.png", None),
    "fig_drone.jpg": ("CAMBRIDGE/PPTs/final_meeting/assets/drone.jpg", None),
    "fig_vcsel.png": ("VCSEL_3D/simulations/results/Fig01_pattern_comparison_linear.png", None),
}
# ------------------------------------------------------------------------------------------------


def photo(name, src, box, base=SRC, max_side=MAX_SIDE):
    im = ImageOps.exif_transpose(Image.open(base / src))
    if im.mode in ("RGBA", "LA", "P"):                  # transparent figures: on white, not black
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, "white")
        bg.paste(im, mask=im.getchannel("A"))
        im = bg
    im = im.convert("RGB")
    if box:
        im = im.crop(box)
    if max(im.size) > max_side:
        s = max_side / max(im.size)
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    path = OUT / name
    if path.suffix == ".png":
        im.save(path)
    else:
        im.save(path, quality=JPEG_QUALITY, optimize=True)
    print(f"{name:22s} {im.size}")


def poster(name, video):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(POSTER_TIME_S), "-i", str(SRC / video),
                    "-frames:v", "1", str(OUT / name)], check=True)
    print(f"{name:22s} {Image.open(OUT / name).size}")


def main():
    OUT.mkdir(exist_ok=True)
    for name, (src, box) in PHOTOS.items():
        photo(name, src, box)
    for name, video in VIDEOS.items():
        poster(name, video)
    for name in COPIES:
        shutil.copy2(CAM_ASSETS / name, OUT / name)
        print(f"{name:22s} copied")
    for name, (src, box) in FIGURES.items():
        photo(name, src, box, base=ROOT, max_side=FIG_MAX_SIDE)


if __name__ == "__main__":
    main()
