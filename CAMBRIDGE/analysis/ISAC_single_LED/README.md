# ISAC single LED: positioning and link analysis (private)

Analyses of the ISAC sessions recorded with `CAMBRIDGE/isac_colab` that use the **TIM single-LED calibration**
(unpublished): they are kept here and not in the shared `isac_colab` repository.

| File | Content |
|---|---|
| `ISAC_single_LED_results.pdf` | report of session `isac_20261123-192424` (3 positions x 5 orientations): positioning with the TIM estimator and calibration (A x 1/2 for the 1 Vpp tone), communication results, positioning from the OFDM training (no pilot), position-aided link prediction at unvisited orientations, pending work |
| `amp_analysis.py` | Tx-amplifier test of 27/11/2026: distortion diagnosis (harmonics, OFDM/tone ratio, noise-only vs EVM SNR) and positioning with / without the amplifier |
| `bitload.py` | per-carrier SNR and adaptive bit-loading estimate, with / without the amplifier |

Run the scripts with the environment of `isac_colab`, from this folder:

```
..\..\isac_colab\.venv\Scripts\python.exe amp_analysis.py
..\..\isac_colab\.venv\Scripts\python.exe bitload.py
```

The scripts that built the PDF were lost (temporary folder). The same computations (positioning, OFDM-training
RSS, leave-one-orientation-out link prediction) are in `CAMBRIDGE/PPTs/colab_single_isac/make_assets.py`.
