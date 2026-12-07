"""Effect of the Tx amplifier (27/11/2026): distortion diagnosis on the raw records and positioning with the TIM
calibration (A x 1/2 for the 1 Vpp tone, times the measured amplifier gain). Run with the isac_colab environment."""
import csv
import math
import sys
from pathlib import Path

import numpy as np
from scipy.signal import welch

CAM = Path(__file__).resolve().parents[2]          # CAMBRIDGE/
sys.path[:0] = [str(CAM / "isac_colab"), str(CAM / "demo"), str(CAM / "demo/app")]
from vlp import Lambertian, VLPModel, estimate_position, make_response  # noqa: E402
from geometry import TestbedGeometry  # noqa: E402
import isac  # noqa: E402
from isac import modem, processing  # noqa: E402
from isac.storage import load_capture, load_experiment  # noqa: E402

D = CAM / "isac_colab/data"
S_NOAMP, S_NOAMP27, S_AMP = "isac_20261123-192424_grid5x5x1_K5", "isac_20261127-152004_grid5x5x1_K5", "isac_20261127-162144_grid5x5x1_K5"
exp = load_experiment(D / S_AMP)
packet = exp["packet"]
x = np.ravel(packet["baseFrame"]).astype(float)
L = int(packet["cfg"]["samplesPerSymbol"])
w = modem.resample_matlab(np.r_[x[-64:], x, x[:64]], L, 1)[64 * L:64 * L + len(x) * L]
H_TO_TONE = float(np.max(np.abs(w))) / (float(packet["normalizationGain"]) * math.sqrt(2))
fk = np.asarray(packet["activeFrequencyHz"])
k500 = int(np.argmin(np.abs(fk - 500e3)))


def band(f, P, lo, hi, notch=None):
    m = (f >= lo) & (f <= hi)
    if notch:
        m &= np.abs(f - notch[0]) > notch[1]
    return float(np.sum(P[m]) * (f[1] - f[0]))


def analyse(session, cid):
    e = load_experiment(D / session)
    cap = load_capture(D / session, cid, e)
    st = isac.process(cap, e)
    r, y, fs = st["result"], np.asarray(cap["YData"], float), float(cap["FsCapture"])
    out = dict(session=session[5:20], cid=cid)
    # tone harmonics (LS fit of k f0 on each accepted tone window)
    harm = []
    for t in r["toneResults"]:
        if not t["accepted"]:
            continue
        a = round(t["windowStart_s"] * fs)
        seg = y[a:a + round(t["windowDuration_s"] * fs)]
        tt = np.arange(seg.size) / fs
        cols = [np.ones_like(tt)] + [g(2 * np.pi * k * 500e3 * tt) for k in range(1, 6) for g in (np.cos, np.sin)]
        c = np.linalg.lstsq(np.column_stack(cols), seg, rcond=None)[0]
        harm.append([math.hypot(c[2 * k - 1], c[2 * k]) for k in range(1, 6)])
    harm = np.mean(harm, axis=0) if harm else np.full(5, np.nan)
    out["tone_mV"] = harm[0] / math.sqrt(2) * 1e3
    out["h_dBc"] = 20 * np.log10(harm[1:] / harm[0])
    # PSD in the tone windows (background) and in the OFDM slots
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
    Pt, Po = np.mean(Pt, axis=0), np.mean(Po, axis=0)
    inb = band(f, Po, 305e3, 794e3)
    n_in = band(f, Pt, 305e3, 794e3, notch=(500e3, 25e3)) * (489 / (489 - 50))       # background in the OFDM band
    out["ofdm_rms_mV"] = math.sqrt(inb) * 1e3
    out["snr_noise_dB"] = 10 * np.log10((inb - n_in) / n_in)                           # SNR if only additive noise
    out["oob_up_dBc"] = 10 * np.log10(max(band(f, Po, 850e3, 1300e3) - band(f, Pt, 850e3, 1300e3, notch=(1e6, 25e3)), 1e-30) / inb)
    out["oob_lo_dBc"] = 10 * np.log10(max(band(f, Po, 120e3, 270e3) - band(f, Pt, 120e3, 270e3), 1e-30) / inb)
    # OFDM-training tone equivalent (linear chain: ratio = 1)
    Hs = []
    for s, d in zip(r["slotResults"], r["ofdmResults"]):
        if d is None:
            continue
        lo, hi = round(s["decoderCropStart_s"] * fs), round(s["decoderCropEnd_s"] * fs)
        yb = processing._resample(y[lo:hi] - y[lo:hi].mean(), packet["FsBase"], fs)
        Hs += [np.abs(modem.training_fit(yb, int(fr["start"]) - 1, packet)[1]) for fr in d["frameResults"] if fr["accepted"]]
    out["ofdm_over_tone"] = float(np.mean(Hs, axis=0)[k500]) * H_TO_TONE / (st["summary"]["ToneRMS_mV"] / 1e3) if Hs else np.nan
    row = next(q for q in csv.DictReader(open(D / session / "captures.csv", encoding="utf-8")) if int(q["capture_id"]) == cid)
    out["evm_snr_dB"] = float(row["snr_comm_dB"]) if row["snr_comm_dB"] else np.nan
    out["ber"] = st["summary"]["OriginalBER"]
    out["pk_mV"] = float(np.max(np.abs(y - y.mean())) * 1e3)
    return out


cases = [(S_NOAMP, 5), (S_NOAMP, 1), (S_NOAMP, 9), (S_NOAMP27, 2), (S_NOAMP27, 3),
         (S_AMP, 1), (S_AMP, 4), (S_AMP, 5), (S_AMP, 7), (S_AMP, 9), (S_AMP, 13), (S_AMP, 15), (S_AMP, 21)]
print("session          cap  tone   OFDMrms OFDM/tone  pk   | H2    H3    H4    H5 dBc | OOB lo/up dBc | SNR noise-only vs EVM-SNR | BER")
for s, c in cases:
    o = analyse(s, c)
    print(f"{o['session']} #{o['cid']:>2} {o['tone_mV']:6.2f} {o['ofdm_rms_mV']:6.2f} {o['ofdm_over_tone']:8.3f} {o['pk_mV']:5.1f} | "
          + " ".join(f"{v:5.1f}" for v in o["h_dBc"]) + f" | {o['oob_lo_dBc']:6.1f} {o['oob_up_dBc']:6.1f} | "
          f"{o['snr_noise_dB']:5.1f} vs {o['evm_snr_dB']:5.1f} | {o['ber']:.2e}")

# ---------------------------------------------------------------- positioning
A_TIM, LED = 0.062707, (0.2811, 0.9048, 3.0)
geo = TestbedGeometry(base_height_m=0.858, pd_elevation_m=0.09696, pd_tilt_deg=15.0, mtrs_offset_deg=66.5)
resp = make_response("SQ", 0.61, 1.9, 64.0)


def rows(session):
    return list(csv.DictReader(open(D / session / "captures.csv", encoding="utf-8")))


def model(scale):
    return VLPModel(led_position=LED, response=resp, emitter=Lambertian(6.0918), A=A_TIM * scale)


m05 = model(0.5)
# scale checks of the no-amplifier records on 27/11 (other scope) against the TIM model with A x 1/2
for r in rows(S_NOAMP27):
    if r["tone_Vrms"]:
        p = geo.pd_position([float(r["x_mm"]), float(r["y_mm"]), float(r["z_mm"])])
        pred = float(m05.rss(p, geo.normals([float(r["angle_deg"])]))[0])
        print(f"no-amp 27/11 #{r['capture_id']} pose ({r['x_mm']},{r['y_mm']},{r['z_mm']},{r['angle_deg']}): measured/model {float(r['tone_Vrms'])/pred:.3f}")
ra = rows(S_AMP)
g = np.mean([float(r["tone_Vrms"]) for r in ra[:3]]) / float(rows(S_NOAMP27)[2]["tone_Vrms"])
print(f"amplifier chain gain at (1000,1000,200) 65 deg (same scope, same pose): x{g:.3f} = {20*np.log10(g):+.1f} dB")


def locate(sel, mdl, label):
    ang = np.array([float(r["angle_deg"]) for r in sel])
    rss = np.array([float(r["tone_Vrms"]) for r in sel])
    sd = rss / 10 ** (np.array([float(r["snr_pilot_dB"]) for r in sel]) / 20)
    n = geo.normals(ang)
    truth = geo.pd_position([float(sel[0]["x_mm"]), float(sel[0]["y_mm"]), float(sel[0]["z_mm"])])
    est = estimate_position("NLS", rss, n, mdl, 3)
    e = est.position - truth
    u_t, d_t, _ = mdl.geometry(truth)
    fit = est.amplitude * resp.value(n @ est.direction)
    # scale-free: direction + known PD height
    u = est.direction
    hz = LED[2] - truth[2]
    p2 = np.array(LED[:2]) - hz / u[2] * u[:2]
    # precision from the measured pilot noise (Monte Carlo)
    rng = np.random.default_rng(1)
    mc = []
    for _ in range(300):
        em = estimate_position("NLS", rss + rng.normal(0, sd), n, mdl, 3)
        if em.ok:
            mc.append(em.position)
    mc = np.array(mc)
    prec = float(np.sqrt(np.mean(np.sum((mc - mc.mean(0)) ** 2, 1)))) * 1e3
    print(f"{label:28s} K={len(sel)} angles {[int(a) for a in ang]} | 3D {np.linalg.norm(e)*100:5.1f} cm  h {math.hypot(e[0], e[1])*100:5.1f}  "
          f"v {e[2]*100:+5.1f} | dir {math.degrees(math.acos(np.clip(u_t @ u, -1, 1))):.2f} deg | dir-only 2D (known height) "
          f"{np.linalg.norm(p2 - truth[:2])*100:5.1f} cm | fit {100*np.sqrt(np.mean((rss/fit-1)**2)):.2f} % | pilot SNR "
          f"{np.mean([float(r['snr_pilot_dB']) for r in sel]):.1f} dB -> noise-only precision {prec:.2f} mm")


rn = rows(S_NOAMP)
print()
for xy in ((1000, 400), (1200, 400)):
    locate([r for r in rn if (float(r["x_mm"]), float(r["y_mm"])) == xy], m05, f"no amp ({xy[0]},{xy[1]},200)")
    locate([r for r in ra[14:] if (float(r["x_mm"]), float(r["y_mm"])) == xy], model(0.5 * g), f"amp    ({xy[0]},{xy[1]},180)")
