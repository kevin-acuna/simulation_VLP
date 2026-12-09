# {TITLE}

Version {VERSION} · DOI: {DOI_LINK} · License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

This dataset contains the measurements of the article

> {ARTICLE}

A photodiode (PD), tilted by a fixed adapter and turned by a motorized rotation stage, measures the received
signal strength (RSS) of a ceiling-mounted LED at a few known orientations. A Cartesian gantry places the receiver
at known positions, which provide the ground truth. Four LEDs of the same type, on the same ceiling, are modulated
at 300, 500, 700 and 900 kHz, so that the RSS of each LED is obtained from the same record. The article uses the
500 kHz LED; the other three repeat the evaluation as independent single-LED systems. Every RSS value comes with
the raw oscilloscope record (100 ms) from which it was computed.

## 1. Datasets

The record contains the three datasets of the article.

| | D1 calibration scan | D2 regular grid | D3 blind random test |
|---|---|---|---|
| Positions | 19 881 | 125 | 131 |
| Layout | 141 × 141 grid, step 10 mm, X, Y from 0 to 1.4 m | 5 × 5 grid (X, Y from 0.1 to 1.3 m, step 0.3 m) at 5 heights | Random positions in X, Y ∈ [0, 1.4] m, Z ∈ [0.955, 1.315] m |
| PD height Z | 1.135 m | 0.955, 1.015, 1.075, 1.135, 1.315 m | 0.955–1.315 m |
| Adapter tilt θ | 0° (PD facing up) | 15° | 15° |
| Orientations K per position | 1 | 10, 36° apart | 5, 72° apart |
| Records of 100 ms | 19 881 | 1 250 | 655 |
| Sessions | 1 | 2 | 2 (47 + 84 positions) |
| Acquired | 13–15 Oct. 2026 | 14–15 Oct. 2026 | 16 Oct. 2026 |
| Use in the article | Radiation patterns of the LEDs, calibration of the LED model | Evaluation of the receiver models and estimators | Blind test: positions estimated live by a real-time demonstrator, with parameters fixed beforehand |

## 2. Files

{FILES}

## 3. Getting started

1. **Tables only.** The three `*_RSS.csv` files give, for every record, the position of the receiver, the angle of
   the stage, the normal of the PD and the RSS of the LEDs (Section 6.1).
2. **Full data.** Extract all the archives into the same folder (e.g. with 7-Zip "Extract here", `unzip "*.zip"`,
   or by choosing the same destination folder in Windows). The result is:

   ```text
   D1_calibration_scan/
     session_20261013-182008/   points.csv  session.json  wave/m00001.npz ... wave/m19881.npz
   D2_grid/
     session_20261014-185628/   Z = 1.315, 1.135 m
     session_20261015-000723/   Z = 1.075, 1.015, 0.955 m
   D3_blind_test/
     session_20261016-113422/   points.csv  estimates.csv  session.json  wave/
     session_20261016-174621/
   ```

   `D1_calibration_scan_tables.zip` and the four D1 waveform archives fill the same D1 folder.
3. **Examples.** `example_load_data.py` (Python 3 with NumPy) and `example_load_data.m` (MATLAB, with
   `read_npz.m`) read a table and a raw waveform, and recompute the RSS of the four LEDs from the waveform.

A session folder is named after its start time (`YYYYmmdd-HHMMSS`).

## 4. Coordinate frame and geometry

- X and Y are the horizontal axes of the gantry and Z is the height above the floor, pointing up
  (right-handed frame). Coordinates are in metres in the RSS tables and in millimetres in the session tables.
- The position of the receiver is the centre of the PD, which lies on the rotation axis of the stage: it does not
  move when the stage turns. X = x_cmd_mm / 1000 and Y = y_cmd_mm / 1000; the commanded and measured positions
  (`x_mm`, `y_mm`, `z_mm`) agree in all records.
- PD height: **Z = 0.95496 m + z_g**, where z_g = z_cmd_mm / 1000 is the vertical coordinate of the gantry. The offset
  is the measured height of the gantry carriage at z_g = 0 (0.858 m) plus the elevation of the PD centre above it,
  from the CAD model of the stage and adapter (0.09696 m); the article rounds it to 0.955 m.
- PD normal at the stage angle α (`angle_deg`, encoder reading):
  **n = [sin θ sin(α − α0), sin θ cos(α − α0), cos θ]**, where θ is the adapter tilt (`pd_tilt_deg`) and α0, the
  stage zero, is the stage angle at which the PD tilts toward +Y; increasing α turns it toward +X. The nominal
  stage zero is 65°; the value calibrated in the article, used for the normals of the RSS tables, is α0 = 66.5°.
- 500 kHz LED: facing down, at the measured height of 3.000 m; its horizontal position, calibrated from D1, is
  (X, Y) = (0.2811, 0.9048) m. The LED model and receiver response of the article (gain A = 0.062707 V m²,
  Lambertian order m = 6.0918, SQ response with ψ3dB = 0.61 rad) are also recorded in the `positioning` block of
  the session.json files of D3, which the demonstrator used for the live estimates.
- The positions of the other three LEDs were not surveyed; they can be calibrated from D1 in the same way.

## 5. RSS

The RSS of an LED is the RMS amplitude of its tone in a record, obtained by digital lock-in detection at the
nominal frequency f (300, 500, 700 or 900 kHz):

  y = (√2 / N) · | Σ_{n=0}^{N−1} (v[n] − v̄) · exp(−j 2π f n / f_s) |,  with N = 10^6 samples and f_s = 10 MSa/s,

where v[n] is the record in volts and v̄ its mean. It is the column `<f>kHz_wave_Vrms` of points.csv and
`rss_<f>kHz_V` of the RSS tables. The record holds an integer number of periods of every tone, so that the
projection rejects the other tones. The raw records allow the RSS to be recomputed, for instance over shorter
windows.

## 6. File formats

All tables are comma-separated (UTF-8, header in the first row, `.` as decimal separator).

### 6.1 RSS tables (`D1_calibration_scan_RSS.csv`, `D2_grid_RSS.csv`, `D3_blind_test_RSS.csv`)

One row per record.

| Column | Unit | Description |
|---|---|---|
| `session` | | Session folder |
| `site_id` | | Position number within the session |
| `k` | | Orientation index, 0 to K − 1 |
| `meas_id` | | Record number within the session; raw waveform `wave/m<meas_id, 5 digits>.npz` of the session |
| `X_m`, `Y_m`, `Z_m` | m | Position of the PD centre (Section 4) |
| `alpha_deg` | ° | Stage angle α (encoder reading) |
| `nx`, `ny`, `nz` | | PD normal, with θ = `pd_tilt_deg` and α0 = 66.5° (Section 4) |
| `rss_<f>kHz_V` | V | RSS of the LED modulated at f (Section 5); D3: 500 kHz only |
| `unix_time_s` | s | Start of the record (Unix time, UTC) |

### 6.2 `points.csv` (every session)

One row per record (a position and an orientation).

| Column | Unit | Description |
|---|---|---|
| `meas_id` | | Record number |
| `site_id` | | Position number |
| `ix`, `iy`, `iz` | | Grid indices of the position (0 in D3) |
| `k` | | Orientation index; commanded angle = (first stage angle + 360° k / K) mod 360° |
| `iso_time` | | Local time (UTC+1) at which the row was written |
| `unix_time_s` | s | Start of the (first) record, Unix time (UTC) |
| `x_cmd_mm`, `y_cmd_mm`, `z_cmd_mm` | mm | Commanded gantry position (z = z_g) |
| `angle_cmd_deg` | ° | Commanded stage angle |
| `mtrs_tilt_cmd_deg` | ° | Commanded tilt of the stage |
| `x_mm`, `y_mm`, `z_mm`, `angle_deg`, `mtrs_tilt_deg` | mm, ° | Measured pose (gantry and stage feedback) |
| `pd_tilt_deg` | ° | Adapter tilt θ |
| `<f>kHz_wave_Vrms` | V | RSS of the LED modulated at f (Section 5); D3: 500 kHz only |
| `pos_err_mm`, `angle_err_deg` | mm, ° | Measured minus commanded position and angle |
| `clip_frac` | | Fraction of samples at the edge of the oscilloscope range (0: no saturation) |
| `wave_ac_rms_V` | V | RMS of the whole record (all tones and noise) |
| `wave_file` | | Raw waveform, relative to the session folder |

### 6.3 `estimates.csv` (D3)

One row per position: the estimate computed live by the demonstrator (SQ response, NLS estimator) from the K = 5
RSS values of the 500 kHz LED. The mean of `err_3d_cm` over the 131 positions is the 4.10 cm of the article.

| Column | Unit | Description |
|---|---|---|
| `point_id` | | Position number (= `site_id` of points.csv) |
| `iso_time` | | Local time (UTC+1) of the estimate |
| `K`, `status`, `estimator`, `pd_response` | | Number of orientations, status and settings of the estimator |
| `x_cmd_mm`, `y_cmd_mm`, `z_cmd_mm` | mm | Gantry position |
| `true_X_m`, `true_Y_m`, `true_Z_m` | m | True position of the PD centre |
| `est_X_m`, `est_Y_m`, `est_Z_m` | m | Estimated position |
| `est_gantry_z_mm` | mm | Estimated height, as a gantry coordinate z_g |
| `err_X_cm`, `err_Y_cm`, `err_Z_cm` | cm | Estimated minus true position |
| `err_3d_cm`, `err_h_cm` | cm | 3-D and horizontal position error |
| `err_dir_deg` | ° | Angle between the estimated and true directions of the LED |
| `err_range_cm` | cm | Estimated minus true distance to the LED |
| `distance_m`, `amplitude_V` | m, V | Estimated distance and common amplitude of the RSS profile |
| `fit_rms_pct` | % | RMS relative residual of the fitted RSS profile |
| `angles_deg`, `rss_V` | °, V | The K stage angles and RSS values used (space-separated) |

### 6.4 `session.json` (every session)

Settings of the session: plan, record (100 ms at 10 MSa/s, 10^6 samples), LED frequencies, oscilloscope
(identification, vertical scale, coupling, sample rate), and stage and gantry parameters. For D3, also the parameters of the demonstrator (`positioning`).

### 6.5 Raw waveforms (`wave/mNNNNN.npz`)

NumPy archive (a ZIP of `.npy` arrays, an open format), one per record of points.csv; readable with
`numpy.load` in Python and with `read_npz.m` in MATLAB.

| Array | Type, shape | Description |
|---|---|---|
| `codes` | uint8, 1 × 10^6 | ADC codes of the PD output |
| `y_increment`, `y_origin`, `y_reference` | float64, 1 | Vertical scale |
| `fs` | float64 | Sample rate (Sa/s) |
| `unix` | float64, 1 | Start time of the record (Unix time, UTC) |

Volts: `v = (codes − y_reference) · y_increment + y_origin`. The oscilloscope (AC coupling,
1 MΩ, 75 mV/div) digitizes with 8 bits (2.51 mV per code).

## 7. Acquisition and notes

- Transmitter: ceiling-mounted LUCICUP LED, 3.0 m above the floor and facing down, biased by a DC supply (31 V,
  1.4 A) and modulated by a 500 kHz sinusoidal tone of 2 Vpp added through a bias tee. Three other LEDs of the same
  type, on the same ceiling, are modulated at 300, 700 and 900 kHz.
- Receiver: Thorlabs PDA100A2 amplified silicon photodetector (75.4 mm², gain 20 dB) on a 3-D printed adapter
  (0° or 15°), mounted on a Thorlabs MTRS motorized rotation stage (vertical rotation axis, 1.5°/s), carried by an
  igus DLE-RG-0012-BLDC three-axis Cartesian gantry.
- Acquisition: Keysight MSO-X 4154A oscilloscope, one record of 100 ms at 10 MSa/s per
  orientation, after the receiver has settled. The tilt axis of the stage is kept at 0°.
- Times: `iso_time` is local time (UTC+1); `unix_time_s` and the `unix` arrays are Unix times (UTC).
- D3 is a single-LED test: its tables give the RSS of the 500 kHz LED only.
- Position numbers are never reused: a missing number is a position without records.
- For publication, only the files needed to use the data are included: points.csv, estimates.csv (D3),
  session.json and the raw waveforms. The logs of the acquisition software (spectra reduced for display, planned
  route, motion telemetry) are not included, and session.json keeps only the settings of the acquisition.

## 8. License

The dataset is distributed under the Creative Commons Attribution 4.0 International License (CC BY 4.0,
LICENSE.txt).

## 9. How to cite

Please cite both the dataset and the article:

- {CREATORS}, "{TITLE}. V{VERSION}," Zenodo, {DATE}, doi: [{DOI}](https://doi.org/{DOI}).
- {ARTICLE}

## 10. Acknowledgements and contact

{ACKNOWLEDGEMENTS}

Contact: {CONTACT}
