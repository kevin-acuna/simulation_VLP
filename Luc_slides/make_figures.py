# CDF figures (French and English) and photo crops of the two summary slides for L. Chassagne.
# Run with a Python that has matplotlib + scipy, e.g.
#   ../CAMBRIDGE/database_acquisition/.venv/Scripts/python.exe make_figures.py
# -> assets/cdf_{lisv,cambridge}_{fr,en}.png, assets/photo_{lisv,cambridge}.jpg
# Inputs are only read: OPTI-6G/Final_Event/results/ml_predictions.csv (zone-only UVSQ-LISV campaign),
# CAMBRIDGE/manuscript/figures/random_results.mat (CDF of the TIM paper), the two testbed photos.
import base64
import csv
import io
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import scipy.io as sio
from PIL import Image

# ---- hyperparameters -------------------------------------------------------------------------------
FIG_W_IN, FIG_H_IN = 4.1, 3.9          # size on the slide (inserted at 100 %)
DPI = 300
X_MAX_CM = 12
FONT = "Arial"
BLUE, GREEN, ORANGE = "#0072BD", "#3C8D2F", "#D95319"
PHOTO_H_PX = 2100                         # crop height of the LISV photo (px of the original)
PHOTO_ASPECT = 0.5                        # narrow portrait crop, same for both photos
LANGS = ("fr", "en")
TEXT = {
    "fr": {"x": "Erreur de position 3D (cm)", "y": "Positions avec une erreur ≤ x (%)", "sep": " : ",
           "p90": "P90 de l'erreur 3D", "mean": "Erreur 3D moyenne",
           "lisv": ["Modèle seul, PD vertical", "Modèle seul, PD incliné", "Modèle + ML, PD vertical",
                    "Modèle + ML, PD incliné"],
           "cam": ["Grille, K = 10", "Grille, K = 5", "En direct, K = 5"]},
    "en": {"x": "3D position error (cm)", "y": "Positions with an error ≤ x (%)", "sep": ": ",
           "p90": "P90 of the 3D error", "mean": "Mean 3D error",
           "lisv": ["Model only, vertical PD", "Model only, tilted PD", "Model + ML, vertical PD",
                    "Model + ML, tilted PD"],
           "cam": ["Grid, K = 10", "Grid, K = 5", "Live, K = 5"]},
}
# -----------------------------------------------------------------------------------------------------

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "assets"
OUT.mkdir(exist_ok=True)

plt.rcParams.update({"font.family": FONT, "font.size": 10.5, "axes.linewidth": 0.8,
                     "xtick.direction": "in", "ytick.direction": "in", "legend.frameon": True,
                     "legend.framealpha": 1.0, "legend.edgecolor": "#BFBFBF", "legend.fancybox": False})


def num(x, lang, nd=1):
    s = f"{x:.{nd}f}"
    return s.replace(".", ",") if lang == "fr" else s


def p90(v):
    return np.percentile(v, 90, method="hazen")   # = MATLAB prctile, as in the OPTI-6G figures


def cdf_axes(t):
    fig, ax = plt.subplots(figsize=(FIG_W_IN, FIG_H_IN), dpi=DPI)
    ax.set_xlim(0, X_MAX_CM)
    ax.set_ylim(0, 100)
    ax.set_xticks(range(0, X_MAX_CM + 1, 2))
    ax.set_yticks(range(0, 101, 20))
    ax.grid(True, color="#E0E0E0", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.set_xlabel(t["x"])
    ax.set_ylabel(t["y"])
    return fig, ax


def stairs(ax, v, **kw):
    v = np.sort(np.asarray(v, float)[np.isfinite(v)])
    ax.step(np.r_[0, v], 100 * np.arange(v.size + 1) / v.size, where="post", **kw)


def save(fig, name):
    fig.tight_layout(pad=0.3)
    fig.savefig(OUT / name, dpi=DPI)
    plt.close(fig)


def figure_lisv(lang):
    t = TEXT[lang]
    rows = [r for r in csv.DictReader(open(ROOT / "OPTI-6G/Final_Event/results/ml_predictions.csv"))
            if r["in_zone"] == "1"]
    err = {(k, c): np.array([float(r[c]) for r in rows if r["kind"] == k])
           for k in ("vertical", "tilt") for c in ("err_NLS_cm", "err_hybrid_ET_cm")}
    fig, ax = cdf_axes(t)
    ax.axhline(90, color="#7F7F7F", linewidth=0.7, linestyle=":")
    curves = [("err_NLS_cm", "vertical", BLUE, "-"), ("err_NLS_cm", "tilt", BLUE, "--"),
              ("err_hybrid_ET_cm", "vertical", GREEN, "-"), ("err_hybrid_ET_cm", "tilt", GREEN, "--")]
    for (c, k, col, ls), lab in zip(curves, t["lisv"]):
        v = err[(k, c)]
        stairs(ax, v, color=col, linestyle=ls, linewidth=1.5, label=f"{lab}{t['sep']}{num(p90(v), lang)} cm")
        if lang == LANGS[0]:
            print(f"{c} {k}: n {v.size}, median {np.median(v):.2f}, P90 {p90(v):.2f}, <=5 cm {100*np.mean(v <= 5):.1f} %")
    ax.legend(loc="lower right", fontsize=8.3, handlelength=2.2, borderpad=0.4, labelspacing=0.3,
              title=t["p90"], title_fontsize=8.3)
    save(fig, f"cdf_lisv_{lang}.png")


def figure_cambridge(lang):
    t = TEXT[lang]
    c = sio.loadmat(ROOT / "CAMBRIDGE/manuscript/figures/random_results.mat", variable_names=["cdf"],
                    squeeze_me=True, struct_as_record=False)["cdf"]
    fig, ax = cdf_axes(t)
    curves = [("K10", BLUE, "-"), ("K5", ORANGE, "-"), ("D3", "black", "--")]
    for (key, col, ls), lab in zip(curves, t["cam"]):
        v = np.asarray(getattr(c, key), float)
        stairs(ax, v, color=col, linestyle=ls, linewidth=1.5, label=f"{lab}{t['sep']}{num(v.mean(), lang, 2)} cm")
        if lang == LANGS[0]:
            print(f"{key}: n {v.size}, mean {v.mean():.3f}, median {np.median(v):.2f}, P90 {p90(v):.2f}")
    ax.legend(loc="lower right", bbox_to_anchor=(1, 0.04), fontsize=8.3, handlelength=2.2, borderpad=0.4,
              labelspacing=0.3, title=t["mean"], title_fontsize=8.3)
    save(fig, f"cdf_cambridge_{lang}.png")


def photos():
    im = Image.open(ROOT / "GLOBECOM_2026/figures/Fig_photo.png").convert("RGB")
    w = round(PHOTO_H_PX * PHOTO_ASPECT)
    x0 = 150                              # keeps the gimbal (x 790-860 px) and the robot
    im.crop((x0, 0, x0 + w, PHOTO_H_PX)).save(OUT / "photo_lisv.jpg", quality=90)
    svg = (ROOT / "CAMBRIDGE/manuscript/fig_inkscape/fig3_testbed_annotated.svg").read_text(encoding="utf8")
    data = re.search(r'id="photo".*?data:image/\w+;base64,([^"]+)"', svg, re.S).group(1)
    cam = Image.open(io.BytesIO(base64.b64decode(re.sub(r"\s", "", data)))).convert("RGB")
    wc = round(cam.height * PHOTO_ASPECT)
    cam.crop((150, 0, 150 + wc, cam.height)).save(OUT / "photo_cambridge.jpg", quality=90)
    print("photos:", (w, PHOTO_H_PX), (wc, cam.height))


if __name__ == "__main__":
    for lang in LANGS:
        figure_lisv(lang)
        figure_cambridge(lang)
    photos()
