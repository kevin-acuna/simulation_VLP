"""Short deck for the meeting with Rizwana: single-LED ISAC results (23/11) and next steps.

Same look as the final-meeting deck (its helpers and the master of the UVSQ follow-up deck), ICS terminology
(ToneRMS, OriginalBER, AveragedBER, CombinedCriteriaMet, OFDM slot, orientation, scan).
Run after make_assets.py:  py -3.14 build_deck.py
"""
import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

# ---- hyperparameters --------------------------------------------------------------------------
HERE = Path(__file__).resolve().parent
A = HERE / "assets"
OUTPUT = HERE / "2026-11-27 Single-LED ISAC - Rizwana.pptx"
DATE = "27/11/2026"
OK_FILL, BAD_FILL, HEAD_FILL = RGBColor(0xE2, 0xEF, 0xDA), RGBColor(0xFC, 0xE4, 0xD6), RGBColor(0x1F, 0x4E, 0x79)
NEW_FILL = RGBColor(0xC5, 0x5A, 0x11)
# ------------------------------------------------------------------------------------------------

sys.path.insert(0, str(HERE.parent / "final_meeting"))
import build_deck as fm  # noqa: E402

N = json.load(open(A / "numbers.json"))
text, title, picture, outline = fm.text, fm.title, fm.picture, fm.outline


def table(slide, data, x, y, w, h, widths=None, size=12, fills=None, head_fills=None):
    """Native table; data[0] is the header. fills[(i, j)] / head_fills[j] override the cell colour."""
    t = slide.shapes.add_table(len(data), len(data[0]), Inches(x), Inches(y), Inches(w), Inches(h)).table
    for j, cw in enumerate(widths or [w / len(data[0])] * len(data[0])):
        t.columns[j].width = Inches(cw)
    for i, row in enumerate(data):
        for j, val in enumerate(row):
            cell = t.cell(i, j)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            for side in ("margin_left", "margin_right"):
                setattr(cell, side, Inches(0.06))
            tf = cell.text_frame
            tf.word_wrap = True
            for k, line in enumerate(str(val).split("\n")):
                p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
                p.alignment = PP_ALIGN.CENTER if (i == 0 or j > 0) else PP_ALIGN.LEFT
                r = p.add_run()
                r.text = line
                r.font.size, r.font.name = Pt(size), fm.BODY_FONT
                r.font.bold = i == 0 or (j == 0 and fills is not None)
                r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) if i == 0 else RGBColor(0x20, 0x20, 0x20)
            cell.fill.solid()
            cell.fill.fore_color.rgb = (head_fills or {}).get(j, HEAD_FILL) if i == 0 else \
                (fills or {}).get((i, j), RGBColor(0xFF, 0xFF, 0xFF) if i % 2 else RGBColor(0xF2, 0xF2, 0xF2))
    return t


def sci(v):
    if v is None or v != v:
        return "n/a"
    return "0" if v == 0 else f"{v:.1e}".replace("e-0", "e-")


# ---- slides -----------------------------------------------------------------------------------
def slide_title(prs):
    fm.cover(prs, "Single-LED ISAC with a Rotating Photodetector",
             "First measurements with the ICS waveform and possible next steps")


def slide_recorded(prs):
    s = prs.slides.add_slide(fm.BLANK)
    title(s, "WHAT WAS RECORDED", "ICS waveform from the AWG, PD on the gantry + MTRS")
    outline(picture(s, CAM_SETUP, 0.35, 0.75, h=6.45, align="left"))
    picture(s, A / "record.png", 5.35, 0.75, w=7.7)
    m, nom = N, N["nominal_slot"]
    table(s, [["", "Recorded"],
              ["Waveform", f"ICS defaults: tone 500 kHz, 1 Vpp, {m['tone_ms']:.0f} ms (10 ms observation)\n"
                           f"+ OFDM slot {m['ofdm_ms']:.2f} ms (15 frames, 64-QAM, 33 carriers)"],
              ["Payload", f"NominalOFDMslotPayload {nom:.2f} Mb/s, NominalCyclePayload {m['nominal_cycle']:.2f} Mb/s"],
              ["Scan 23/11", f"{m['n_sites']} positions x 5 orientations (65, 137, 209, 281, 353 deg) = {m['n_caps']} captures"],
              ["Each capture", "100 ms record (3-4 cycles): raw waveform + summary.csv fields"],
              ["Scope", "10 mV/div, AC, 1 MOhm, BW limit on (needed to decode)"]],
          5.35, 3.35, 5.35, 3.6, widths=[1.25, 4.1], size=11)
    picture(s, A / "sites.png", 10.85, 3.35, w=2.25, h=2.6)
    text(s, 10.8, 5.95, 2.4, 1.0, [[("PD at 1.155 m, LED at 3.0 m (single LED, 15 deg PD adapter)", 11, {"color": "grey"})]],
         align=PP_ALIGN.CENTER)


def slide_scan(prs):
    s = prs.slides.add_slide(fm.BLANK)
    title(s, "SCAN SUMMARY", "per orientation (green = CombinedCriteriaMet)")
    head = ["Position"] + [f"Orientation {k}\n({a} deg)" for k, a in enumerate(N["angles"], 1)]
    data, fills = [head], {}
    for i, xyz in enumerate(N["sites_mm"], 1):
        row = [f"P{i}\n({xyz[0]:.0f}, {xyz[1]:.0f}) mm"]
        for k in range(1, 6):
            c = N["matrix"][f"{i}-{k}"]
            row.append(f"ToneRMS {c['tone']:.2f} mV\nAveragedBER {sci(c['ber'])}\nGoodput {c['goodput']:.2f} Mb/s")
            fills[(i, k)] = OK_FILL if c["met"] else BAD_FILL
        data.append(row)
    table(s, data, 0.35, 0.75, 12.6, 3.0, widths=[1.6] + [2.2] * 5, size=12, fills=fills)
    picture(s, A / "comm_vs_tone.png", 0.35, 3.95, w=7.6)
    text(s, 8.3, 4.05, 4.75, 3.2, [
        [(f"CombinedCriteriaMet in {N['n_met']}/15 captures: ToneRMS >= {N['met_min_mV']:.2f} mV passes, "
          f"<= {N['fail_max_mV']:.2f} mV fails (grey band)", 14)],
        [("Goodput stays at the nominal 2.27 Mb/s down to ~2 mV, then frames are lost; at 1.10 mV no frame is "
          "decoded", 14)],
        [("Goodput_Mbps (new in the Excel) = correctly decoded bits per second of OFDM slot", 14, {"color": "grey"})],
    ], space_after=8, bullets=(0, 1, 2))


def slide_position(prs):
    s = prs.slides.add_slide(fm.BLANK)
    title(s, "POSITION ESTIMATE", "PositionEstimateComputed = True (5 orientations per position)")
    picture(s, A / "positioning.png", 0.35, 0.85, w=8.4)
    table(s, [["Position", "PositionError_cm"]] + [[f"P{i}", f"{e:.1f}"] for i, e in enumerate(N["pos_err_cm"], 1)],
          9.1, 0.95, 3.9, 1.6, widths=[1.6, 2.3], size=13, head_fills={1: NEW_FILL})
    text(s, 9.0, 2.8, 4.1, 4.3, [
        [("Estimator and calibration of the TIM single-LED paper, unchanged; only A x 1/2 for the 1 Vpp tone", 14)],
        [("ToneRMS follows the model curve over the 5 orientations (fit residual < 0.5 %)", 14)],
        [("The error is a common 3.4-3.9 deg orientation bias of the MTRS (TIM: 3.7 cm with K = 5): the stage "
          "reference must be re-calibrated", 14)],
    ], space_after=8, bullets=(0, 1, 2))


def slide_findings(prs):
    s = prs.slides.add_slide(fm.BLANK)
    title(s, "TWO NEW FINDINGS", "from the same records")
    picture(s, A / "findings.png", 0.6, 0.75, w=12.1)
    r, e = N["ratio"], N["pos_err_ofdm_cm"]
    o = N["outage"][0] if N["outage"] else None
    text(s, 0.6, 5.85, 5.9, 1.6, [
        [("Tone from the OFDM training: ", 14, {"bold": True}),
         (f"the training symbols give the same ToneRMS ({100 * (r[0] - 1):+.1f} % +/- {100 * r[1]:.1f} %), "
          f"no calibration -> same position ({e[0]:.1f} / {e[1]:.1f} / {e[2]:.1f} cm) without the tone slot", 14)]])
    text(s, 6.8, 5.85, 6.2, 1.6, [
        [("Link prediction: ", 14, {"bold": True}),
         (f"position + model predict the SNR at an orientation not yet used within {N['loo_rmse']:.2f} dB "
          f"(no model: {N['loo_base_rmse']:.2f} dB)" + (f"; outage at P{o['site']} {o['angle']} deg anticipated" if o else ""), 14)]])


def slide_directions(prs):
    s = prs.slides.add_slide(fm.BLANK)
    title(s, "POSSIBLE DIRECTIONS", "for discussion")
    table(s, [["Direction", "What it would show", "Change in the ICS", "Measurement"],
              ["A. Short or no tone slot", "Positioning from the OFDM training only; NominalCyclePayload\n"
               f"{N['nominal_cycle']:.2f} -> ~{N['nominal_slot']:.2f} Mb/s (tone = 53 % of the cycle)",
               "Configurable tone slot (0-2 ms); save the channel estimate per frame", "Few positions, 2-3 waveforms"],
              ["B. Orientation chosen from the position", "Predict the best orientation and AveragedBER before rotating; "
               "measured SNR / Goodput gain", "Step 'go to predicted orientation' in the scan", "4-6 positions"],
              ["C. Grid database", "Statistics: tone vs OFDM positioning, link map, Cramer-Rao bound",
               "None (current waveform)", "9-25 positions x 5 orientations after the MTRS re-calibration"],
              ["D. Link margin", "16-QAM / coding where 64-QAM fails; receiver noise (8-bit scope, interference)",
               "qam_order option", "Weak positions"]],
          0.35, 0.8, 12.6, 4.4, widths=[2.4, 4.6, 3.2, 2.4], size=13)
    text(s, 0.35, 5.5, 12.6, 1.6, [
        [("To discuss: ", 16, {"bold": True, "color": "accent"}),
         ("which direction first  -  scope of a paper (A + B: sensing from the communication frame, communication "
          "helped by sensing)  -  who changes what in the ICS  -  timeline", 16)]])


def main():
    prs = Presentation(str(fm.TEMPLATE))
    ids = prs.slides._sldIdLst
    for sid in list(ids):
        prs.part.drop_rel(sid.rId)
        ids.remove(sid)
    fm.BLANK = next(l for l in prs.slide_layouts if l.name == "Blank")
    fm.DATE = DATE
    for make in (slide_title, slide_recorded, slide_scan, slide_position, slide_findings, slide_directions):
        make(prs)
    prs.save(str(OUTPUT))
    print(f"{OUTPUT} ({OUTPUT.stat().st_size / 1e6:.1f} MB)")


CAM_SETUP = HERE.parent / "final_meeting/assets/isac_setup.jpg"
if __name__ == "__main__":
    main()
