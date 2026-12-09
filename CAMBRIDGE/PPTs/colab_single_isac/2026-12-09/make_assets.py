"""Figures and numbers for the meeting with Rizwana of 09/12/2026 (Tx amplifier, next test, ML correction).

Run with the isac_colab environment (numpy, scipy, matplotlib), from this folder:
    ..\\..\\..\\isac_colab\\.venv\\Scripts\\python.exe make_assets.py
Outputs: assets/fig_amp.png, fig_bitload.png, fig_d2_errors.png, fig_bound.png and assets/numbers.json.
Same computations as CAMBRIDGE/analysis/ISAC_single_LED/amp_analysis.py and bitload.py (Tx-amplifier test of
27/11/2026) and as the TIM manuscript (D2 grid / D3 live test, figures/grid_results.mat, random_results.mat).
"""
import csv
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import scipy.io as sio
from scipy.signal import welch
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# ---- hyperparameters --------------------------------------------------------------------------
HERE = Path(__file__).resolve().parent
CAM = HERE.parents[2]                                               # CAMBRIDGE/
D = CAM / "isac_colab/data"
S_NOAMP = "isac_20261127-152004_grid5x5x1_K5"                       # 27/11, no amplifier
S_AMP = "isac_20261127-162144_grid5x5x1_K5"                         # 27/11, amplifier + attenuator, AWG 1 Vpp
CAP_NOAMP, CAP_AMP = 3, 1                                           # same pose (1000, 1000, 200) mm, 65 deg
GAP_DB, BMAX = 5.5, 10                                              # uncoded QAM at BER ~1e-3, up to 1024-QAM
AMP_GAIN_DB, AMP_P1DB_DBM, ATT_DB = 29.0, 25.0, 10.0                # SHF S126A; attenuator value to be confirmed
AWG_REF_VPP = 1.0                                                   # no-amplifier reference drive (23/11, 27/11)
SWEEP_VPP = [0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40]
LAST_TEST_TONE_GAIN_DB = 11.7                                       # measured on 27/11 (amp_analysis.py)
MANUSCRIPT = CAM / "manuscript/figures"
KNN = 5                                                             # D2 residuals -> D3 (inverse-distance)
# ------------------------------------------------------------------------------------------------

sys.path.insert(0, str(CAM / "isac_colab"))
import isac  # noqa: E402
from isac.storage import load_capture, load_experiment  # noqa: E402

OUT = HERE / "assets"
OUT.mkdir(exist_ok=True)
plt.rcParams.update({"font.family": "Arial", "font.size": 10.5, "axes.titlesize": 10.5, "legend.fontsize": 9,
                     "axes.linewidth": 0.8, "xtick.direction": "in", "ytick.direction": "in",
                     "legend.frameon": True, "legend.framealpha": 1.0, "legend.edgecolor": "#BFBFBF",
                     "legend.fancybox": False, "savefig.dpi": 250, "savefig.bbox": "tight",
                     "savefig.pad_inches": 0.03})
BLUE, ORANGE, GREY = "#0072BD", "#D95319", "#7F7F7F"
N = {}


def dbm(vpp):
    """Power of a sine of vpp (peak to peak) into 50 ohm."""
    return 10 * math.log10((vpp / (2 * math.sqrt(2))) ** 2 / 50 / 1e-3)


# ---- one capture: tone-window and OFDM-slot spectra, per-carrier SNR, constellation -------------
def capture(session, cid):
    e = load_experiment(D / session)
    p = e["packet"]
    cap = load_capture(D / session, cid, e)
    st = isac.process(cap, e)
    r, y, fs = st["result"], np.asarray(cap["YData"], float), float(cap["FsCapture"])
    Pt, Po = [], []
    for t in r["toneResults"]:
        if t["accepted"]:
            a = round(t["windowStart_s"] * fs)
            f, P = welch(y[a:a + round(t["windowDuration_s"] * fs)], fs, nperseg=4096)
            Pt.append(P)
    for s in r["slotResults"]:
        if s.get("communicationEnd_s") and np.isfinite(s["communicationEnd_s"]):
            a, b = round((s["communicationStart_s"] + 3e-4) * fs), round((s["communicationEnd_s"] - 3e-4) * fs)
            f, P = welch(y[a:b], fs, nperseg=4096)
            Po.append(P)
    Pt, Po = np.mean(Pt, 0), np.mean(Po, 0)
    fk = np.asarray(p["activeFrequencyHz"])
    err = [d["perCarrierEVM"] ** 2 for d in r["ofdmResults"] if d is not None and len(d.get("perCarrierEVM", []))]
    snr_evm = -10 * np.log10(np.mean(err, axis=0))
    nk = np.array([np.median(Pt[(np.abs(f - x) < 12e3) & (np.abs(f - 500e3) > 20e3)]) if abs(x - 500e3) > 20e3
                   else np.nan for x in fk])
    nk = np.where(np.isfinite(nk), nk, np.interp(fk, fk[np.isfinite(nk)], nk[np.isfinite(nk)]))
    sk = np.array([np.mean(Po[np.abs(f - x) < 7.6e3]) for x in fk])
    snr_noise = 10 * np.log10(np.maximum(sk - nk, 1e-30) / nk)
    plan = e["plan"]
    tframe = plan.get("frameDuration_s") or 1584 / plan["nominalPayloadRate_bps"]
    return dict(f=f, Pt=Pt, fk=fk, snr_evm=snr_evm, snr_noise=snr_noise, nsym=int(p["cfg"]["nPayload"]),
                tframe=tframe, z=np.asarray(r.get("equalizedPayload", [])).ravel(),
                ideal=np.asarray(p["payloadSymbols"]).ravel(), qam=p["payloadQAM"],
                ber=st["summary"]["OriginalBER"])


def diag(session, cid):
    """As amp_analysis.analyse: harmonics by LS fit on the tone windows, in-band SNR (noise only and EVM), BER."""
    e = load_experiment(D / session)
    cap = load_capture(D / session, cid, e)
    st = isac.process(cap, e)
    r, y, fs = st["result"], np.asarray(cap["YData"], float), float(cap["FsCapture"])
    harm, Pt, Po = [], [], []
    for t in r["toneResults"]:
        if not t["accepted"]:
            continue
        a = round(t["windowStart_s"] * fs)
        seg = y[a:a + round(t["windowDuration_s"] * fs)]
        tt = np.arange(seg.size) / fs
        cols = [np.ones_like(tt)] + [g(2 * np.pi * k * 500e3 * tt) for k in range(1, 6) for g in (np.cos, np.sin)]
        c = np.linalg.lstsq(np.column_stack(cols), seg, rcond=None)[0]
        harm.append([math.hypot(c[2 * k - 1], c[2 * k]) for k in range(1, 6)])
        f, P = welch(seg, fs, nperseg=4096)
        Pt.append(P)
    for s in r["slotResults"]:
        if s.get("communicationEnd_s") and np.isfinite(s["communicationEnd_s"]):
            a, b = round((s["communicationStart_s"] + 3e-4) * fs), round((s["communicationEnd_s"] - 3e-4) * fs)
            f, P = welch(y[a:b], fs, nperseg=4096)
            Po.append(P)
    harm, Pt, Po = np.mean(harm, 0), np.mean(Pt, 0), np.mean(Po, 0)
    df = f[1] - f[0]
    m = (f >= 305e3) & (f <= 794e3)
    inb = float(np.sum(Po[m]) * df)
    n_in = float(np.sum(Pt[m & (np.abs(f - 500e3) > 25e3)]) * df) * (489 / (489 - 50))
    row = next(q for q in csv.DictReader(open(D / session / "captures.csv", encoding="utf-8"))
               if int(q["capture_id"]) == cid)
    return dict(h2_dBc=20 * math.log10(harm[1] / harm[0]), h3_dBc=20 * math.log10(harm[2] / harm[0]),
                tone_mV=harm[0] / math.sqrt(2) * 1e3, snr_noise_dB=10 * math.log10((inb - n_in) / n_in),
                snr_evm_dB=float(row["snr_comm_dB"]), snr_pilot_dB=float(row["snr_pilot_dB"]),
                ber=st["summary"]["OriginalBER"])


def rate(snr_db, c):
    b = np.clip(np.floor(np.log2(1 + 10 ** ((np.asarray(snr_db) - GAP_DB) / 10))), 0, BMAX)
    return b.sum() * c["nsym"] / c["tframe"] / 1e6, b


c0, c1 = capture(S_NOAMP, CAP_NOAMP), capture(S_AMP, CAP_AMP)
fixed64 = 6 * len(c0["fk"]) * c0["nsym"] / c0["tframe"] / 1e6


def harmonics_dbc(c):
    """Peak of each harmonic of 500 kHz relative to the fundamental (tone windows)."""
    pk = [np.max(c["Pt"][np.abs(c["f"] - k * 500e3) < 10e3]) for k in range(1, 6)]
    return [10 * math.log10(v / pk[0]) for v in pk[1:]]


d0, d1 = diag(S_NOAMP, CAP_NOAMP), diag(S_AMP, CAP_AMP)
N["diag"] = dict(noamp=d0, amp=d1, tone_gain_dB=20 * math.log10(d1["tone_mV"] / d0["tone_mV"]),
                 expected_gain_dB=AMP_GAIN_DB - ATT_DB)
N["amp"] = dict(h_noamp_dBc=harmonics_dbc(c0), h_amp_dBc=harmonics_dbc(c1), ber_noamp=c0["ber"], ber_amp=c1["ber"],
                snr_evm_noamp=[float(c0["snr_evm"].min()), float(c0["snr_evm"].max())],
                snr_evm_amp=[float(c1["snr_evm"].min()), float(c1["snr_evm"].max())],
                snr_noise_amp=[float(c1["snr_noise"].min()), float(c1["snr_noise"].max())])

# ---- figure: harmonics + constellations ---------------------------------------------------------
fig = plt.figure(figsize=(7.7, 2.75))
gs = fig.add_gridspec(1, 3, width_ratios=[2.3, 1, 1], wspace=0.12)
ax = fig.add_subplot(gs[0])
for c, col, lab in ((c0, BLUE, "No amplifier"), (c1, ORANGE, "Amplifier, AWG 1 Vpp")):
    m = c["f"] <= 2.25e6
    ref = np.max(c["Pt"][np.abs(c["f"] - 500e3) < 10e3])
    ax.plot(c["f"][m] / 1e6, 10 * np.log10(c["Pt"][m] / ref), color=col, lw=0.9, label=lab)
for k in range(2, 5):
    ax.text(k * 0.5, 3, f"H{k}", ha="center", va="bottom", fontsize=9, color=GREY)
ax.set_xlim(0, 2.25)
ax.set_ylim(-85, 12)
ax.set_xlabel("Frequency (MHz)")
ax.set_ylabel("Pilot-slot spectrum (dBc)")
ax.grid(True, alpha=0.3)
ax.legend(loc="lower left", bbox_to_anchor=(0.0, 0.0))
for i, (c, title) in enumerate(((c0, "No amplifier"), (c1, "Amplifier, 1 Vpp"))):
    a = fig.add_subplot(gs[i + 1])
    a.plot(c["ideal"].real, c["ideal"].imag, "+", color="0.65", ms=4)
    a.plot(c["z"].real, c["z"].imag, ".", color=BLUE if i == 0 else ORANGE, ms=1.6)
    lim = 1.25 * np.max(np.abs(c["ideal"].real))
    a.set_xlim(-lim, lim)
    a.set_ylim(-lim, lim)
    a.set_aspect("equal", adjustable="box")
    a.set_xticks([])
    a.set_yticks([])
    a.set_title(f"{title}\nSNR from EVM {np.mean(c['snr_evm']):.0f} dB", fontsize=9.5)
fig.savefig(OUT / "fig_amp.png")
plt.close(fig)

# ---- figure: per-carrier SNR and bit-loading rate vs SNR gain -----------------------------------
gains = np.linspace(-3, 20, 231)
rates = np.array([rate(c0["snr_evm"] + g, c0)[0] for g in gains])
sweep = []
for v in SWEEP_VPP:
    out = dbm(v) + AMP_GAIN_DB
    g = out - ATT_DB - dbm(AWG_REF_VPP)
    sweep.append(dict(vpp=v, awg_dBm=dbm(v), amp_out_dBm=out, led_dBm=out - ATT_DB, gain_dB=g,
                      margin_dB=AMP_P1DB_DBM - out, rate=rate(c0["snr_evm"] + g, c0)[0],
                      bits=[int(x) for x in (rate(c0["snr_evm"] + g, c0)[1].min(), rate(c0["snr_evm"] + g, c0)[1].max())]))
N["sweep"] = sweep
N["bitload"] = dict(fixed64=fixed64, now=rate(c0["snr_evm"], c0)[0], now_noise=rate(c0["snr_noise"], c0)[0],
                    amp_noise=rate(c1["snr_noise"], c0)[0], ref_dBm=dbm(AWG_REF_VPP),
                    last_test_led_dBm=dbm(AWG_REF_VPP) + LAST_TEST_TONE_GAIN_DB)

fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.7, 3.6), gridspec_kw=dict(width_ratios=[1, 1.05], wspace=0.5))
fk = c0["fk"] / 1e3
a1.plot(fk, c1["snr_noise"], "^-", color=ORANGE, ms=3, lw=0.9, mfc="none")
a1.plot(fk, c0["snr_evm"], "o-", color=BLUE, ms=3, lw=0.9)
a1.plot(fk, c1["snr_evm"], "s-", color=ORANGE, ms=3, lw=0.9)
a1.text(fk[0], 45.5, "Amplifier, noise only", fontsize=8.5, color=ORANGE)
a1.text(fk[0], 26.8, "No amplifier (EVM)", fontsize=8.5, color=BLUE)
a1.text(fk[0], 4.6, "Amplifier, 1 Vpp (EVM)", fontsize=8.5, color=ORANGE)
for b, lab in ((6, "64-QAM"), (8, "256-QAM"), (10, "1024-QAM")):
    th = GAP_DB + 10 * math.log10(2 ** b - 1)
    a1.axhline(th, color=GREY, lw=0.7, ls="--")
    a1.text(1.02, th, lab, va="center", ha="left", fontsize=8.5, color=GREY, transform=a1.get_yaxis_transform(),
            clip_on=False)
a1.set_xlim(fk[0] - 10, fk[-1] + 10)
a1.set_ylim(3, 49)
a1.set_xlabel("Subcarrier frequency (kHz)")
a1.set_ylabel("Per-carrier SNR (dB)")
a1.grid(True, alpha=0.3)
a2.plot(gains, rates, color=BLUE, lw=1.4, label="Adaptive bit loading")
a2.axhline(fixed64, color=GREY, lw=1.1, ls="--", label="Fixed 64-QAM")
comp = AMP_P1DB_DBM - ATT_DB - dbm(AWG_REF_VPP)
a2.axvspan(comp, gains[-1], color="0.92", lw=0)
a2.text(comp + 0.4, 4.08, "above P1dB", fontsize=8.5, color=GREY, va="bottom")
for s in sweep:
    if s["vpp"] in (0.1, 0.2, 0.3, 0.4):
        low = s["vpp"] < 0.15
        a2.plot(s["gain_dB"], s["rate"], "o", color=BLUE, ms=4)
        a2.annotate(f"{s['vpp']:.1f} Vpp", (s["gain_dB"], s["rate"]), xytext=(6, -11) if low else (-4, 7),
                    textcoords="offset points", fontsize=8.5, ha="left" if low else "right")
a2.set_xlim(gains[0], gains[-1])
a2.set_ylim(1.0, 4.4)
a2.set_xlabel("SNR gain over the no-amplifier link (dB)")
a2.set_ylabel("Payload rate (Mb/s)")
a2.grid(True, alpha=0.3)
a2.legend(loc="lower right", fontsize=8.5)
fig.savefig(OUT / "fig_bitload.png")
plt.close(fig)

# ---- TIM data: systematic error of D2, D2 residuals applied to the live test D3 ------------------
g = sio.loadmat(MANUSCRIPT / "grid_results.mat", squeeze_me=True, struct_as_record=False)
r = sio.loadmat(MANUSCRIPT / "random_results.mat", squeeze_me=True, struct_as_record=False)
T2, P2, xy2, z2 = g["D"].truth.T, g["Ef"].r.T, g["D"].xy_mm.T, g["D"].z_mm
e2 = P2 - T2
cols = {}
for i, k in enumerate(map(tuple, np.round(xy2))):
    cols.setdefault(k, []).append(i)
left = sum(np.sum((e2[v] - e2[v].mean(0)) ** 2) for v in cols.values()) / np.sum(e2 ** 2)
T3, P3 = r["D"].truth.T, r["E"].r.T
corr = []
for p in P3:
    d = np.linalg.norm(P2 - p, axis=1)
    j = np.argsort(d)[:KNN]
    w = 1 / np.maximum(d[j], 1e-3)
    corr.append(p - (w[:, None] * e2[j]).sum(0) / w.sum())
e3, e3c = np.linalg.norm(P3 - T3, axis=1) * 100, np.linalg.norm(np.array(corr) - T3, axis=1) * 100
p90 = lambda v: float(np.percentile(v, 90, method="hazen"))
N["tim"] = dict(d2_mean=float(np.linalg.norm(e2, axis=1).mean() * 100), d2_systematic_pct=100 * (1 - left),
                d3_mean=float(e3.mean()), d3_p90=p90(e3), d3_knn_mean=float(e3c.mean()), d3_knn_p90=p90(e3c),
                knn=KNN, n_d2=len(P2), n_d3=len(P3))

fig, ax = plt.subplots(figsize=(4.0, 3.75))
scale = 10.0
cmap = plt.get_cmap("viridis")
levels = sorted(set(np.round(z2).astype(int)))
for i in range(len(P2)):
    lv = levels.index(int(round(z2[i])))
    ax.annotate("", xy=(T2[i, 0] + scale * e2[i, 0], T2[i, 1] + scale * e2[i, 1]), xytext=(T2[i, 0], T2[i, 1]),
                arrowprops=dict(arrowstyle="-|>", lw=0.9, color=cmap(lv / (len(levels) - 1)), mutation_scale=7))
ax.plot(T2[:, 0], T2[:, 1], ".", color="k", ms=2.5)
led = g["cfg"].led_xy_mm / 1e3
ax.plot(led[0], led[1], "*", color="#E3A600", ms=11, mec="k", mew=0.5)
ax.text(led[0], led[1] - 0.06, "LED", fontsize=9, ha="center", va="top")
for lv, zz in enumerate(levels):
    ax.plot([], [], "-", color=cmap(lv / (len(levels) - 1)), lw=1.5, label=f"z = {zz} mm")
ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=8.5, title="Gantry height", title_fontsize=8.5)
ax.annotate("", xy=(0.10, 1.39), xytext=(0.0, 1.39), arrowprops=dict(arrowstyle="-|>", lw=0.9, color="k",
                                                                      mutation_scale=7))
ax.text(0.13, 1.39, "1 cm", fontsize=8.5, ha="left", va="center")
ax.set_xlim(-0.05, 1.45)
ax.set_ylim(-0.12, 1.45)
ax.set_aspect("equal")
ax.set_xlabel("x (m)")
ax.set_ylabel("y (m)")
ax.set_title(f"Horizontal error at the {len(P2)} grid positions (arrows x{scale:.0f})", fontsize=9.5)
fig.savefig(OUT / "fig_d2_errors.png")
plt.close(fig)

subprocess.run(["pdftoppm", "-r", "450", "-png", "-singlefile", str(MANUSCRIPT / "fig_bound.pdf"),
                str(OUT / "fig_bound")], check=True)

json.dump(N, open(OUT / "numbers.json", "w"), indent=1)
print(json.dumps(N, indent=1))
