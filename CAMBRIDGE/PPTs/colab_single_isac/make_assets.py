"""Figures, Excel and numbers for the meeting with Rizwana (single-LED ISAC, session 23/11/2026).

Run with the isac_colab environment (numpy, scipy, matplotlib, openpyxl):
    ..\\..\\isac_colab\\.venv\\Scripts\\python.exe make_assets.py
Outputs: assets/*.png, assets/numbers.json and ISAC_scan_summary_2026-11-23.xlsx (this folder).
Positioning uses the TIM calibration unchanged, only A scaled by the tone drive (1 Vpp instead of 2 Vpp).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Font, PatternFill  # noqa: E402

# ---- hyperparameters --------------------------------------------------------------------------
HERE = Path(__file__).resolve().parent
CAM = HERE.parents[1]
SESSION = CAM / "isac_colab/data/isac_20261123-192424_grid5x5x1_K5"
EXCEL = HERE / "ISAC_scan_summary_2026-11-23.xlsx"
A_TIM, M_LED, LED = 0.062707, 6.0918, (0.2811, 0.9048, 3.0)    # TIM calibration (tone at 2 Vpp)
DRIVE_RATIO = 1.0 / 2.0                                          # tone 1 Vpp
GEOMETRY = dict(base_height_m=0.858, pd_elevation_m=0.09696, pd_tilt_deg=15.0, mtrs_offset_deg=66.5)
# ------------------------------------------------------------------------------------------------

sys.path[:0] = [str(CAM / "isac_colab"), str(CAM / "demo"), str(CAM / "demo/app")]
from vlp import Lambertian, VLPModel, estimate_position, make_response  # noqa: E402
from geometry import TestbedGeometry  # noqa: E402
import isac  # noqa: E402
from isac import modem, processing  # noqa: E402
from isac.storage import load_capture, load_experiment  # noqa: E402
import csv  # noqa: E402

OUT = HERE / "assets"
OUT.mkdir(exist_ok=True)
plt.rcParams.update({"font.family": "Arial", "font.size": 11, "axes.titlesize": 11, "legend.fontsize": 9.5,
                     "savefig.dpi": 200, "savefig.bbox": "tight", "savefig.pad_inches": 0.03})
COLORS, MARKERS = ["tab:blue", "tab:orange", "tab:green"], ["o", "s", "^"]
geo = TestbedGeometry(**GEOMETRY)
resp = make_response("SQ", 0.61, 1.9, 64.0)
model = VLPModel(led_position=LED, response=resp, emitter=Lambertian(M_LED), A=A_TIM * DRIVE_RATIO)
exp = load_experiment(SESSION)
packet, plan = exp["packet"], exp["plan"]
db = lambda v: 20 * np.log10(v / 1e-3)

# ---- per capture: ICS summary + OFDM-training channel estimate ---------------------------------
x = np.ravel(packet["baseFrame"]).astype(float)
L = int(packet["cfg"]["samplesPerSymbol"])
pad = np.r_[x[-64:], x, x[:64]]
w = modem.resample_matlab(pad, L, 1)[64 * L:64 * L + len(x) * L]
H_TO_TONE = float(np.max(np.abs(w))) / (float(packet["normalizationGain"]) * math.sqrt(2))   # |H| -> tone Vrms
fk = np.asarray(packet["activeFrequencyHz"])
k500 = int(np.argmin(np.abs(fk - 500e3)))

rows = list(csv.DictReader(open(SESSION / "captures.csv", encoding="utf-8")))
caps, sites = [], []
for r in rows:
    cap = load_capture(SESSION, int(r["capture_id"]), exp)
    st = isac.process(cap, exp)
    res, y, fs = st["result"], np.asarray(cap["YData"]), float(cap["FsCapture"])
    Hs = []
    for s, d in zip(res["slotResults"], res["ofdmResults"]):
        if d is None:
            continue
        lo, hi = round(s["decoderCropStart_s"] * fs), round(s["decoderCropEnd_s"] * fs)
        yb = processing._resample(y[lo:hi] - y[lo:hi].mean(), packet["FsBase"], fs)
        Hs += [np.abs(modem.training_fit(yb, int(f["start"]) - 1, packet)[1]) for f in d["frameResults"] if f["accepted"]]
    xyz = (float(r["x_mm"]), float(r["y_mm"]), float(r["z_mm"]))
    if xyz not in sites:
        sites.append(xyz)
    snr = r["snr_comm_dB"]
    caps.append(dict(cid=int(r["capture_id"]), site=sites.index(xyz) + 1, xyz=xyz, angle=round(float(r["angle_deg"])),
                     summary=st["summary"], goodput=float(r["goodput_Mbps"]), snr=float(snr) if snr else np.nan,
                     tone=st["summary"]["ToneRMS_mV"] / 1e3,
                     tone_ofdm=float(np.mean(Hs, axis=0)[k500]) * H_TO_TONE if Hs else np.nan,
                     slots=res["slotResults"], y=y, fs=fs))
for c in caps:
    c["orientation"] = sorted({d["angle"] for d in caps if d["site"] == c["site"]}).index(c["angle"]) + 1


# ---- positioning (tone, OFDM training) and leave-one-orientation-out link prediction -----------
def locate(sel, key):
    sel = [c for c in sel if np.isfinite(c[key])]
    n = geo.normals([c["angle"] for c in sel])
    est = estimate_position("NLS", np.array([c[key] for c in sel]), n, model, 3)
    return est, len(sel)


pos = {}
for i, xyz in enumerate(sites, 1):
    sel = sorted([c for c in caps if c["site"] == i], key=lambda c: c["angle"])
    truth = geo.pd_position(xyz)
    p = dict(xyz=xyz, truth=truth, angles=[c["angle"] for c in sel], rss=[c["tone"] for c in sel])
    for key in ("tone", "tone_ofdm"):
        est, k = locate(sel, key)
        p[key] = dict(est=est.position, err=float(np.linalg.norm(est.position - truth)), K=k, obj=est)
    pos[i] = p

loo = []
for i in pos:
    sel = sorted([c for c in caps if c["site"] == i], key=lambda c: c["angle"])
    for held in sel:
        train = [c for c in sel if c is not held and np.isfinite(c["tone_ofdm"]) and np.isfinite(c["snr"])]
        est, _ = locate(train, "tone_ofdm")
        rss = float(est.amplitude * resp.value(geo.normals([held["angle"]]) @ est.direction)[0])
        off = np.mean([c["snr"] - db(c["tone_ofdm"]) for c in train])
        loo.append(dict(site=i, angle=held["angle"], meas=held["snr"], pred=db(rss) + off,
                        base=np.mean([c["snr"] for c in train])))
ok = [r for r in loo if np.isfinite(r["meas"])]
rmse = lambda e: float(np.sqrt(np.mean(np.square(e))))
N = dict(
    n_caps=len(caps), n_sites=len(sites), angles=sorted({c["angle"] for c in caps}),
    pos_err_cm=[100 * pos[i]["tone"]["err"] for i in pos], pos_err_ofdm_cm=[100 * pos[i]["tone_ofdm"]["err"] for i in pos],
    K_ofdm=[pos[i]["tone_ofdm"]["K"] for i in pos],
    ratio=[float(np.nanmean([c["tone_ofdm"] / c["tone"] for c in caps])), float(np.nanstd([c["tone_ofdm"] / c["tone"] for c in caps], ddof=1))],
    loo_rmse=rmse([r["pred"] - r["meas"] for r in ok]), loo_base_rmse=rmse([r["base"] - r["meas"] for r in ok]),
    loo_max=float(np.max(np.abs([r["pred"] - r["meas"] for r in ok]))),
    outage=[dict(site=r["site"], angle=r["angle"], pred=r["pred"]) for r in loo if not np.isfinite(r["meas"])],
    n_met=sum(bool(c["summary"]["CombinedCriteriaMet"]) for c in caps),
    met_min_mV=min(c["tone"] * 1e3 for c in caps if c["summary"]["CombinedCriteriaMet"]),
    fail_max_mV=max(c["tone"] * 1e3 for c in caps if not c["summary"]["CombinedCriteriaMet"]),
    nominal_slot=plan["nominalPayloadRate_bps"] / 1e6, nominal_cycle=plan["nominalCyclePayloadRate_bps"] / 1e6,
    tone_ms=plan["toneDuration_s"] * 1e3, ofdm_ms=plan["communicationDuration_s"] * 1e3, cycle_ms=plan["cycleDuration_s"] * 1e3,
    matrix={f"{c['site']}-{c['orientation']}": dict(tone=c["tone"] * 1e3, ber=c["summary"]["AveragedBER"],
                                                    ober=c["summary"]["OriginalBER"], goodput=c["goodput"],
                                                    frames=f"{c['summary']['AcceptedFrames']}/{c['summary']['AcceptedFrames'] + c['summary']['RejectedFrames']}",
                                                    met=bool(c["summary"]["CombinedCriteriaMet"])) for c in caps},
    sites_mm=sites)
json.dump(N, open(OUT / "numbers.json", "w"), indent=1, default=float)
print(json.dumps({k: v for k, v in N.items() if k != "matrix"}, default=float))

# ---- figures ------------------------------------------------------------------------------------
c = max(caps, key=lambda c: c["tone"])                              # record of the strongest pose
y, fs = (c["y"] - c["y"].mean()) * 1e3, c["fs"]
blk = 400
env = y[: len(y) // blk * blk].reshape(-1, blk)
t = (np.arange(env.shape[0]) + 0.5) * blk / fs * 1e3
fig, ax = plt.subplots(figsize=(7.5, 2.3))
for s in c["slots"]:
    ax.axvspan(s["toneStart_s"] * 1e3, s["toneEnd_s"] * 1e3, color="#2E7D32", alpha=0.15, lw=0)
    if s.get("communicationEnd_s") is not None and np.isfinite(s.get("communicationEnd_s", np.nan)):
        ax.axvspan(s["communicationStart_s"] * 1e3, s["communicationEnd_s"] * 1e3, color="#1F5F99", alpha=0.15, lw=0)
ax.fill_between(t, env.min(1), env.max(1), color="0.25", lw=0)
ax.set(xlabel="Time in the 100 ms record [ms]", ylabel="PD signal [mV]", xlim=(0, 100))
ax.text(0.01, 0.97, f"tone 500 kHz ({N['tone_ms']:.0f} ms)", color="#2E7D32", transform=ax.transAxes, va="top", fontsize=10)
ax.text(0.30, 0.97, f"OFDM slot ({N['ofdm_ms']:.2f} ms, 15 frames, 64-QAM)", color="#1F5F99", transform=ax.transAxes, va="top", fontsize=10)
fig.savefig(OUT / "record.png")
plt.close(fig)

fig, ax = plt.subplots(figsize=(3.2, 3.2))
ax.plot(LED[0], LED[1], "*", color="gold", mec="k", ms=15)
ax.text(LED[0] + 0.06, LED[1] - 0.02, "LED (3.0 m)", fontsize=10)
for i, xyz in enumerate(sites):
    ax.plot(xyz[0] / 1e3, xyz[1] / 1e3, MARKERS[i], color=COLORS[i], ms=9)
    ax.text(xyz[0] / 1e3 + 0.05, xyz[1] / 1e3 + 0.04, f"P{i+1}", color=COLORS[i], fontsize=11, weight="bold")
ax.set(xlim=(0, 1.4), ylim=(0, 1.4), aspect="equal", xlabel="X [m]", ylabel="Y [m]")
ax.grid(alpha=0.3)
fig.savefig(OUT / "sites.png")
plt.close(fig)

fig, ax = plt.subplots(1, 2, figsize=(7.6, 2.9))
for i in pos:
    sel = [c for c in caps if c["site"] == i]
    ax[0].semilogy([c["tone"] * 1e3 for c in sel], [c["summary"]["AveragedBER"] if c["summary"]["AveragedBER"] > 0 else np.nan for c in sel],
                   MARKERS[i - 1], color=COLORS[i - 1], ms=6, label=f"P{i}")
    ax[0].semilogy([c["tone"] * 1e3 for c in sel], [c["summary"]["OriginalBER"] for c in sel], MARKERS[i - 1], color=COLORS[i - 1], ms=6, mfc="none")
    ax[1].plot([c["tone"] * 1e3 for c in sel], [c["goodput"] for c in sel], MARKERS[i - 1], color=COLORS[i - 1], ms=6)
ax[0].axhline(1e-3, color="0.4", ls=":", lw=1)
ax[0].plot([], [], "o", color="0.4", mfc="none", label="OriginalBER")
ax[0].plot([], [], "o", color="0.4", label="AveragedBER")
ax[0].set(xlabel="ToneRMS [mV]", ylabel="BER (64-QAM)", ylim=(5e-6, 0.2))
ax[0].legend(loc="upper right", ncol=2, fontsize=8.5)
ax[1].axhline(N["nominal_slot"], color="0.4", ls=":", lw=1)
ax[1].text(1.0, N["nominal_slot"] + 0.06, f"NominalOFDMslotPayload {N['nominal_slot']:.2f} Mb/s", fontsize=8.5, color="0.3")
ax[1].set(xlabel="ToneRMS [mV]", ylabel="Goodput [Mb/s]", ylim=(-0.1, 2.6))
for a in ax:
    a.grid(alpha=0.3, which="both")
    a.axvspan(N["fail_max_mV"], N["met_min_mV"], color="0.85", lw=0)
fig.tight_layout()
fig.savefig(OUT / "comm_vs_tone.png")
plt.close(fig)

fig, ax = plt.subplots(1, 2, figsize=(7.8, 3.1), gridspec_kw={"width_ratios": [1, 1.3]})
a = ax[0]
a.plot(LED[0], LED[1], "*", color="gold", mec="k", ms=13)
for i in pos:
    tr, es = pos[i]["truth"], pos[i]["tone"]["est"]
    a.plot(tr[0], tr[1], MARKERS[i - 1], color=COLORS[i - 1], mfc="none", ms=9)
    a.plot(es[0], es[1], MARKERS[i - 1], color=COLORS[i - 1], ms=6)
    a.annotate("", xy=es[:2], xytext=tr[:2], arrowprops=dict(arrowstyle="->", color=COLORS[i - 1]))
    a.text(tr[0] + 0.04, tr[1] + 0.04, f"P{i}", color=COLORS[i - 1], weight="bold")
a.plot([], [], "o", color="0.3", mfc="none", label="true")
a.plot([], [], "o", color="0.3", label="estimate")
a.set(xlim=(0.15, 1.45), ylim=(-0.05, 1.05), aspect="equal", xlabel="X [m]", ylabel="Y [m]")
a.legend(loc="upper right", fontsize=9)
a.grid(alpha=0.3)
a = ax[1]
th = np.linspace(0, 360, 361)
for i in pos:
    e = pos[i]["tone"]["obj"]
    a.plot(th, 1e3 * e.amplitude * resp.value(geo.normals(th) @ e.direction), "-", color=COLORS[i - 1], lw=1, alpha=0.7)
    a.plot(pos[i]["angles"], 1e3 * np.array(pos[i]["rss"]), MARKERS[i - 1], color=COLORS[i - 1], ms=6, label=f"P{i}")
a.set(xlabel="Orientation (MTRS angle) [deg]", ylabel="ToneRMS [mV]", xlim=(0, 360), xticks=range(0, 361, 72))
a.legend(loc="lower left", fontsize=9)
a.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(OUT / "positioning.png")
plt.close(fig)

fig, ax = plt.subplots(1, 2, figsize=(8.2, 3.3))
a = ax[0]
for c in caps:
    if np.isfinite(c["tone_ofdm"]):
        a.plot(c["tone"] * 1e3, c["tone_ofdm"] * 1e3, MARKERS[c["site"] - 1], color=COLORS[c["site"] - 1], ms=6)
a.plot([1, 4.2], [1, 4.2], "k--", lw=1)
a.set(xlabel="ToneRMS from the 500 kHz tone [mV]", ylabel="ToneRMS from OFDM training [mV]", xlim=(1, 4.2), ylim=(1, 4.2), aspect="equal")
a.set_title("(a) Same RSS without the tone", loc="left")
a.grid(alpha=0.3)
a = ax[1]
for r in ok:
    a.plot(r["meas"], r["pred"], MARKERS[r["site"] - 1], color=COLORS[r["site"] - 1], ms=6)
    a.plot(r["meas"], r["base"], MARKERS[r["site"] - 1], color="0.6", ms=6, mfc="none")
lim = (13, 25)
a.plot(lim, lim, "k--", lw=1)
a.fill_between(lim, [lim[0] - 1, lim[1] - 1], [lim[0] + 1, lim[1] + 1], color="0.88", lw=0)
a.plot([], [], "o", color="tab:blue", ms=6, label=f"position + model ({N['loo_rmse']:.2f} dB)")
a.plot([], [], "o", color="0.6", ms=6, mfc="none", label=f"no model ({N['loo_base_rmse']:.2f} dB)")
for o in N["outage"]:
    a.axhline(o["pred"], color="tab:red", ls=":", lw=1)
    a.text(13.2, o["pred"] + 0.3, f"P{o['site']} {o['angle']}°: predicted {o['pred']:.1f} dB, no frame", color="tab:red", fontsize=8.5)
a.set(xlabel="Measured SNR, held-out orientation [dB]", ylabel="Predicted SNR [dB]", xlim=lim, ylim=lim)
a.set_title("(b) Link SNR at an unvisited orientation", loc="left")
a.legend(loc="upper left", fontsize=9)
a.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(OUT / "findings.png")
plt.close(fig)

# ---- Excel: Rizwana's summary.csv / scan_summary.csv columns + two new metrics ------------------
ICS = ["CapturedAt", "Orientation", "AnalysisOK", "ToneAvailable", "ToneRMS_mV", "Observation_ms", "OriginalBER",
       "TrainingAverageAvailable", "AveragedBER", "OFDMTargetMet", "AcceptedFrames", "RejectedFrames", "DecodedBits",
       "CombinedCriteriaMet", "NominalOFDMslotPayload_Mbps", "NominalCyclePayload_Mbps", "PositionEstimateComputed"]
POSE = ["Position", "X_mm", "Y_mm", "Z_mm", "MTRSangle_deg"]
NEW = ["Goodput_Mbps", "PositionError_cm"]
FMT = {"ToneRMS_mV": "0.000", "OriginalBER": "0.0E+00", "AveragedBER": "0.0E+00", "Observation_ms": "0.0",
       "NominalOFDMslotPayload_Mbps": "0.000", "NominalCyclePayload_Mbps": "0.000", "Goodput_Mbps": "0.000",
       "PositionError_cm": "0.0", "FittedToneRMS_mV": "0.000", "AveragedOFDM_BER": "0.0E+00"}
HEAD = PatternFill("solid", fgColor="1F4E79")
HEAD_NEW = PatternFill("solid", fgColor="C55A11")
OK_FILL, BAD_FILL = PatternFill("solid", fgColor="E2EFDA"), PatternFill("solid", fgColor="FCE4D6")


def sheet(ws, header, data, new=()):
    ws.append(header)
    for j, h in enumerate(header, 1):
        cell = ws.cell(1, j)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = HEAD_NEW if h in new else HEAD
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[cell.column_letter].width = max(11, min(len(h) + 2, 30))
    for row in data:
        ws.append([None if isinstance(v, float) and not np.isfinite(v) else v for v in row])
    for j, h in enumerate(header, 1):
        for i in range(2, len(data) + 2):
            cell = ws.cell(i, j)
            cell.number_format = FMT.get(h, "General")
            cell.alignment = Alignment(horizontal="center")
            if h == "CombinedCriteriaMet":
                cell.fill = OK_FILL if cell.value else BAD_FILL
    ws.freeze_panes = "B2"
    ws.row_dimensions[1].height = 32


wb = Workbook()
ws = wb.active
ws.title = "summary"
order = sorted(caps, key=lambda c: (c["site"], c["orientation"]))
data = []
for c in order:
    s = dict(c["summary"], Orientation=c["orientation"], PositionEstimateComputed=True)
    data.append([f"P{c['site']}", *c["xyz"], c["angle"]] + [s[k] for k in ICS] + [c["goodput"], N["pos_err_cm"][c["site"] - 1]])
sheet(ws, POSE + ICS + NEW, data, NEW)
ws2 = wb.create_sheet("scan_summary")
sheet(ws2, ["Position", "Orientation", "MTRSangle_deg", "FittedToneRMS_mV", "AveragedOFDM_BER", "Goodput_Mbps"],
      [[f"P{c['site']}", c["orientation"], c["angle"], c["summary"]["ToneRMS_mV"], c["summary"]["AveragedBER"], c["goodput"]]
       for c in order], ("Goodput_Mbps",))
ws3 = wb.create_sheet("position_estimate")
sheet(ws3, ["Position", "X_mm", "Y_mm", "Z_mm", "PD_true_X_m", "PD_true_Y_m", "PD_true_Z_m", "PD_est_X_m", "PD_est_Y_m",
            "PD_est_Z_m", "PositionError_cm"],
      [[f"P{i}", *pos[i]["xyz"], *np.round(pos[i]["truth"], 4).tolist(), *np.round(pos[i]["tone"]["est"], 4).tolist(),
        100 * pos[i]["tone"]["err"]] for i in pos], ("PositionError_cm",))
ws4 = wb.create_sheet("notes")
notes = [
    ("Session", "isac_20261123-192424: 3 positions x 5 orientations, gantry z = 200 mm, PD on the MTRS (15 deg adapter)"),
    ("Waveform", f"ICS defaults: tone 500 kHz 1 Vpp ({N['tone_ms']:.0f} ms slot, 10 ms observation) + OFDM slot "
                 f"{N['ofdm_ms']:.2f} ms (15 frames, 64-QAM, 33 carriers); cycle {N['cycle_ms']:.2f} ms; 100 ms records"),
    ("Columns", "Blue headers: same names and meaning as the ICS summary.csv / scan_summary.csv. Orange headers: new."),
    ("Orientation", "Index 1-5 of the MTRS angle at each position (65, 137, 209, 281, 353 deg)"),
    ("Goodput_Mbps", "NEW. Correctly decoded payload bits per second of OFDM slot (rejected frames count as 0); "
                     "equals NominalOFDMslotPayload_Mbps when error-free"),
    ("PositionError_cm", "NEW. 3-D error of the position estimated from the 5 ToneRMS_mV of the position (one value per "
                         "position): TIM single-LED estimator and calibration, unchanged except A x 1/2 for the 1 Vpp tone"),
    ("PositionEstimateComputed", "True: the position is now estimated from the five orientations (no longer a dummy)"),
]
for row in notes:
    ws4.append(row)
ws4.column_dimensions["A"].width, ws4.column_dimensions["B"].width = 26, 120
for r in ws4.iter_rows(min_col=1, max_col=1):
    r[0].font = Font(bold=True)
wb.save(EXCEL)
print("saved", EXCEL)
