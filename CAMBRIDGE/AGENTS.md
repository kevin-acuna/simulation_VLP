# Cambridge testbed - implementation (Python)

This file lives in `CAMBRIDGE/` on purpose: it must NOT be inside the released repository.
Two folders (the old `CAMBRIDGE/implementation/` was split on 2026-10-12):
- `CAMBRIDGE/database_acquisition/`: standalone repository (own GitHub later) shared with the research
  group. Contents: README.md, requirements.txt, .gitignore (generic only: Python, .venv, data/, editors -
  never list private files there), `app/` (the tool), `hardware/`, `config/`, `docs/`; local `.venv/` and
  `data/` (sessions) are ignored. Run from its root: `python app/run.py [--sim]`.
- `CAMBRIDGE/testbed_dev/`: private material, never released: `basic_tests/`, `experiments/` (exp01,
  exp03), `CRI-Python-Lib/` (clone), `data/exp01|exp02/` (sessions before the split), `notes/` (docx,
  pdf). exp01 imports the drivers/config from `../database_acquisition` and writes to `testbed_dev/data/exp01`.
- `CAMBRIDGE/demo/` (2026-10-16): VLP Positioning Demo, same UI style as database_acquisition, port 8766.
  `vlp/` = generic numpy library (responses SQ / cos^m, Lambertian VLPModel, GLS/WLS/NLS + broadcast-dual
  range, LM on the sphere, fit_lambertian) - port of simulations/ rx_estimate + pd_fit_*, meant to be shared;
  `app/` = run.py, engine (random/manual point loop, K orientations, pause after the orientation, Stop
  immediate), geometry.py (gantry -> PD: Z = 0.858 + z/1000 + 0.09696, n = [sin t sin a, sin t cos a,
  cos t], a = theta - offset), positioner.py, storage.py (points.csv = database_acquisition columns +
  estimates.csv), sim_scope.py (DemoSimScope: RSS from the model + LED offset + noise), server.py, web/.
  Hyperparameters ONLY in `config/demo.toml` (not in the UI, the model/estimator name is not shown): SQ + NLS,
  LED (281.1, 904.8), A 0.062707, m 6.0918, REAL offset [geometry] mtrs_offset_deg 66.5 (estimator only;
  LED XY and offset are correlated; (270, 890) goes with 67.3, A 0.06273, m 6.151); the commanded angles use
  the NOMINAL offset [plan] nominal_offset_deg = 65 (as in the campaigns / MATLAB analysis); [display]
  show_led = false (LED and its projection hidden). UI (user feedback 2026-10-16): no statistics strip, no
  "Last estimate" panel; status message in the header; error colour scale 0-20 cm; "Error drawn" always
  starts at x1; bar chart tooltip (cm, 2 decimals); "Enlarge" = only the Real vs estimated view (Esc).
  `tools/replay.py` reproduces the MATLAB results exactly (3.92 / 3.66 cm on 125 sites), `tools/calibrate.py`
  prints A, m. Run with database_acquisition/.venv: `python app/run.py [--sim]`; tests:
  `python -m unittest discover -s tests -v` (13 tests, ~20 s). Headless screenshot: run.py --sim --no-browser,
  then msedge --headless=new --screenshot=... "http://127.0.0.1:8766/?snapshot=1&view=top&config=0".
  (test_engine_sim uses random positions without a seed: an err < 30 mm assertion fails now and then.)
  INCIDENT 2026-10-16 (session demo_20261016-113422_random-xy100to1300-z0to360_K5-off65_pd15_tilt0_100ms): between 14:29:33 and 14:31:16 (point 48) the MTRS
  TILT left 0 by itself (nothing commanded it: the demo only set it at connect; Kinesis closed; no other
  program); reading = 3.000 * sin(theta - 281 deg) (+/-2.853, +/-1.763, 0 at the 5 angles), still there at
  17:12. RSS shape fit: before offset 66.5 / tilt 15 -> 0.77 % rms; after -> 3 %, best explained by a ~3.7 deg
  tilt of the rotation axis; mean 3D error 3 cm -> 13 cm, A unchanged. Points 1-47 valid. Fix (both tools):
  `MTRS.move_tilt(tilt, force)`, `Testbed.move_to_pose(..., force_tilt)`; the tilt is commanded at EVERY new
  position (database_acquisition: (pass, site_id) change; demo: first orientation of a point) and again when
  the reading is away from the last command (warning "moved by itself" in the log). Demo config (UI):
  mtrs_tilt_mode fixed | random (uniform [min, max], one value per point, rng default_rng([seed, 1])),
  points.csv mtrs_tilt_cmd_deg, estimates.csv mtrs_tilt_cmd_deg + mtrs_tilts_deg (K readings). The demo
  estimator does NOT model the MTRS tilt (geometry normals use pd_tilt + angle only): non-zero tilt -> a
  check_config warning.
- `analysis/Estimation_with_2LEDs/` (2026-10-18): position from the DIRECTIONS of 2+ LEDs (no range, no A/m/power):
  scenario 1 `estimate_position_known_yaw.m` -> `results_known_yaw/` (also writes led_positions.csv per level and
  error_vs_K.csv), scenario 2 `estimate_position_unknown_yaw.m` -> `results_unknown_yaw/` (yaw = MTRS offset NOT
  known: directions in the receiver frame with offset 0, then `rays_intersection_yaw.m` = position + yaw, grid 1
  deg + fminbnd, vectorised with pagemldivide; reads the LED positions of scenario 1, nothing recalibrated;
  66.5 only to report the yaw error). Unknown yaw K=10: 5.05 / 7.38 / 3.60 / 2.92 cm, yaw std 1.4 / 2.2 / 1.2 /
  0.7 deg, yaw bias ~0, no ambiguous minima. README.md in the folder. (Campaign copy of 20261014-185628, 50 sites, K=10),
  reusable `led_direction.m` (pd_fit_estimate direction only), `rays_intersection.m` (LS point closest to N
  lines + range, miss, min angle, rcond), `pd_normals.m`. LEDs: 300 / 500 / 700 / 900 kHz. Flat-scan pattern
  fits (RSS_Distribution) give (1177, 1175), (284, 905), (205, 508), (1164, 235) mm, but the LED positions
  implied by the rays from the true PD positions are (1203, 1174, 2.93 m), (303, 893, 2.96), (314, 369, 2.96),
  (1189, 180, 2.94): pattern centre != geometric position (700 kHz LED tilted ~5 deg, 18 cm). With the
  flat-scan positions: 8.1 / 51.6 / 10.4 / 11.3 cm (500+300 / +700 / +900 / all). With
  led_positions = 'rays_cross_height' (LED from the rays of the OTHER level, default): 4.46 / 6.27 / 3.30 /
  2.77 cm, vertical bias ~0; single-LED 500 kHz with A, m: 2.98 cm. Direction error per LED ~0.6 deg for all.
  Run with `matlab -batch "cd('...'); estimate_position_2LEDs"` (R2026b; figures forced to the light theme).
Environment: `database_acquisition/.venv` (Python 3.13; pythonnet, pyvisa, numpy, matplotlib/TkAgg,
cri_lib 0.4.0 copied from the CRI-Python-Lib clone = GitHub commit 21995a1, pinned in requirements.txt).
The venv was moved from implementation/: python.exe works, but the pip.exe launchers point to the old
path -> use `python -m pip`.
EVERYTHING in the released code is in English (comments, docstrings, GUI, messages): the repository is
shared with the research group. Hyperparameters go in a commented block at the top of each script.
Released defaults must stay NEUTRAL (K=1, offset 0, adapter/pd tilt 0, MTRS tilt fixed 0): the
investigator's own values (offset 65 deg, 15 deg adapter used in the analysis) are unpublished results and
must not appear as defaults or recommendations (the README only lists that 0/15 deg adapters exist).
The tool is presented as general position+orientation sampling (no research question in the README).
README sections: Quick start, features, system/adapters (figures in docs/), ..., Credits (author Kevin
Acuna-Condori, LISV Universite Paris-Saclay - UVSQ, visiting PhD at the LiFi R&D Centre, Cambridge),
How to acknowledge, Usage (internal use, do not redistribute).
MTRS tilt (since 2026-10-12): +/-3 deg, 0.5 deg/s, 0.5 deg/s2 (Thorlabs spec; [mtrs] tilt_limit_deg,
tilt_velocity_deg_s, tilt_acceleration_deg_s2). `MTRS.move_tilt/tilt_moving/tilt_arrived`, Testbed
`move_to_pose/wait_pose/go_to_pose(..., tilt=)`. The app: `mtrs_tilt_mode` fixed | random (uniform in
[min,max], one value per (site, k) reused by passes, numpy default_rng(tilt_seed), seed drawn at every
Preview and stored in session.json; commanded tilt in plan.csv / points.csv `mtrs_tilt_cmd_deg`). Real
tilt tested 2026-10-13 (campaign_20261013-101402_grid5x5x1-xy100to1300-s300-z180_K1-off65_pd0_tiltU-1to1_100msx2, random [-1, 1]): measured = commanded, estimate 316 s vs
311 s real. UI: "MTRS tilt" gauge panel between MTRS rotation and Live pose; FFT amplitude axis can be
fixed by double-clicking the FFT (display only, stored in localStorage "dbacq.fftYfix").
GANTRY Z SCALE ROOT CAUSE (2026-10-20): robot config read by iRC today
(C:\iRC-igusRobotControl-V14\Data\Robots\MyRobots\3e9b8dab\drylin-gantry\RoomGantry\DLE-RG-0012-BLDC\DLE-RG-0012-BLDC.xml)
has GearScale A1/A2 = 571.428, A3 = 166.067 (= value of the SMALL stock DLE-RG-0012-BLDC, Z stroke 160 mm), while
igus' large BLDC room gantries (0004-BLDC, 001387, 001502-BLDC in iRC V15 Data/Robots) use A3 = 276.778:
166.067 / 276.778 = 0.600 = measured gantry_z_scale. The config is customised (SoftwareMinMax 1500/1500/1250, lengths
1620/1680/1300) but Z GearScale was not updated. Amp parameters backup (testbed_dev/gantry_reparation/AmpParamBackup_
2026-10-20_15-35-31_DLE-RG-0012-BLDC.dat) shows nothing abnormal (4000 tics/rev, internal gear 3, all axes equal).
NOT changed yet: confirm with igus, back up, check the free physical Z stroke (Z=-700 is ~420 mm real today), then
adjust testbed.toml workspace and analysis z scale (0.6 for data before the fix, 1.0 after).
GANTRY FIXED (2026-10-20/21): robot config written with GearScale A3 = 276.778 (real mm), dirA3 = "0 0 1"
(Cartesian Z = +A3, right-handed, Z UP, Z = 0 at the reference = lowest PD position), A3Max = 720 (physical top
~750 mm). Backups in testbed_dev/gantry_reparation/. The "minimum joint position reached (-0.000250 < 0)" error
of 10-20 came from not restarting the robot software after writing the config (user, 10-21) -> minimum Z = 0
again. database_acquisition updated (2026-10-21): workspace Z [0, 700], [view] z_negative_up = false, defaults Z 300, SimScope LEDs at Z = 2000 mm (REF 2000 mm),
session.json notes.z; campaigns recorded with the other z_negative_up are flagged in "Continue a campaign" and
cannot be loaded. 04_igus_move_positions.py (Z 0..700) and exp01 (reads range/view from the config) updated.
DEMO updated (2026-10-21, simplified 2026-10-28): geometry.py Z_pd = base_height (0.858 m at z = 0) + z/1000
+ pd_elevation (0.09696), NO scale / direction / legacy geometry. Defaults region_z [0, 360] (= PD 0.955-1.315 m,
the validated heights); engine _static z_to_height map; run.py refuses testbed.toml z_negative_up = true;
tools (replay, calibrate via load_sites / check_z_convention) refuse session.json with z_negative_up = true.
mtrs_offset_deg 66.5 must be re-calibrated (adapter remounted 10-19, MTRS serviced). 13 tests OK.
Z CONVERSION OF ALL DATA (2026-10-28, user request: no z scale anywhere, shareable database with real values):
every dataset recorded before the repair converted in place to real mm, z up: z_new = -0.6 * z_old (exact
decimal; -600 -> 360, -300 -> 180, -200 -> 120, -100 -> 60, 0 -> 0) by
testbed_dev/gantry_reparation/convert_z_to_real_mm.py (idempotent; manifest z_conversion_manifest.json =
old -> new folder names + loose CSVs). Converted: CSV columns z_cmd_mm, z_mm, z_target_mm, est_gantry_z_mm;
"# z_mm:" headers of fft/*.csv and exp01 p*_fft/wave.csv; session.json plan_config.z, axes_mm.z, gantry
workspace z ([-700, 0] -> [0, 420]), view.z_negative_up -> false, demo config.region_z + positioning (base
0.858, no z_ref/scale), exp03 position_mm; "z_conversion" record (formula, reason, previous_name); folder
names (z-600to-300 -> z180to360, z-200to0 -> z0to120, z-300 -> z180, demo z-600to0 -> z0to360, exp02 too)
in database_acquisition/data, demo/data, testbed_dev/data/exp01|02|03 and the analysis copies (Calibration,
Estimation_with_2LEDs, Experiment_01_3D_estimation, Lambertian_order_LED_500khz/points.csv,
RSS_Distribution/points.csv). NOT converted: campaign_20261021-170303 (simulated test, old convention, can be
deleted). Originals: simulation_VLP_backups/2026-10-28_before_z_real_mm/ (outside the repo, 24,149 files).
Verified vs backup: 6,509,696 z values = -0.6 x original, 50,258,704 other values identical, 23,064 headers;
the rebuilt plans match the saved positions (campaign 18-10, 1772/1960, can now be loaded/continued).
Results identical before/after (old geometry vs no scale): replay 3.66 cm (K5 3.73, cross 3.66), calibrate
A 0.062707 m 6.0918, Calibration results.json / other_leds / led_height, executive-summary numbers.json,
MATLAB experiment 01 + 2LEDs known/unknown yaw (all result CSVs). MATLAB geometry: H_base_cal_m = 1.038 at
z_cal_mm = 180, Z_pd = H_base_cal + (z - z_cal)/1000 + elevation; the gantry-Z diagnostics now print
"z ratio" = real / recorded travel (1 = correct; the old data gives 1.08 = 0.647 / 0.6). make_figures.py:
fig_zaxis "as commanded" case rebuilt explicitly with FAULT_TRAVEL_RATIO = 0.6 (historical diagnosis, the
only place where 0.6 remains). experiment01_report.tex keeps the original commanded z (note at the top).
In the notes below (before 2026-10-28) gantry z values are the OLD commanded ones (multiply by -0.6).
PUSH AFTER RENAMING DATA FOLDERS (2026-10-28): `git push` failed with HTTP 408 (315 MB). Cause: git's default
sparse pack walk (pack.useSparse) resends unchanged files whose folder was renamed (500 wave/*.npz of the 2-LED
copy = 243 MB, already on GitHub). Push such commits with `git -c pack.useSparse=false push origin main` (39 MB).
Root .gitignore now ignores __pycache__/, *.py[cod], LaTeX build files (*.aux, *.fls, *.fdb_latexmk,
*.synctex.gz, *.toc; *.log / *.out only under CAMBRIDGE/analysis because ExpValidation_Journal versions
run.log), Office lock files (~$*) and MATLAB autosaves (*.asv). Older build files of other projects are still
tracked (not removed).
OPTIONAL MTRS (2026-10-20, the MTRS went to Thorlabs for repair; presented as a feature, never as a fault):
[modes] mtrs = "real" | "sim" | "none" and mtrs_optional = true -> Testbed.connect() drops a failing MTRS
(tb.mtrs = None, tb.has_mtrs False, tb.mtrs_status "not connected (...)"); `run.py --no-mtrs` = mode none.
Engine: plan config `use_mtrs` (make_plan forces it to tb.has_mtrs; a loaded campaign keeps its value);
use_mtrs False -> K=1, offset 0, tilt fixed 0, no MTRS command, angle/tilt columns EMPTY in points/plan/
trajectory (angle_deg = reading if an unused MTRS is connected), session.json "orientation", folder
tail "fixedOrient_pd<deg>" instead of "K..-off.._pd.._tilt..". A campaign with use_mtrs True cannot be
continued without the MTRS (plan error). UI: header "MTRS not connected" (grey italic), MTRS_IDS inputs
disabled, MTRS panels greyed (.mtrs-panel.unavailable), Orientation note. demo/run.py and exp01 pass
mtrs_optional False (they need the MTRS); the demo also refuses mtrs = "none".
Incident 2026-10-13 (sessions 103703, 113114 with 10 and 5 samples x 1 Mpts): VI_ERROR_IO in the middle of
a waveform transfer, then VI_ERROR_TMO/NCIC; the scope's USB interface hung (front panel Run/Stop red, no
answer to *IDN? even after device clear or reopening the session; Windows logged no USB disconnect). Only
replugging its USB cable / power-cycling recovers it. The 2-sample session that morning was fine. Changes:
waveforms transferred as BYTE when acquire_type is NORM/PEAK (WORD had the low byte always 0 -> half the
USB traffic, uint8 codes in wave/*.npz), :SINGle completion polled every 20 ms (was 5 ms),
`Scope.recover()` reopens the VISA session and sets `alive=False` if it still fails (restore/close then
skip commands instead of hanging), the engine re-applies the record setup (`_reapply_scope_setup`) before
retrying / after Resume, and pauses with replug instructions. The laptop runs the Balanced plan with USB
selective suspend enabled (suggested: disable it, scope on a direct USB port, not a hub shared with the MTRS).
Stress tests 2026-10-13 (scope alone, 1 Mpts BYTE records back to back, ~0.78 s each): chunk_size 4 MB ->
lock-up after 205 transfers; 256 kB -> after 590 (VI_ERROR_SYSTEM_ERROR). Known Keysight KB issue
("InfiniiVision-X ... connection loss during long, repetitive waveform data transfers over USB"): fixes =
scope Utility > I/O > Configure USB > Compatibility Mode, and/or a USB 2.0-only hub. The scope is on the
laptop's internal Genesys hub (VID_05E3 PID_0610, shared with internal devices) under the AMD USB 3.10 xHCI;
the MTRS is on the root hub. pnputil /restart-device (admin) does NOT unfreeze it: the user must unplug USB,
power-cycle the scope, then reconnect. Yesterday's sessions had only ~43 transfers of 1 Mpts in total.
More tests (1 Mpts back to back): *OPC? sync after :SINGle -> lock-up after 150; scope moved to a port
directly on the root hub (MTRS moved to the internal hub) -> lock-up after 60. Neither helps; the failure looks
random per transfer (~1/60-1/600). Compatibility Mode was already enabled. No USB 2.0 hub, single Ethernet
port (gantry). 20 ms records (200 kpts, 5x less data), :SINGle back to back -> lock-up after 285: the
size barely matters, the number of STOP/:SINGle/poll cycles does. Sessions with :DIGitize + *OPC? on 10-12
(148 small records) never failed. Next test: :DIGitize instead of :SINGle polling (stress script
%TEMP%\scope_stress3.py --mode digitize).
LAN test (laptop Ethernet temporarily moved from the gantry to the scope; scope set to manual IP
192.168.3.50/24, ports 111/4880/5025 open): over HiSLIP the FIRST 1 Mpts read crashed inside Keysight VISA
(`OSError: access violation` in viRead) and the scope locked up again (ping OK, no SCPI on LAN or USB).
Installed: Keysight IO Libraries Suite 2026 Update 1 (21.4.204), VISA shared 8.0.7331, installed 2026-10-02.
Hypothesis: VISA aborts/corrupts large reads -> the scope firmware hangs on an aborted transfer. Test
without VISA: %TEMP%\scope_socket_stress.py (raw TCP socket to port 5025, same capture cycle).
RESULT 2026-10-13: raw socket over LAN = 1500 captures of 1 Mpts back to back in 17.4 min, 0 errors,
0 wrong records, 0.69 s per capture (VISA USB: 0.78 s and lock-ups after 60-590). => Keysight VISA is the
culprit (USB and HiSLIP). Options: LAN + socket transport (needs a switch: single Ethernet port is for the
gantry), older IO Libraries / NI-VISA over USB, or pyvisa-py over USB (WinUSB driver).
But then, through the driver over the socket with STOP/:SINGle polling: total freeze (no ping, front panel
dead) after 530 -> the root cause is the STOP/:SINGle/poll/RUN cycle at a high rate (VISA made it worse).
FINAL SOLUTION (2026-10-13): oscilloscope on LAN through `hardware/scpi_socket.py` (address
"TCPIP::192.168.4.50::5025::SOCKET"), acquisitions with `:DIGitize` + `*OPC?` (no polling) and the scope
kept stopped during a session (record() only sends :RUN when no record is configured; restore_record()
sends :RUN). Test: 1500 records of 1 Mpts in batches of 10, 0 errors, 0.55 s per record; a full app
session (sim motion, 6 points x 10 samples) OK. Network: gantry on the USB-Ethernet adapter ASIX AX88772B
("Ethernet 3", PC 192.168.3.10), scope on the built-in Realtek port ("Ethernet", PC 192.168.4.100,
scope 192.168.4.50) - different subnets on purpose. The Realtek port has energy saving enabled
(not changed). `_find_fft` re-shows a Math FFT left hidden by an interrupted session.
If configure_record runs while the scope was left in the session setup (failed restore), the "previous
settings" saved are the session ones: restore the scope by hand first.
Lab fact (2026-10-13): the PD signal is dominated by ~100 Hz ambient-light flicker (~120 mVrms, peaks
~220 mV at 75 mV/div = +/-300 mV screen, only x1.4 headroom) while the LED tones are 1-16 mVrms; it does not
bias the tone amplitudes but limits the vertical scale (lights off -> finer scale, less clipping risk).
Studied frequencies for exp01 are `FREQUENCIES_KHZ` (points.csv gets per-frequency columns
`<f>kHz_fft_<units>` from the scope FFT and `<f>kHz_wave_Vrms` from the raw waveform). The scope FFT
bin can be much wider than `led_freq_band_hz` (610 Hz measured at 700 kHz), so `fft_peak` searches at
least +/-1.5 bins.

## Layout (paths below relative to `database_acquisition/` unless they start with `testbed_dev/`)
- `config/testbed.toml`: the ONLY place for device parameters (IP, workspace, speeds, tolerances,
  serials, scope address/channel, LED frequency source, real/sim modes, motion wait policy, view
  orientation). Configured once by the investigator; experiments must not duplicate these values.
- `hardware/testbed.py`: `Testbed` reads the config, builds real or simulated devices, connects/closes
  them (context manager) and provides joint methods: `pose`, `check_pose`, `move_to_pose`, `wait_pose`
  (raises `Stopped`/`TimeoutError`/`RuntimeError` and stops the devices), `go_to_pose`, `stop`, `info`.
  `Testbed(devices=(...), modes={...})` selects a subset or overrides modes.
- `hardware/{gantry,mtrs,scope}.py`: drivers; shared logic lives in `GantryBase`/`MTRSBase`/`ScopeBase`
  (`arrived`, `outside_workspace`, `valid_angle`, `led_frequency`, `led_peak`), which `sim.py` reuses.
  Constructor parameter names equal the TOML keys (`Gantry(**cfg["gantry"])`).
- `testbed_dev/basic_tests/{GANTRY,MTRS,SCOPE}`: standalone per-device tests (run from their folder;
  independent of config).
- `testbed_dev/experiments/exp01_point_acquisition.py`: GUI point-by-point acquisition (comments still in
  Spanish; private); only experiment parameters at the top. Output: `testbed_dev/data/exp01/exp01_<date>/`.
- `testbed_dev/experiments/exp03_FrecuencyResponse/exp03_frequency_response.py`: console-only frequency sweep
  of ONE LED driven by one of the TWO WaveGens of the measuring MSO-X 4154A (hyperparameter `WGEN` = 1 | 2,
  `:WGEN<n>:FREQuency`; ":WGEN" without number = WaveGen 1, which was at 700 kHz with output ON on 10-13);
  the program never turns the output on: it stops with a message if it is OFF;
  PD position typed in the console (or `--pos X Y Z`), gantry + scope only (no MTRS). Per frequency:
  N_SAMPLES x RECORD_MS records (`Scope.record`, :DIGitize, LAN), peak of the Python FFT (Hanning, whole
  record) at f within +/-FFT_BAND_HZ. Hyperparameters F_START/STOP/STEP_HZ (default 5 kHz..1 MHz step 5 kHz).
  Output `testbed_dev/data/exp03/exp03_<date>/`: frequency_response.csv (frequency_Hz, amplitude_mVrms only,
  written incrementally), session.json (settings, std per point), frequency_response.png. Restores the WGEN
  frequency and the scope settings at the end. `--sim` (sim scope = a single LED at f, flat response),
  `--no-show`. Verified in sim (200 points, 1.5 min); not yet run on the real hardware.
- `app/` (formerly `tests/experiments/exp02_database/`, "exp02"): database acquisition
  (XYZ grid x K MTRS angles theta_k = (angle_offset_deg + 360k/K) mod 360, default offset 65 deg; measured
  in increasing MTRS angle). Run `python app/run.py [--sim] [--port] [--no-browser]
  [--output]`. `run.py` (entry, defaults at the top) starts `Testbed`, `engine.Engine` (plan, threads for
  telemetry / scope / runner, pause-resume-stop, auto-pause on errors, saving) and `server.py` (stdlib
  HTTP + Server-Sent Events on 127.0.0.1:8765). `web/` is a no-build HTML/CSS/JS UI that only sends
  commands; all control and rigor stay in Python. pyvisa is used only from the scope thread
  (`Engine.scope_call`). `pd_tilt_deg` is metadata of the 3D-printed mount: never sent to the MTRS (its
  tilt stays at `tilt_target_deg` = 0). Output folder name DESCRIBES the campaign (2026-10-17, same format in
  database_acquisition, demo and the legacy exp02 folders; helpers in `hardware/utils.py`: name_tail,
  folder_name, unique_dir; `engine.campaign_name`, demo `storage.demo_name`):
  `campaign_<YYYYmmdd-HHMMSS>_grid<nx>x<ny>x<nz>-xy<a>to<b>-s<step>-z<a>to<b>_K<K>-off<deg>_pd<deg>_tilt<v>|tiltU<a>to<b>_<ms>ms[x<n>][_p<passes>][_<label>]`
  (decimals with "p"), demo: `demo_<date>_random-xy..-z..|manual_K.._pd.._tilt.._<rec>`. All 21 existing
  folders (database_acquisition/data, analysis/Experiment_01_3D_estimation, testbed_dev/data/exp02,
  demo/data) were renamed on 2026-10-17; each session.json keeps `former_name` (e.g. campaign_20261014_185628,
  session_20261013_182008). Any folder with session.json can be continued. Continue an interrupted campaign: `Engine.list_campaigns()` (unfinished =
  points.csv rows < n_meas), `Engine.load_campaign(name)` rebuilds the plan from session.json plan_config
  (incl. tilt_seed), checks contiguity/consistency, removes a cut last row, loads `done` from points.csv and
  sets `next_index`; `start()` then calls `_reopen_session()` (append mode) instead of `_open_session()`.
  session.json stores `resumes`, `scope_user_settings` (restored on continuation instead of the current scope
  state) and n_done (updated every 200 measurements and on error pauses). API GET /api/campaigns,
  POST /api/campaign/load; UI panel "Continue a campaign", Start button reads "Continue".
  run.py tees stdout/stderr to `logs/acq_<date>.log` (timestamped, git-ignored; `--no-log`); measurement
  failures also print the traceback. Campaign 20261013_182008 (141x141 grid, 10 mm, K=1, 100 ms): 3879/19881
  done in 2.4 h (~2.2 s/measurement), measurement 3880 failed at 20:44 (cause unknown: no log yet) and it
  stayed paused until the PC restart. Continued 10-14 10:24 from 3880; measurement 5942 failed at 11:41
  (2062 captures later): ConnectionResetError (WinError 10054) inside `:WAVeform:DATA?` recv, scope front
  panel frozen again -> with :DIGitize over LAN the scope firmware still freezes randomly, ~1 per 2000-5000
  1 Mpts captures (1.3-2.4 h). No link events, EEE / Power Saving already disabled. After that power cycle
  WaveGen 1 came back with output OFF (it drives the 700 kHz LED). Since then: `AUTO_RESUME` (run.py,
  Engine(auto_resume=True)): while paused with the scope dead (`_scope_dead`), `_scope_answers()` every
  SCOPE_CHECK_S = 15 s and continues by itself; `Scope.wgen_state()/set_wgen()`, the WaveGen state at start
  is stored in session.json `wgen_at_start` and `_check_wgen()` restores outputs/frequencies that were ON
  (after every recovery and when continuing a campaign). Campaign 20261013_182008 has no wgen_at_start:
  the reference is read at Continue, so WaveGen 1 must be ON before pressing it. Older output `data/session_<date>[_label]/`
  (sessions recorded before the split are in `testbed_dev/data/exp02/exp02_<date>/`): points.csv (compact,
  one row per measurement), plan.csv, trajectory.csv, fft/mNNNNN.csv, wave/mNNNNN.npz, session.json, README.txt.
  The plan is compact (sites list + `plan_measurement(plan, i)`, no per-measurement dicts) so plans of
  10^5-10^6 measurements work; `MAX_MEASUREMENTS` (5e6) is only a memory guard, long plans get a warning.
  Time estimate (`estimate_times`) uses the NOMINAL speeds from testbed.toml (sim devices are sped up by
  `sim_speedup`) and constants calibrated on real data: MTRS trapezoid 1.5 deg/s, 1.5 deg/s2 (72 deg = 49.1 s);
  gantry 50 mm/s with ~160 mm/s2 effective (MOVING 6.75 s for 300 mm, 8.73 s for 400 mm, incl. arrival);
  acquisition time measured at Preview with the real scope (model 0.30 s + 0.65 us/point [+1.4 s with
  scope_fft] for the simulated scope) + saving. Checked against 3 real exp02 sessions: -2 to -7 %.
  Record per sample: `record_ms` (default 100 ms; 0 = oscilloscope settings) at `record_fs_msa`
  (default 10 MSa/s); set at Start / Preview and restored at the end. `scope_fft` (default False): FFT from
  Python over the whole record; the scope FFT display is hidden during the session (the UI shows the Python
  FFT of the last measurement) and restored at the end. fft/mNNNNN.csv is reduced to <= 4000 bins (max per
  group); full resolution is recomputable from wave/*.npz (codes + y_increment/y_origin/y_reference).
  UI: light, plain style (university tool, title "Database Acquisition Tool"); the configuration panel is
  a collapsible sidebar (button at the top left); Start/Pause/Stop stay in the header; Top view / 3D view
  (orbit, wheel zoom, double-click reset). UI screenshot without hardware: `run.py --sim --no-browser` and
  `msedge --headless=new --screenshot=... "http://127.0.0.1:8765/?snapshot=1&view=3d&config=0&color=500kHz"`
  (`?snapshot` avoids the never-ending SSE stream).

## Hardware facts (verified)
- Gantry igus DLE-RG-0012-BLDC at 192.168.3.11:3920 (PC 192.168.3.100/24); iRC simulator 127.0.0.1:3921.
  Real controller firmware V980-14-003-3 (simulator V980-14-004-4): Move Cart acceleration parameter
  needs >= V14-004-1, so it is omitted on the real robot. Cartesian Z = -A3; workspace X,Y in [0,1400],
  Z in [-700,0]. Per the investigator, in this setup Z = -700 is the HIGHEST PD position and Z = 0 the
  lowest (`[view] z_negative_up = true`; exp02 draws -700 at the top of the Z bar and 3D view). cri_lib hard-codes a 0.1 s connect timeout and the first
  TCP connect can take ~1 s -> always retry connect with a new CRIController. The simulator reports
  E-stop not OK (normal). A started Move Cart completes even if the CRI connection drops.
- MTRS = Kinesis DeviceType 117 -> `BenchtopDCServo` (not BenchtopStepperMotor); channels "MTRS Rotate"/"MTRS Tilt",
  possibly different serials. Rotation max 1.5 deg/s. Homing is done in Kinesis; Kinesis must be closed before
  connecting. LinearRange mode keeps rotation in [0,360] so the PD cable never winds.
- Scope is an Agilent MSO-X 4154A (not the MSOX6004A). Never send *RST/:AUToscale (its WGEN drives the LED).
  Scope FFT = Math function `:FUNCtion<m>:OPERation FFT`, read via `:WAVeform:SOURce FUNCtion<m>` (x in Hz).
  VISA may list the serial in lowercase; `VI_ERROR_NCIC` on open means another program holds the instrument.
  Measured 2026-10-09: waveform record = 10 x timebase (51 us/div -> 10200 samples at 20 MSa/s, even if more
  points are requested); the scope FFT = Hanning over that record zero-padded to 32768 points (bin 610.35 Hz,
  true resolution ~2-3.7 kHz); FFT span/center only select the displayed/downloaded bins. One synchronized
  acquisition (:DIGitize + FFT + waveform) takes ~1.05 s. The lab has 4 LEDs at 300/500/700/900 kHz (WGEN = 700 kHz).
  Since 2026-10-12 the investigator uses Digitizer mode (10 MSa/s, 100 kpts requested, 500 us/div):
  records are 50,000 points = 5 ms. Profiled 2026-10-12: the slow part is NOT the USB transfer
  (50 kpts 35-170 ms, 1 Mpts 0.64 s) but the scope computing its own Math FFT after every acquisition
  (~1.4 s with 50 kpts, ~2 s with 1 Mpts; queries block until it finishes). :DIGitize + *OPC? took ~2.8 s;
  `record()` now uses :STOP/:SINGle + polling the Run bit (bit 3 of :OPERegister:CONDition?). With
  `record(..., scope_fft=False)` the scope FFT display is turned off during the capture and the FFT is
  computed in Python (`spectrum_vrms`, Hanning, same values as the scope within ~1 %).
  :WAVeform:DATA? only returns on-screen data -> record length = 10 x timebase. `configure_record(s, fs)`
  sets :ACQuire:POINts (2x, RUN halves), :ACQuire:SRATe, then :TIMebase:SCALe (this order; Digitizer mode
  rejects a timebase longer than memory/rate) and retries the timebase; the 4154A may answer "-222 Data out
  of range" while applying 10 ms/div, so actual values are checked. Max request 4 Mpts (8 Mpts rejected).
  :ACQuire:POINts? describes the LAST acquisition (half in RUN, full after :SINGle), not the request, so
  `restore_record()` requests 2 x on-screen points. Measured: 100 ms at 10 MSa/s (1 Mpts) = ~1.1-1.4 s per
  sample with the scope FFT hidden. Waveforms are saved as raw uint16 ADC codes + scale (lossless).
  `connect()` sends a device clear first: a previously interrupted session leaves the scope answering
  VI_ERROR_IO to *IDN?. After any VISA error the exp02 scope thread calls `Scope.recover()` (device clear +
  drain errors): a timed-out query otherwise desynchronises later ones ("-420 Query UNTERMINATED",
  "-221 Settings conflict", seen 2026-10-12).
  IMPORTANT (measured 2026-10-12): with the Math FFT displayed, the 4154A reduces the channel record to
  ~62,500 points (50 ms -> 62,500 pts at 1.25 MSa/s instead of 500,000 at 10 MSa/s) and its FFT then only
  reaches fs/2 (625 kHz): 700/900 kHz were empty in the FFT and aliased in the waveform (+1.5-4 % bias).
  exp02 therefore rejects `scope_fft` with records > 62,500 points and `_check_record` refuses to save (and
  pauses) any sample whose point count/sample rate differ from the plan or alias the studied frequencies.
  Session exp02_20261012-173036_grid3x3x2-xy100to1300-s600-z0to180_K1-off65_pd15_tilt0_50ms (50 ms + scope FFT) is affected: use only its 300/500 kHz columns.
  LED generators are ~1.1-1.3 ppm off nominal (measured 2026-10-12 from 43 records of 100 ms, spread
  < 0.01 Hz: 299999.654 / 499999.456 / 700000.834 / 900000.984 Hz). With 100 ms records the lock-in at the
  NOMINAL frequency (`<f>kHz_wave_Vrms`) reads 0.2 / 0.5 / 1.1 / 1.6 % low. By the investigator's decision
  the acquisition code works only with the nominal frequencies (simple, general for other experiments);
  any correction belongs to the analysis stage (raw waveforms are saved). Do not reintroduce "tone" /
  real-frequency handling in the acquisition code.
  The LEDs recorded in points.csv (number and frequencies) are configured in the exp02 UI ("LEDs" panel);
  duplicate or non-positive frequencies are rejected.
  exp02 `n_passes`: the whole route is repeated (odd passes reversed when serpentine_xy; angle order keeps
  alternating per visit, so no long gantry/MTRS moves between passes); `pass` column in points/plan.csv.
  The parent repository (simulation_VLP) .git is already ~1.4 GB because session data were committed;
  the new standalone repository ignores `data/`.
  `SimScope` emulates this (4 Lambertian LEDs, same FFT format).

## Analysis of real data (`CAMBRIDGE/analysis/`, MATLAB R2026a, one script per folder)
Scripts follow the same style: commented hyperparameter block at the top, `export_figures` (PNG 300 dpi +
FIG in `figures/`), top views in the acquisition-tool orientation (`app_orientation`: Y horizontal growing
to the left, X vertical). The investigator adds `close all` and edits the hyperparameters directly.
Headless check: `matlab -batch "run('script.m')"` from the script folder (local functions cannot be
called from outside the script).
- `RSS_Distribution/plot_rss_distribution.m`: heatmaps + 3D surfaces of the 4 LEDs (XY scan, PD horizontal).
- `Frecuency_Response/plot_frequency_response.m`: exp03 response, linear/dB.
- `Lambertian_order_LED_500khz/estimate_led_pattern.m`: RSS = A R(psi) L(phi)/d^2, PD horizontal so psi = phi
  [Notes of 10-15/10: gantry z = OLD commanded values; data now converted, z_new = -0.6 z_old.]
  (only R*L is identifiable: m depends on the assumed PD model). Calibration scan at gantry z = -300 with
  h = H_LED - H_PD = 3 - 1.13496 = 1.86504 m (H_PD = 103.8 + 9.696 cm). LED 500 kHz at (270, 890) mm
  (grid maximum); joint fit of A, m, LED XY with SQ gives (281.1, 904.8) mm. SQ: staged m = 6.15,
  joint m = 5.71, joint_xy m = 5.60. The scan shows 1-2 % steps after the overnight resume (LED/gain drift).
- `Experiment_01_3D_estimation/estimate_3d_positions.m`: campaign_01 (PD on the gantry, 15 deg adapter,
  K = 10 MTRS angles). Reuses `simulations/` estimators via `cambridge_setup` (cos/cos^mR: rx_estimate
  GLS/WLS/NLS_TCOM; SQ: pd_fit_estimate ratio_gls/ratio_wls/joint_nls) and refits A, m from the
  calibration scan with the same PD model and LED position. Frame: X, Y gantry (m), Z = height above
  the floor (up): Z_pd = H_base(1.038 m at gantry z = -300) + gantry_z_scale*(-300 - z)/1000 + 0.09696
  (gantry base -> PD centre, MTRS + adapter); LED at Z = 3 m, normal [0 0 -1]; PD normal
  [sin t sin a, sin t cos a, cos t], a = theta - offset (tilt towards +Y at theta = offset; increasing
  theta turns it towards +X). The investigator once wrote [0, cos15, -sin15]: the data reject it. Range
  recovery = exact dual of F_broadcast_Konly/core/broadcast_distance.m (eta = sum(y h)/sum(h^2),
  d = sqrt(A cos^m(phi)/eta)); with NLS it is already the position ML. The RSS shape over K gives a real
  MTRS offset of ~67.5 deg (same on both levels and PD models, default orientation_fit = 'offset' cross
  height); the tilt is NOT identifiable apart from the PD slope (13.8-14.7, cos needs 25) -> keep 15.
  Open issue (2026-10-15): at gantry z = -600 the estimates sit ~9-11 cm below the nominal height, from
  both direction-only triangulation (LED Z = 2.99 m, level offset -93 mm) and amplitude; with
  gantry_z_scale = 0.667 SQ+NLS gives 3.3 cm mean (nominal geometry 8.2 cm, 2.7 cm at z = -300).
  To verify: tape-measure the PD height at gantry z = -300 / -600. Report: report/experiment01_report.pdf.
  The 1.038 m base height must be at gantry z = -300 (at z = 0 the data give 27 cm errors, LED at 3.27 m).
  Campaign folders (2026-10-15): campaign_20261014-185628_grid5x5x2-xy100to1300-s300-z180to360_K10-off65_pd15_tilt0_100ms (z -600, -300) and campaign_20261015-000723_grid5x5x3-xy100to1300-s300-z0to120_K10-off65_pd15_tilt0_100ms
  (z -200, -100, 0; same XY grid and K = 10 angles), analysed together via `campaign_dirs`. The second
  campaign confirmed the vertical compression out of sample: nominal geometry gives a vertical bias linear
  in z (-11.5 ... +9.7 cm), real/commanded travel 0.647 (estimated heights) / 0.632 (direction-only
  triangulation); with the a-priori gantry_z_scale = 0.667 all 5 levels give 3.6-3.75 cm (125 sites: SQ+NLS
  3.69 cm) and in-situ A (0.0605), tilt (14.80 deg) and triangulation become height-independent; cos^1.9
  stays inconsistent. Fitted MTRS offset drifts 67.55 -> 67.06 deg in acquisition order (10 h).
  MEASURED (tape, 2026-10-15): gantry_z_scale = 0.6 (real vertical travel per commanded mm), now the
  default. Final result, 125 sites, K = 10: SQ+NLS 3.92 cm mean (RMSE 4.30, P90 6.73), SQ+GLS 3.91,
  nominal offset 65 deg 4.98; per level 3.1 (Z 1.315 m) ... 4.6 cm (Z 0.955 m) with a residual vertical
  bias +0.5 ... -2.3 cm (in-situ m drifts 5.98 -> 5.39 with distance: cos^m LED model limitation);
  H_led = 3.00 m is the best value; LED (281.1, 904.8) gives 3.66 cm. K study (0.6): K = 5 -> 4.00,
  K = 3 -> 5.20 cm (offset fixed from K = 10).
  `k_study = true`: error vs K with near-uniform subsets of the measured angles (all rotations); SQ+NLS,
  z scale 0.667: K = 10 -> 4.8 cm (nominal 65 deg) / 3.65 cm (offset fitted once with K = 10), K = 5 same,
  K = 3 -> 5.8 / 4.7 cm, no failures. Campaign timing (campaign_01, real): 27.2 s per 36 deg MTRS step,
  8.5 s per site change -> per step ~ step_deg/1.5 + 3.2 s; 500 measurements took 3.52 h.

## ISAC collaboration (`CAMBRIDGE/isac_colab/`, 2026-11-17)
- SELF-CONTAINED folder (user copies it to the lab PC "LRDC_" that hosts the M8195A, then
  `py -3.12 -m venv .venv` + `pip install -r requirements.txt`): never import from database_acquisition / testbed_dev.
  Lab PC = AWG (TCPIP0::localhost::inst0::INSTR) + scope by USB VISA (MY63420113, a different MSO-X 4154A from the
  laptop one MY64080105) + gantry + MTRS (user decision). Local `.venv` (Python 3.13, pinned versions = the
  database_acquisition ones: numpy 2.5.3, scipy 1.18.1, matplotlib 3.11.2, PyVISA 1.16.2, openpyxl 3.1.5,
  pythonnet 3.2.0, cri_lib zip of commit 21995a1 so no git is needed). Code in English.
- Source: colleague's `communication_software/ICS_python` (interactive console, cmd launchers). Ported to `isac/`:
  modem.py + processing.py (black-formatted, logic unchanged; pilot_fft removed; position_input(state) without
  the 1..5 orientation label + validate_windows), experiment.py (prepare / process / summary = ICS workflow without
  MATLAB bridge, scan, pilot export), instruments.py (Rig methods check/transmit/capture/stop/disconnect/recover;
  Keysight DLL dir added in Python = former START_ICS_KEYSIGHT_FIX.cmd; capture returns raw WORD `codes`, saves
  nothing), storage.py (session folder, CSV + results.xlsx + wave/cNNNNN.npz), sim.py (SimRig), plotting.py,
  devices.py. Bit-identical to ICS (packet, plan, 11.1 M-sample AWG frame, upload chunks, full result dicts on 9
  synthetic cases; check script was %TEMP%/isac_port/compare_ics.py).
- Waveform (ICS config.py test of 13/11): 500 kHz pilot slot 12 ms (1 + 10 + 1 ms) + OFDM 64-QAM 15 frames
  10.4448 ms (33 carriers 305-794 kHz, NFFT 1024, CP 64, 2 QPSK training + 8 payload); cycle 22.4448 ms, 359 MB;
  capture 10 ms/div, 2 Mpts, 20 MSa/s -> ~3 cycles. Other LEDs must be off (OFDM band / pilot purity band).
- User decisions: AWG waveform REUSED if the loaded record has the planned length and the read-back blocks match
  (boundaries + 32 evenly spaced), else backup (data/awg_backups/<time>/) + upload; instrument / motion errors
  PAUSE the plan (Resume retries, Skip writes a row with `error`); comm failures are data; GUI = plan + manual
  (exp01 style, matplotlib); raw records always saved; `data/` git-ignored.
- Scripts: 01_check_instruments.py (read only), 02_single_capture.py [--sim] (ICS sequence + summary),
  03_isac_acquisition.py [--sim] (GUI; hyperparameters at the top; devices in config/devices.toml).
  Tests: `.venv\Scripts\python.exe -m unittest discover -s tests -t .` (51 tests, ~35 s; includes the engine with
  simulated devices). Not yet run on the real AWG / scope / gantry / MTRS from this folder.
- 2026-11-19: figures/cNNNNN.png per capture (record + whole-record spectrum 0-5 MHz + constellation;
  isac/plotting.save_capture_figure, OO API so the engine thread can save; ~0.7 s) in 02 and 03 (`SAVE_FIGURES`);
  GUI has a spectrum panel. The pilot peak in the whole-record spectrum = pilot RMS x 12/22.4 (duty cycle).
- First lab tests (laptop, 2026-11-18): AWG via the M9502A USB (-U20) + SFP 4.4.1.0 on the laptop
  (`TCPIP0::localhost::inst0::INSTR` and hislip0 both answer), scope MY63420113 USB, gantry on "Ethernet 3".
  Upload 359 MB worked; reuse works. Results: lights on -> 0 frames (flicker 110 mV p-p forces 59 mV/div,
  LSB 1.98 mV); lights off + 16 mV/div -> still 0 frames: a 35 kHz-spaced interference comb (2-5 MHz, ~4 mVrms,
  also lines in the OFDM band) kills the unfiltered sync correlation (0.31 < 0.35); offline low-pass 1.2 MHz ->
  sync 0.93, BER 0.098. Session 181830 (AC coupling, pilot 4.80 mVrms): 60/60 frames, EVM 14.4 %, BER 0.031
  (avg 0.020) = 64-QAM theory at ~17 dB. Comb is electrical (stays with the PD covered and the AWG off); it was in
  the October LAN-scope data ~8x weaker -> suspected USB ground loop / laptop charger. PD gain 20 dB (800 kHz BW).
  Pending user decisions: optional pre-sync low-pass, qam_order 16/4, scope HRES option, band-passed GUI record.
- 2026-11-19 lab (laptop): AC coupling + ~10 mV/div + lights off -> 60/60 frames, BER 1.5e-3 (avg 2.9e-4); with
  CH1 BW Limit ON (25 MHz analog filter: Normal mode at 20 MSa/s keeps 1 of 250 ADC samples, so noise up to
  1.5 GHz aliased into 0-10 MHz) floor 0.143 -> 0.099 uV/rtHz, EVM 7.8 -> 5.7 %, BER 1.3e-4 (12 errors), avg
  2.1e-5 (2) ~ MATLAB baseline (3 errors / 0). Comb 2-5 MHz unchanged (1.6 mVrms, real, < 25 MHz).
  session.json now stores `scope_settings` (start) and, in 03, `scope_settings_end` (read_scope_settings: read
  only, failed queries recorded as text, error queue drained); 01 prints BW limit. 52 tests.
- 2026-11-19: rate / SNR columns (isac/storage.rates, built on an uncommitted rates() found in the file):
  goodput_Mbps (correct payload bits / expected-frame airtime; rejected frames = 0; caveat: at high BER random
  bits still count ~50 %), goodput_avg_Mbps, goodput_cycle_Mbps, rate_nominal(_cycle)_Mbps = ICS Nominal* fields,
  shannon_est_Mbps, snr_comm_dB = -20 log10 EVM, snr_pilot_dB = 20 log10(pilot / sqrt(N0/2T)) from the local noise
  density (the window-to-window std of 3-4 windows jumped 65-86 dB). Per-slot goodput in ofdm_slots. Column order:
  pilot -> rates -> comm. goodput_frames_Mbps = error-free accepted frames only (packet goodput, no FEC).
  User removed 04_reprocess_session.py (no reprocessing tool) and kept only 2 good sessions in data/
  (isac_20261119-185139_single, isac_20261119-185716_grid5x5x1_K5; tables rebuilt with the current columns).
  Column definitions: isac_colab/COLUMNS.md (keep it in sync with isac/storage.py). 1-pose test (100, 100, 100), K=5 manual: pilot 5.36-6.28 mVrms, 0-2 bit errors, goodput 2.275.
- 2026-11-23 session isac_20261123-192424 (3 sites x K=5, z=200, 15 deg adapter although PD_TILT_DEG=0 in metadata):
  analysis/ISAC_single_LED_results.pdf (only file; build in %TEMP%/isac_report). OWP with TIM calibration, A x 0.5
  (1 Vpp): 13.9/16.1/15.5 cm, common direction bias 3.4-3.9 deg (stage zero; internal test offset ~74 deg -> 7.5 cm,
  not reported). Pilot-free test (%TEMP%/isac_report/csi_positioning.py): RSS from OFDM training |H| at 503.5 kHz
  x max|w|/(gain sqrt2) = pilot within +0.5 % (std 0.7 %), no calibration; positioning 11.5/15.6/14.7 cm (K=4 at
  site 3: no frame decoded at 1.1 mV), estimates 1.6-4 cm from the pilot ones; CSI precision 0.35-1.4 %.
  Leave-one-orientation-out link prediction (%TEMP%/isac_report/loo_link_prediction.py): NLS on K-1 orientations,
  predicted SNR = 20log10(RSS) + offset of the visited orientations -> RMSE 0.31 dB (max 0.76, n=14), same with
  CSI or pilot; baselines mean-of-visited 1.95 dB, nearest angle 2.09 dB; no-frame pose predicted 13.7 dB (link down).
- isac_colab prepared as its own GitHub repo (2026-12-07): README.md = full documentation incl. every column (COLUMNS.md
  removed); data/ versioned (79 MB, files < 2 MB), data/awg_backups/ ignored (~360 MB each); root .gitignore ignores
  CAMBRIDGE/isac_colab/data/ for the parent repo. devices.toml active = LAB LAPTOP (scope USB MY63420113 from the ICS
  config.py, gantry on the built-in Ethernet port 192.168.3.10/24); Kevin's laptop values commented (scope MY64080105,
  USB-Ethernet adapter). hardware/gantry.network_route() + 01 print which local address reaches the gantry. 54 tests.
  2026-12-07: pushed to github.com/kevin-acuna/isac_colab (parent: gitlink + .gitmodules entry, needed for the VS Code
  'S' badge). The 9 empty / no-signal sessions of 27/11 deleted; the TIM-calibration PDF moved out of the repo to
  CAMBRIDGE/analysis/ISAC_single_LED/ (+ amp_analysis.py, bitload.py; the PDF build scripts were lost with %TEMP%,
  same computations in PPTs/colab_single_isac/make_assets.py). README rewritten (quick start, collapsible columns).
  2026-12-09: AWG amplitude set ONLY in the soft front panel (devices.toml [awg] vpp removed; optional = strict check;
  receiver accepts <= 1 Vpp); read at every capture -> captures.awg_vpp. New table ofdm_carriers (snr_dB, evm_pct,
  gain_dB, bits_est = largest 2^b-QAM with uncoded BER <= target, b <= 10) + captures.bitload_est_Mbps; modem.decode
  exports perCarrierError/Reference/Gain. 02: console summary + per-carrier SNR + figure panels + comparison of
  the last COMPARE_LAST single sessions; LABEL -> data/isac_<date>_single_<LABEL>. 56 tests.
- Tx amplifier test 2026-11-27 (session isac_20261127-162144, SHF S126A 29 dB, P1dB 25 dBm, then ~10 dB attenuator;
  scope MY64080105): AWG 1 Vpp (+4 dBm) overdrives the amp -> tone only +11.7 dB (not +19), H2/H3 -20/-17 dBc (no amp
  -50 dBc), OFDM/tone ratio 1.75 (linear 1.00), EVM fixed 22 % (SNR 13 dB), BER 0.09 at every pose and PD gain, although
  the noise-limited in-band SNR rose to 33-44 dB. Noise is fixed in volts at the PD output (does not follow the PD gain).
  Positioning: pilot SNR 69-74 -> 79-85 dB, noise-only precision 1.2-1.7 -> 0.4-0.5 mm; errors set by the stage
  reference: best MTRS offset 72-75 deg on 23/11 (all 4-of-5 subsets) vs 66.5-67.3 on 27/11. Scripts in %TEMP%/isac_report
  (now in CAMBRIDGE/analysis/ISAC_single_LED). Fix: attenuator BEFORE the amp or AWG <= ~0.3 Vpp, drive sweep, keep PD gain 20 dB.
- Meeting deck for Rizwana (2026-11-27, `PPTs/colab_single_isac/`, 6 slides, English, ICS terms ToneRMS / AveragedBER /
  CombinedCriteriaMet / PositionEstimateComputed): `../../isac_colab/.venv/Scripts/python.exe make_assets.py` -> assets/*.png,
  numbers.json, ISAC_scan_summary_2026-11-23.xlsx (ICS summary.csv columns + new Goodput_Mbps, PositionError_cm from
  ToneRMS_mV: 13.9/16.1/15.7 cm); `py -3.14 build_deck.py` (imports final_meeting/build_deck.py helpers + master).
- Meeting deck for Rizwana (2026-12-09, `PPTs/colab_single_isac/2026-12-09/`, 10 slides, English): Tx amplifier of
  27/11, bit loading vs SNR gain, AWG level sweep (0.1-0.4 Vpp, 10 dB attenuator assumed), the two result slides of
  Luc_slides/ (assets reused), 'limited by the model' (TIM fig_bound + D2 error arrows: 88 % of the error energy common
  to the five heights of each xy), ML as a corrector (LISV ml_split_check numbers; FIRST CHECK on Cambridge: D3 live
  test corrected by the inverse-distance mean of the 5 nearest D2 residuals, no tuning: mean 4.10 -> 2.48 cm, P90
  6.73 -> 3.82 cm), joint-paper proposal for IEEE TMLCN (have / missing). Pipeline:
  `../../../isac_colab/.venv/Scripts/python.exe make_assets.py` (assets/*.png + numbers.json) then
  `py -3.14 build_deck.py` (helpers/master imported from Sumary_2026/build_deck.py, photo labels from
  Luc_slides/build_slides.py) -> `PPTs/colab_single_isac/2026-12-09 ISAC next test and ML correction - Rizwana.pptx`.
- Known risk: scope over Keysight VISA USB locked up in long database campaigns (see Incident 2026-10-13); the ICS
  capture uses :DIGitize + *OPC? (the safer pattern) but 4 MB WORD transfers. LAN socket is the fallback.

## Digital twin (`CAMBRIDGE/digital_twin_ows/`, own git repository, React + R3F; 2026-11-23)
- Commands (from that folder): `npm run dev` (open access, http://127.0.0.1:5173), `npx tsc -b`, `npx vitest run` (39 files,
  ~1350 tests, ~2 s). Playwright: the Chromium headless shell is not installed; run e2e with a temporary config that
  sets `use: { ...base.use, channel: 'msedge' }`. Its own AGENTS.md is git-ignored (absent). Code and UI in English, no comments.
- CAMBRIDGE preset = digital twin of the TIM testbed (`src/model/testbeds.ts`, `CAMBRIDGE_TWIN`, `gantryToTwin`): twin origin
  = centre of the 1.4 x 1.4 m gantry area (gantry X = Y = 0.7 m), room 3 x 3 x 3 m, LED-01 = 500 kHz LED at gantry
  (281.1, 904.8) mm and 3.0 m, m = 6.0918 (`halfPowerAngleFromOrder`), PDA100A2 75.4 mm2, SQ psi3dB 0.61 rad, FOV 90 deg,
  noise 3.2 uV per 100-ms record. W domain with 1 uW of RSS = 1 mV of tone: P_t = A 2 pi / ((m+1) A_PD 1e3) = 0.7368 W,
  per-sample variance (3.2e-9)^2 x 1e6 with N = 1e6. Three tilted-PD UAVs (15 deg, yaw 0/120/240 deg) with PD centres at
  gantry (0.4, 0.4, 0.955), (1.0, 0.7, 1.135), (0.7, 1.3, 1.315) m; K = 5 uniform, dwell 0.3 s, transition 1 s, periodic
  scans enabled (30 s), estimate + error overlays on. A browser that saved an older CAMBRIDGE template loads it instead:
  "Restore default scene" (View tab) rebuilds the factory twin.
- Tilted-PD drone: `receiver.droneMount = { kind: 'flat' | 'tilted', tiltDeg }` (receiverSystems.ts: isTiltedDrone,
  getDroneTiltDeg, isAzimuthScan). The body stays level; heading = yaw + orientation.azimuthDeg (acquisition azimuths are
  rotation angles relative to yaw, inclination forced to the tilt; azimuth smoothstep interpolation); PD centre on the
  rotation axis at `getTiltedMountGeometry(tilt).pdCentreHeight` above the body centre (fixed during the rotation);
  yaw-invariant bounds (swept rotor radius). Flat-PD drones keep the attitude acquisition.
- Science: optional `optical.receiverResponse` (absent = cosine; SQ = [1 - a psi^2]+) used by los.ts; `estimator.ts` = TS
  port of demo/vlp NLS (seeds 20/40/60/80 deg x 45 deg + normals, 3 starts, LM on the sphere, d = sqrt(A cos^m phi / beta))
  and `singleLedPositionBound` (paper eqs. 11-16, tested against the axial closed form). MODEL_ID stays 'lambertian-los-v1'
  (pinned by the MATLAB reference JSON).
- Live estimates: `model/receiverEstimation.ts` (`estimateAcquisitionRun`, cached per run object; complete captures with a fixed
  PD centre only = tilted drones and STRP; strongest LED; the estimator uses the channel parameters, so errors are noise
  limited, ~1-3 mm, PEB ~1-3 mm). Shown by ProcessingOverlay (config.processing toggles), the X-Y plan and the Acquisition
  panel ("Position estimate"); included in the acquisition and fleet exports.
- 2026-11-23 (user, second/third round): estimate glyph in a sober blue (#2f6690, original size); the sober error label
  ("x.xx cm", original style, at the middle of the error segment) is shown for EVERY receiver with an estimate; no visible
  "EST" tag (user: not needed; a visually hidden `.estimate-label` keeps data-estimate-id for e2e/accessibility); the
  uncertainty tag stays on the selected receiver only. The user rejected a loud orange marker/label design. Toolbar Acquire / Route act on the selected receiver only, or on every capable receiver when no receiver
  is selected (clicking empty space deselects; opening the Receiver/Acquisition tab selects the active receiver).
  Acquire pauses the routes of its receivers first (App.tsx startAcquisitions / toggleRoutes). New route pattern
  'random' (model/motion.ts randomCircuit: 24 waypoints around the start within +/- route size, +/-0.15 m altitude,
  closed Catmull-Rom loop, seed = hash of the start position in mm, so every drone and every restart differs); the
  CAMBRIDGE factory preset uses it (size 0.5 m, 0.2 m/s). The user keeps a browser-saved CAMBRIDGE template with their own
  room and drone values: do not invalidate saved templates (no storage-key bump).

## Zenodo dataset of the TIM paper (`CAMBRIDGE/database_for_Zenodo/`, 2026-11-23)
- `python build_package.py` writes `upload/` (16 files, 10.8 GB, git-ignored) = exactly what is uploaded: D1/D2/D3
  `*_RSS.csv` (X, Y, Z m, alpha, normal with alpha_0 66.5, RSS), `D1_calibration_scan_tables.zip` + 4 D1 waveform parts,
  `D2_grid.zip`, `D3_blind_test.zip` (session folders: tables + raw .npz), README.md (from
  `static/`, placeholders filled from the block at the top of the script), LICENSE (CC BY 4.0), Python/MATLAB examples,
  checksums.md5. Existing zips are kept (`--force` rebuilds, ~1 min). Sessions are only read.
- `python check_package.py [--quick]` (0 failures expected; TODO placeholders listed until authors/DOI/contact are set);
  `matlab -batch "verify_against_paper"` (tables = pp_load_sites inputs; D2 3.656514 cm = grid.final_demo_offset,
  D3 4.100633 cm = random.test). LEEME.md (Spanish: GO checklist, upload steps), zenodo_form.md (form values).
- USER DECISIONS: D3 = the 131 paper positions only (session A points 1-47, B 84 complete), published as if nothing else
  existed: NO note on the excluded points, D3 session.json without summary/end, counts = published. D1 raw waveforms
  included. The D1 calibration subset (first 14,294 records) is NOT mentioned in the README. session.json also loses
  local paths, IPs, testbed.config, former_name and z_conversion (DROP_* lists). fft/ not uploaded (fft_file column removed).
  Authors, ORCID, article reference, funding, licence and timing (open at submission vs reserved DOI) await the professor.
  2026-12-09 (manuscript v2.0): TITLE = bib entry AcunaDataset2026 ("Single-LED, Single-Photodiode 3-D Visible Light
  Positioning: Measurement Datasets"), CREATORS/ARTICLE ("submitted to IEEE TIM"; the published reference goes on the
  Zenodo page, not in the README)/funding/contact from main_clean.tex; README presents R as the repeated records of
  the noise (paper: "three datasets"), no table numbers. DOI 10.5281/zenodo.25025255 (reserved 2026-12-09) in build_package.py DOI and in AcunaDataset2026 (doi + url).
  2026-12-09 USER DECISIONS: R (repeated-record sessions) REMOVED from the package (16 files, 10.8 GB); D3 range
  written X, Y in [0, 1.4] m everywhere (README: "Random positions in X, Y in [0, 1.4] m", no "uniform"; folder-name
  decoding paragraph reduced). 2026-12-09 (later): session folders published as session_<YYYYmmdd-HHMMSS> (all datasets)
  and D3 session.json without config.region_x/y/z, so no 100-1300 remains for D3 (D2 keeps its real 0.1-1.3 m grid).
  Dataset title (Zenodo + AcunaDataset2026 in references.bib, user 2026-12-09, mirrors the paper title): "3-D Visible
  Light Positioning With a Single LED and a Single Reorientable Photodiode: Measurement Datasets".
  2026-12-09 (user, last round): bias 31 V / 1.4 A confirmed (paper V-A, README, isac_colab README). Published files
  trimmed to what the paper uses: no plan.csv/trajectory.csv; points.csv without fft_file, pass, n_acq and the
  <f>kHz_fft_Vrms columns (D3: 500 kHz only); session.json without resumes, settle_s (README: 'after the receiver has
  settled', no 0.5 s anywhere), wgen, scope FFT/timebase, serials, seeds; README without the 1 ppm tone-offset note.
  Citation checked against the IEEE Reference Style Guide V 3.28.2025 (datasets with DOI: Author, Date, "Title,"
  Source, doi: xxx.): AcunaDataset2026 = title in double braces + ". V1.0", howpublished Zenodo, month dec 2026,
  note 'doi: \href{...}' (IEEEtran ignores the doi field; no url, so no '[Online]. Available'). README 'How to cite'
  prints the same reference (date = build month). If Zenodo publishes in another month, update month/year + rebuild.

## Verification
- No hardware: `python app/run.py --sim` (from `database_acquisition/`); other scripts with
  `DEVICE_MODE` = sim (Agg backend for headless tests). `node --check app/web/app.js` after JS changes.
- `python -m py_compile` on changed files; real-device tests only with the user's consent (physical motion).
