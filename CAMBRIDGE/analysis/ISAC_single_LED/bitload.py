"""Per-carrier SNR (payload EVM and noise-only) and adaptive bit-loading estimate, with and without the Tx amplifier.
Run with the isac_colab environment."""
import sys
from pathlib import Path
import numpy as np
from scipy.signal import welch
CAM = Path(__file__).resolve().parents[2]          # CAMBRIDGE/
sys.path.insert(0, str(CAM / "isac_colab"))
import isac
from isac.storage import load_capture, load_experiment
D = CAM / "isac_colab/data"
GAP_DB, BMAX = 5.5, 10          # SNR gap for uncoded QAM at BER ~1e-3, up to 1024-QAM
cases = [("no amp 23/11 (1000,400,200) 65deg", "isac_20261123-192424_grid5x5x1_K5", 1),
         ("no amp 27/11 (1000,1000,200) 65deg", "isac_20261127-152004_grid5x5x1_K5", 3),
         ("amp    27/11 (1000,1000,200) 65deg", "isac_20261127-162144_grid5x5x1_K5", 1),
         ("amp    27/11 (1000,400,180) 65deg", "isac_20261127-162144_grid5x5x1_K5", 15)]
for label, s, cid in cases:
    e = load_experiment(D / s)
    p, plan = e["packet"], e["plan"]
    cap = load_capture(D / s, cid, e)
    st = isac.process(cap, e)
    r, y, fs = st["result"], np.asarray(cap["YData"], float), float(cap["FsCapture"])
    err = [d["perCarrierEVM"] ** 2 for d in r["ofdmResults"] if d is not None and "perCarrierEVM" in d]
    snr_evm = -10 * np.log10(np.mean(err, axis=0))
    Pt, Po = [], []
    for t in r["toneResults"]:
        if t["accepted"]:
            a = round(t["windowStart_s"] * fs)
            f, P = welch(y[a:a + round(t["windowDuration_s"] * fs)], fs, nperseg=4096); Pt.append(P)
    for sl in r["slotResults"]:
        if sl.get("communicationEnd_s") and np.isfinite(sl["communicationEnd_s"]):
            a, b = round((sl["communicationStart_s"] + 3e-4) * fs), round((sl["communicationEnd_s"] - 3e-4) * fs)
            f, P = welch(y[a:b], fs, nperseg=4096); Po.append(P)
    Pt, Po = np.mean(Pt, 0), np.mean(Po, 0)
    fk = np.asarray(p["activeFrequencyHz"])
    nk = np.array([np.median(Pt[(np.abs(f - x) < 12e3) & (np.abs(f - 500e3) > 20e3)]) if abs(x - 500e3) > 20e3 else np.nan for x in fk])
    nk = np.where(np.isfinite(nk), nk, np.interp(fk, fk[np.isfinite(nk)], nk[np.isfinite(nk)]))
    sk = np.array([np.mean(Po[np.abs(f - x) < 7.6e3]) for x in fk])
    snr_noise = 10 * np.log10(np.maximum(sk - nk, 1e-30) / nk)
    nsym, tframe = int(p["cfg"]["nPayload"]), plan["frameDuration_s"] if "frameDuration_s" in plan else None
    tframe = tframe or (1584 / (plan["nominalPayloadRate_bps"]))
    def rate(snr_db):
        b = np.clip(np.floor(np.log2(1 + 10 ** ((snr_db - GAP_DB) / 10))), 0, BMAX)
        return b.sum() * nsym / tframe / 1e6, b
    r_evm, b_evm = rate(snr_evm)
    r_noise, b_noise = rate(snr_noise)
    print(f"{label}: SNR(EVM) per carrier {snr_evm.min():.1f}-{snr_evm.max():.1f} dB (low/mid/high carriers "
          f"{snr_evm[:5].mean():.1f}/{snr_evm[14:19].mean():.1f}/{snr_evm[-5:].mean():.1f}) | noise-limited "
          f"{snr_noise.min():.1f}-{snr_noise.max():.1f} dB | bit loading: measured {r_evm:.2f} Mb/s "
          f"(bits {int(b_evm.min())}-{int(b_evm.max())}), noise-limited {r_noise:.2f} Mb/s (bits {int(b_noise.min())}-{int(b_noise.max())}) "
          f"| fixed 64-QAM {6*33*nsym/tframe/1e6:.2f} Mb/s")
