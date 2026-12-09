"""Meeting with Rizwana (09/12/2026): Tx amplifier of 27/11, next test (AWG level sweep, bit loading), then the
proposal of a joint journal paper on ML as a corrector of the physical model (IEEE TMLCN).
Same look as the Cambridge decks (helpers and master of Sumary_2026/build_deck.py: UVSQ follow-up master, Times New
Roman cover, Helvetica 24 titles with the key word in the accent colour, Arial text, plain tables).
The two result slides reuse the figures and photo labels of the summary slides for L. Chassagne (Luc_slides/).
Run from this folder after make_assets.py:  py -3.14 build_deck.py
Numbers: assets/numbers.json (make_assets.py), OPTI-6G/Final_Event/results (zone-only, ml_split_check.txt) and the
TIM manuscript (CAMBRIDGE/manuscript/figures/paper_numbers.json).
"""
import importlib.util
import json
import re
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

# ---- hyperparameters --------------------------------------------------------------------------
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]                                   # simulation_VLP/
A = HERE / "assets"
LUC = ROOT / "Luc_slides"
OUTPUT = HERE.parent / "2026-12-09 ISAC next test and ML correction - Rizwana.pptx"
DATE = "09/12/2026"
# ------------------------------------------------------------------------------------------------


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sd = load("sumary_deck", ROOT / "Sumary_2026/build_deck.py")      # helpers + master
lb = load("luc_slides", LUC / "build_slides.py")                  # photo labels of the result slides
lb.LANG, lb.M, lb.Y0 = "en", sd.M, 0.95
_typo = sd.typo
sd.typo = lambda s: re.sub(r"(\d) (dBm|dBc|dB|Vpp|Mb/s|MHz|%)", "\\1\u00a0\\2", _typo(s)).replace("-QAM", "\u2011QAM")
text, title, picture, table, box, line = sd.text, sd.title, sd.picture, sd.table, sd.box, sd.line
DARK, GREY, SW, M = sd.DARK, sd.GREY, sd.SW, sd.M
N = json.load(open(A / "numbers.json"))
TIM = json.load(open(ROOT / "CAMBRIDGE/manuscript/figures/paper_numbers.json"))


def arrow(slide, x1, y1, x2, y2):
    c = line(slide, x1, y1, x2, y2, DARK, 1.25)
    etree.SubElement(c.line._get_or_add_ln(), qn("a:tailEnd"), type="triangle")
    return c


def f1(v, sign=False, nd=1):
    """Number with a true minus sign (and 0.0 instead of -0.0)."""
    v = 0.0 if abs(v) < 0.5 * 10 ** -nd else v
    return (f"{v:+.{nd}f}" if sign else f"{v:.{nd}f}").replace("-", "\u2212")


# ---- slides -----------------------------------------------------------------------------------
def slide_title(prs):
    sd.cover(prs, "Single-LED ISAC with a Reorientable Photodetector", "Next test and a joint journal proposal")


def slide_amplifier(prs):
    s = prs.slides.add_slide(sd.BLANK)
    title(s, "TX AMPLIFIER", "Test of 27/11: the OFDM signal is clipped at the transmitter")
    _, h = picture(s, A / "fig_amp.png", M, 0.8, w=8.2)
    d0, d1 = N["diag"]["noamp"], N["diag"]["amp"]
    text(s, 8.95, 0.9, SW - M - 8.95, 3.3, [
        [("AWG 1 Vpp = +4 dBm: with 29 dB of gain the amplifier would deliver +33 dBm, far above its P1dB "
          "(+25 dBm)", 15)],
        [("The distortion is created at the transmitter and scales with the signal: same BER at every pose and "
          "PD gain", 15)],
        [(f"The noise-limited SNR still rose by {d1['snr_noise_dB'] - d0['snr_noise_dB']:.0f} dB: the gain is "
          "there if the amplifier stays linear", 15)],
    ], space_after=10, bullets=(0, 1, 2))
    rows = [["Same pose: (1000, 1000, 200) mm, 65°", "No amplifier", "Amplifier + attenuator, AWG 1 Vpp"],
            ["Pilot tone at the PD", "reference",
             f"+{N['diag']['tone_gain_dB']:.1f} dB (+{N['diag']['expected_gain_dB']:.0f} dB expected if linear)"],
            ["Harmonics H2 / H3", f"{f1(d0['h2_dBc'], nd=0)} / {f1(d0['h3_dBc'], nd=0)} dBc",
             f"{f1(d1['h2_dBc'], nd=0)} / {f1(d1['h3_dBc'], nd=0)} dBc"],
            ["In-band SNR, noise only", f"{d0['snr_noise_dB']:.0f} dB", f"{d1['snr_noise_dB']:.0f} dB"],
            ["SNR from the EVM", f"{d0['snr_evm_dB']:.0f} dB", f"{d1['snr_evm_dB']:.0f} dB"],
            ["BER (64-QAM)", f"{d0['ber']:.1e}".replace("e-0", "e-"), f"{d1['ber']:.2f}"],
            ["Pilot SNR (positioning)", f"{d0['snr_pilot_dB']:.0f} dB", f"{d1['snr_pilot_dB']:.0f} dB"]]
    table(s, M, 0.8 + h + 0.3, [4.4, 2.8, 4.8], rows, size=13, row_h=0.36)


def slide_bitload(prs):
    s = prs.slides.add_slide(sd.BLANK)
    title(s, "BIT LOADING", "Does the SNR justify adaptive bit loading?")
    _, h = picture(s, A / "fig_bitload.png", M, 0.95, w=8.5)
    b, sw = N["bitload"], {round(x["vpp"], 2): x for x in N["sweep"]}
    p3 = sw[0.3]
    text(s, 9.2, 1.05, SW - M - 9.2, 5.0, [
        [(f"Today, without the amplifier: between {N['amp']['snr_evm_noamp'][0]:.0f} and "
          f"{N['amp']['snr_evm_noamp'][1]:.0f} dB "
          f"per carrier, so bit loading gives the same rate as fixed "
          f"64-QAM ({b['now']:.2f} vs {b['fixed64']:.2f} Mb/s)", 15)],
        [("256-QAM needs about 30 dB and 1024-QAM about 36 dB per carrier (uncoded, BER 1e-3)", 15)],
        [(f"Amplifier kept linear at 0.3 Vpp: +{p3['gain_dB']:.1f} dB, about {p3['rate']:.1f} Mb/s with bit "
          f"loading (+{100 * (p3['rate'] / b['fixed64'] - 1):.0f} %)", 15)],
    ], space_after=12, bullets=(0, 1, 2))
    text(s, M, 0.95 + h + 0.3, 12.5, 0.8, [
        [("Right panel: measured SNR profile without the amplifier, shifted by the gain; it assumes a 10 dB "
          "attenuator and a noise fixed at the PD output (as measured on 27/11). The sweep will measure it.", 13,
          {"color": GREY})]])


def slide_next_test(prs):
    s = prs.slides.add_slide(sd.BLANK)
    title(s, "NEXT TEST", "AWG level sweep, settings to agree today")
    rows = [["AWG (Vpp)", "AWG (dBm)", "Amplifier out (dBm)", "Margin to P1dB (dB)", "Drive vs no amplifier (dB)"]]
    for x in N["sweep"]:
        rows.append([f"{x['vpp']:.2f}", f1(x["awg_dBm"]), f1(x["amp_out_dBm"]), f1(x["margin_dB"]),
                     f1(x["gain_dB"], sign=True)])
    rows.append(["1.00 (27/11)", "+4.0", "+33 nominal, compressed", f1(-8.0),
                 f"{f1(N['diag']['tone_gain_dB'], sign=True)} measured"])
    rh = 0.5
    table(s, M, 0.95, [1.5, 1.25, 2.3, 1.75, 2.1], rows, size=14, row_h=rh, groups=(len(rows) - 1,))
    text(s, M, 0.95 + rh * len(rows) + 0.12, 8.9, 0.7, [
        [("Sine of the same peak-to-peak value into 50 Ω, attenuator of 10 dB after the amplifier. Up to 0.4 Vpp "
          "the LED gets less drive than on 27/11.", 12, {"color": GREY})]])
    x2 = 9.7
    text(s, x2, 0.95, SW - M - x2, 6.3, [
        [("Per level", 15, {"bold": True})],
        [("Strong pose (1000, 1000, 200) mm, 65°, and a weak one", 14)],
        [("PD gain 20 dB, AC, BW limit, V/div to the signal", 14)],
        [("Pilot H2 / H3; EVM SNR vs noise-only SNR", 14)],
        [("Per-carrier SNR, BER, goodput", 14)],
        [("Decision", 15, {"bold": True})],
        [("Operating point: highest level still linear", 14)],
        [("Bit loading if most carriers exceed ~30 dB, else fixed 64-QAM", 14)],
        [("To confirm", 15, {"bold": True})],
        [("Attenuator value (10 dB assumed) and position", 14)],
        [("Set-up on the lab laptop (isac_colab repository)", 14)],
    ], space_after=5, bullets=(1, 2, 3, 4, 6, 7, 9, 10))


def result_slide(prs, key, rest, photo, labels, targets, map3d, cdf, bullets):
    s = prs.slides.add_slide(sd.BLANK)
    title(s, key, rest)
    lb.photo_with_labels(s, LUC / "assets" / photo, [lab + tgt for lab, tgt in zip(labels, targets)])
    x_map = M + lb.PW + lb.GAP
    _, h_map = picture(s, LUC / "assets" / map3d, x_map, lb.Y0, w=lb.MAP_W)
    _, h_cdf = picture(s, LUC / "assets" / cdf, SW - M - lb.CDF_W, lb.Y0, w=lb.CDF_W)
    y = lb.Y0 + max(h_map, h_cdf) + 0.2
    text(s, x_map, y, SW - M - x_map, lb.Y0 + 5.5 - y, bullets, anchor=MSO_ANCHOR.MIDDLE, space_after=8,
         bullets=range(len(bullets)))


def slide_cambridge(prs):
    c = lb.CONTENT["en"]
    result_slide(prs, "CAMBRIDGE", "Fixed ceiling LED, reorientable photodiode", "photo_cambridge.jpg",
                 c["cam_labels"], lb.CAM_TARGETS, "map3d_cambridge_en.png", "cdf_cambridge_en.png", [
                     [("Fixed LED at 3 m, reoriented photodiode, no training: ", 16), ("3.7 cm", 16, {"bold": True}),
                      (" mean error", 16)],
                     [("4.1 cm", 16, {"bold": True}),
                      (" in live operation; calibration with 9 measurements, 10 ms per orientation", 16)]])


def slide_accuracy(prs):
    s = prs.slides.add_slide(sd.BLANK)
    title(s, "ACCURACY", "Limited by the model, not by the noise")
    x0 = 1.0
    text(s, x0, 0.75, 5.9, 0.3, [[("Noise bound (PEB) and measured error, 125 grid positions, K = 10", 12,
                                   {"color": DARK})]], align=PP_ALIGN.CENTER)
    picture(s, A / "fig_bound.png", x0, 1.1, w=5.9)
    picture(s, A / "fig_d2_errors.png", x0 + 6.4, 0.78, h=3.95)
    t, peb = N["tim"], TIM["peb"]
    text(s, M + 0.6, 4.95, SW - 2 * M - 0.6, 2.3, [
        [(f"Cambridge grid: mean error {t['d2_mean']:.2f} cm, about {peb['err_over_peb_median']:.0f} times the "
          "noise bound; no pair (A, m) does better than 3.14 cm, even fitted on the ground truth", 15)],
        [("ISAC records: pilot SNR 69–85 dB, i.e. 0.4–1.7 mm from the noise alone, against errors of several "
          "centimetres", 15)],
        [(f"The error is systematic: {t['d2_systematic_pct']:.0f} % of its energy is common to the five heights "
          "of each (x, y)", 15)],
        [("More power or longer windows will not remove it; a correction of the model mismatch can", 15,
          {"bold": True})],
    ], space_after=6, bullets=(0, 1, 2))


def slide_lisv(prs):
    c = lb.CONTENT["en"]
    result_slide(prs, "UVSQ-LISV", "Single steerable LED, single photodiode (OPTI-6G)", "photo_lisv.jpg",
                 c["lisv_labels"], lb.LISV_TARGETS, "map3d_lisv_en.png", "cdf_lisv_en.png", [
                     [("One steerable LED, one photodiode, no training: median error ", 16),
                      ("3.4 cm", 16, {"bold": True})],
                     [("With ML correction of the model estimate: P90 6.3 → ", 16), ("1.8 cm", 16, {"bold": True})]])


def slide_corrector(prs):
    s = prs.slides.add_slide(sd.BLANK)
    title(s, "ML AS A CORRECTOR", "Learn only what the physical model misses")
    y, h = 0.85, 0.9
    boxes, x = [], M
    for w, lab in ((2.35, "K RSS values\n+ known orientations"), (2.85, "Calibrated physical model\n(NLS estimate)"),
                   (3.85, "Small learned model\nresidual Δp of the estimate"),
                   (2.08, "Corrected estimate\nNLS + Δp")):
        boxes.append((x, w, lab))
        x += w + 0.45
    for k, (x, w, lab) in enumerate(boxes):
        box(s, x, y, w, h, lab, 14)
        if k:
            px, pw, _ = boxes[k - 1]
            arrow(s, px + pw + 0.03, y + h / 2, x - 0.03, y + h / 2)
    text(s, M, y + h + 0.12, SW - 2 * M, 0.4, [[(
        "The physics gives the estimate; the learned part only corrects its systematic mismatch (LED pattern and "
        "tilt, orientation reference, reflections).", 14, {"color": DARK})]], align=PP_ALIGN.CENTER)
    t = N["tim"]
    rows = [["P90 of the 3D error (cm)", "Physical model only", "Model + ML residual", "ML only (fingerprint)"],
            ["UVSQ-LISV, unseen locations (5-fold, 774 positions)", "6.3", "1.8", "4.4"],
            ["UVSQ-LISV, unseen 0.6 m × 0.6 m blocks", "6.3", "4.4", "20.4"],
            ["UVSQ-LISV, unseen session", "6.3", "3.1", "8.3"],
            ["Cambridge, grid D2 → live test D3 (other day)*", f1(t["d3_p90"]), f1(t["d3_knn_p90"]), "–"]]
    y0, rh = 2.75, 0.5
    gf = table(s, M + 0.35, y0, [5.6, 2.15, 2.15, 2.15], rows, size=14, row_h=rh, groups=(4,))
    for i in range(len(rows)):
        for j in range(1, 4):
            gf.table.cell(i, j).text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
    text(s, M + 0.35, y0 + rh * len(rows) + 0.08, 12.0, 0.4, [[(
        f"Residual: Extra-Trees; fingerprint: MLP.  * First check: residuals of the {t['knn']} nearest grid "
        f"positions, inverse-distance weighted, no training or tuning (mean {t['d3_mean']:.1f} → "
        f"{t['d3_knn_mean']:.1f} cm).", 12, {"color": GREY})]])
    text(s, M + 0.35, 6.0, 12.0, 1.2, [
        [("Away from the training data the residual model degrades gracefully; the black box does not", 15)],
        [("The same behaviour on two different single-LED architectures and testbeds", 15)],
    ], space_after=6, bullets=(0, 1))


def slide_paper(prs):
    s = prs.slides.add_slide(sd.BLANK)
    title(s, "JOINT PAPER", "Proposal for IEEE TMLCN")
    text(s, M, 0.7, SW - 2 * M, 0.95, [
        [("IEEE Transactions on Machine Learning in Communications and Networking", 14, {"color": GREY})],
        [("Learning the Model Mismatch: Physics-Guided Residual Correction for Single-LED Optical Wireless "
          "Positioning (working title)", 16, {"italic": True, "color": DARK})]], space_after=2)
    cw = (SW - 2 * M - 0.5) / 2
    have = [("Two databases with ground truth: steerable LED at UVSQ-LISV (1,036 positions, 4,144 fixes) and "
             "fixed LED + reorientable PD at Cambridge (D1–D3, raw waveforms)"),
            "Calibrated physical models, estimators and noise bounds (TCOM 2026, TIM manuscript)",
            "Residual-learning pipeline with leakage-free splits (location, spatial blocks, session)",
            "Results: P90 6.3 → 1.8 cm at UVSQ-LISV; first check at Cambridge 4.1 → 2.5 cm (live test)",
            "ISAC records: pilot and OFDM channel estimates on the same link"]
    missing = ["One residual model for both architectures, with physical inputs and an uncertainty per estimate",
               "Label budget: accuracy vs number of labelled positions (vs the 9-point calibration)",
               "Baselines: richer physical model (angle-dependent order, LED tilt), physics-informed GP, "
               "fingerprinting",
               "Transfer to other heights, days and LEDs (300 / 700 / 900 kHz LEDs of D1–D2)",
               "Communication side: learned correction of the predicted link SNR for orientation and bit-loading "
               "choices (AWG sweep data)"]
    for k, (head, items) in enumerate((("What we have", have), ("What is missing", missing))):
        x = M + k * (cw + 0.5)
        text(s, x, 2.0, cw, 4.3, [[(head, 17, {"bold": True})]] + [[(it, 15)] for it in items],
             space_after=9, bullets=range(1, len(items) + 1))
    line(s, M, 6.35, SW - M, 6.35)
    text(s, M, 6.48, SW - 2 * M, 0.5, [[("To discuss: ", 15, {"bold": True, "color": "accent"}),
                                         ("scope (positioning only, or also link prediction with the ISAC data), "
                                          "roles, timeline", 15)]])


def slide_thanks(prs):
    s = prs.slides.add_slide(sd.BLANK)
    text(s, 1.0, 2.9, 11.33, 1.2, [[("Thank you", 40, {"bold": True, "font": sd.COVER_FONT})]],
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def main():
    prs = Presentation(str(sd.TEMPLATE))
    ids = prs.slides._sldIdLst
    for sid in list(ids):
        prs.part.drop_rel(sid.rId)
        ids.remove(sid)
    sd.BLANK = next(l for l in prs.slide_layouts if l.name == "Blank")
    sd.DATE = DATE
    for make in (slide_title, slide_amplifier, slide_bitload, slide_next_test, slide_cambridge, slide_accuracy,
                 slide_lisv, slide_corrector, slide_paper, slide_thanks):
        make(prs)
    prs.core_properties.title = "Meeting with Rizwana 09/12/2026 - ISAC next test and ML correction"
    prs.core_properties.author = prs.core_properties.last_modified_by = "Kevin Acuna-Condori"
    prs.save(str(OUTPUT))
    print(f"{OUTPUT.name} ({OUTPUT.stat().st_size / 1e6:.1f} MB, {len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
