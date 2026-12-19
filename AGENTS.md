# AGENTS.md

## Environment notes
- `python` = 3.13 (has numpy, PyMuPDF/fitz, no pptx/matplotlib); `py -3.14` has python-pptx, python-docx, Pillow, numpy,
  scikit-learn 1.7.2 / scipy 1.16.3 (installed 2026-11-18 for the ML slide).
- MATLAB R2026b available (`matlab -batch "<fn>"`, run from the folder containing the function).
- LaTeX (TeX Live 2026: pdflatex, pdftotext, pdftoppm) and Microsoft 365 PowerPoint (COM) are installed.
- Long heredocs through the exec tool get truncated (~200 lines): write long files with the file tool.

## OPTI-6G ArchWG presentation (`OPTI-6G/ArchWG_Presentation/`)
Pipeline (all outputs stay inside that folder; experiment data folders are read-only):
1. `cd scripts/matlab; matlab -batch "run_exp3_analysis"` -> runs `ExpValidation_Journal/Experiments/exp3_SpatialDF/lib/df_run_analysis.m` on all sessions, saves `results/exp3_results.mat`.
2. `cd scripts/matlab; matlab -batch "make_exp3_figures"` -> slide figures in `figures/exp3_*.png` + `results/exp3_metrics.txt`.
3. `py -3.13 scripts/make_equations.py` -> LaTeX equations as PNG in `figures/eq/`.
4. `py -3.14 scripts/build_presentation.py` built v1 of the .pptx on the template `OPTI-6G/Material/OPTI-6G RSSwithML Main Results- v2.pptx`.
   The deck was then edited by hand (2026-11-18): do NOT rebuild it from scratch. `py -3.14 scripts/revise_v2.py` re-applies the
   second revision (2 m x 2 m target-zone metrics, new figures, wording) on top of `_backup/OPTI-6G_ArchWG_..._user-edit_2026-11-18_1243.pptx`.
5. Verify: `powershell -File scripts/render_pptx.ps1 -PptxPath <pptx> -OutDir _render` then `py -3.14 scripts/montage.py _render _render/m_all.png 3`.
- Template body font is the theme minor font (Bookman); text boxes use the major font `+mj-lt` (Open Sans) for consistency.
- 3D KPI evaluation: target zone |x|,|y| <= 1 m under the AP (577 of 808 positions), K = 9, NLS, nadir C; zone metrics are in `results/exp3_metrics.txt`.
- ML slide (Extra-Trees + MLP correcting the NLS estimate, 5-fold CV grouped by location, never the same location in
  train and test): `cd scripts/matlab; matlab -batch "export_nls_estimates"` -> `results/nls_estimates.csv`;
  `py -3.14 scripts/ml_positioning.py` -> `results/ml_predictions.csv`, `results/ml_metrics.txt`;
  `cd scripts/matlab; matlab -batch "make_ml_figure"` -> `figures/exp3_ml_cdf.png`.
  Stricter splits (spatial blocks, whole sessions): `py -3.14 scripts/ml_split_check.py`; inference time: `scripts/ml_latency.py`.

## Cambridge final-meeting deck (`CAMBRIDGE/PPTs/final_meeting/`, 2026-11-23)
8 slides for Iman (English, high level, SOBER: user feedback "must look made by me, not AI-generated"): title and
"Thank you" exactly as the 17/09 and 01/10 decks (Times New Roman, author in blue 2977A0, date dd/mm/yyyy), TIM
manuscript (paper testbed figure + CDF, no submission status), DATABASE D1, D2, D3 of the paper to Zenodo (in
progress), software + digital twin (embedded video), ISAC with the AWG (user photo photos_videos/ISAC.jpeg labelled
like the paper testbed figure; link SNR vs pilot from isac_20261123-192424/analysis/ISAC_single_LED_results.pdf),
collaborations (in the group: Rizwana, Hossein / new contacts: ProrokLab, MSR), next steps / keeping in touch.
Avoid: fanned pages, big stat callouts, small-caps headers, accent sub-headings, long captions. Master of
`PPTs/2026-11-03 UVSQ Follow-up Meeting.pptx`; section titles Helvetica 24 bold accent1 lighter 40 %, Arial labels.
1. `py -3.14 make_assets.py` -> `assets/`; `matlab -batch "make_d2_figure"` -> `assets/d2_grid.png`.
2. `assets/dbacq_ui.png`: `database_acquisition/.venv/Scripts/python.exe app/run.py --sim --no-browser --no-log --output <temp>`,
   POST a plan (/api/plan) + /api/start, then msedge --headless=new --window-size=1920,1200 --screenshot=...
   "http://127.0.0.1:8765/?snapshot=1&view=3d&config=1".
3. Video: `py -3.14 crop_video.py <temp>/twin.mp4` (16:9 crop drops the preview bar) then
   `powershell -File compress_video.ps1 -Video <temp>/twin.mp4 -OutMp4 assets/digital_twin.mp4` (PowerPoint Resample:
   bitrate is only a cap, ~3 MB; Save() keeps the original media, SaveAs writes the resampled one).
4. `py -3.14 build_deck.py` -> `PPTs/2026-11-24 Final meeting - Visit summary.pptx`; verify with the OPTI-6G
   `render_pptx.ps1` + `montage.py`.
- The deck was then EDITED BY HAND (2026-11-23 23:11: GitHub and Vercel links on the software slide): do NOT rebuild it
  with build_deck.py. Backup of that version: `final_meeting/_backup/..._user-edit_2026-11-23_2311.pptx`.
  `py -3.14 update_isac_slide.py` changes ONLY the ISAC slide in place (23/11 report, version 22:50: Fig. 4(b) link SNR
  at unvisited orientations, OFDM-only positioning, 15 cm stage-reference bias). Check that only slide5.xml and its
  image changed (compare the parts of the backup and the deck; rels may be reordered by python-pptx).
- Second hand edit (23:31, backup `..._user-edit_2026-11-23_2331.pptx`): the user deleted the "15 cm" bullet and the
  "23/11 ... documentation in progress" note of the ISAC slide (do not add them back). The red outage line of the link
  figure was removed at the user's request: `../../isac_colab/.venv/Scripts/python.exe make_isac_link_figure.py`
  (reruns %TEMP%/isac_report/loo_link_prediction.py, else assets/isac_link_prediction.csv) then
  `py -3.14 update_isac_slide.py --figure-only` (swaps only the image, same size and position).

## OPTI-6G Final Event deck (`OPTI-6G/OPTI-6G_Final_Event_UVSQ.pptx`, 2026-11-28)
Deck edited by Bastien: only the 3D-experiment slides of Kevin's technical part are updated by script ("3D Measurement
Campaign", "3D Localisation Results", "Machine-Learning Correction of the 3D Estimate", "Error Analysis", found by title).
Bastien's slides (Accuracy and Coverage, Additional Latency, KPI summary, Main Achievements) quote these numbers too:
change them only with the user's OK. `OPTI-6G/Final_Event/` = copy of the ArchWG pipeline (same relative paths, own
results/ and figures/; ArchWG_Presentation outputs untouched):
`cd Final_Event/scripts/matlab; matlab -batch "run_exp3_analysis"` (all data/2026* sessions, ~4 min), then
`matlab -batch "make_exp3_figures; export_nls_estimates"`, `cd ..; py -3.14 ml_positioning.py`, `ml_split_check.py`
(~10 min) and `ml_latency.py` (outputs saved as results/*.txt), `matlab -batch "make_ml_figure"`, then
`py -3.14 update_final_event_deck.py` (figures swapped in place, numbers replaced inside the runs; back up the deck first,
`Final_Event/_backup/`). Data of 2026-11-28: 1,036 positions (774 in the 2 m x 2 m zone), 4,144 fixes, 49,728 beam
powers, 26 sessions (20261118_110343 is empty).
- Zone-only version (user, 2026-11-28): the main results show ONLY the 2 m x 2 m target zone; the data outside it go to
  one extra slide "Outside the Coverage Area" (after Error Analysis: full-campaign map and off-axis figure, outside
  numbers, ML trained on all positions, candidate fixes: neighbouring AP, outer beams, measured LED pattern).
  `matlab -batch "make_exp3_figures(true)"` -> figures/exp3_*_zone.png + results/exp3_zone_metrics.txt;
  ml_positioning.py ZONE_ONLY = True (also used by ml_split_check.py / ml_latency.py; the all-position outputs are kept
  as results/*_alldata.*); then `py -3.14 update_final_event_zone.py` (run once on the deck of update_final_event_deck.py;
  it also writes the new numbers in Bastien's Accuracy and Coverage, Additional Latency, KPI summary and Main
  Achievements slides, with the user's OK). Backups in Final_Event/_backup/.
- Videos (2026-11-29): `py -3.14 add_videos.py` (run once) adds "Experimental Demonstration" after the 2D experimental
  slide (OPTI-6G YouTube video -m0vmUtaj6s = Photos_Videos/OPTI-6G*.mp4, 2D bench) and "3D Localisation in Simulation"
  after "Broadcast Mode for Several UEs" (Photos_Videos/Simulation_SingleAP.mp4, compressed to 3.3 MB with
  CAMBRIDGE/PPTs/final_meeting/compress_video.ps1); copies in Final_Event/media/. Title + footers only, no extra text.

## OPTI-6G D4.3 deliverable (`OPTI-6G/OPTI-6G - D4-3 - v1-0.docx`, 2026-12-02)
Kevin writes Sections 5.2 and 5.3 (Bastien: 5.1 and 5.4, do not touch without OK). Sources: D4.2 Sec. 3
(`OPTI-6G/Material/OPTI-6G - D4-2 - v0-1.docx`), TCOM paper (`TCOM/Final_submission/IEEE_TCOM_FINAL/main.tex`),
broadcast paper draft (`F_broadcast_Konly/paper/main.tex`), figures of ArchWG_Presentation/ and Final_Event/ (zone-only
numbers as in the Final Event deck). Pipeline (from `OPTI-6G/D4-3/`, input = Bastien's version in `_backup/`):
`py -3.14 scripts/write_sections.py <in.docx> <out.docx>` (replaces the yellow instruction paragraphs; maths as
UnicodeMath placeholders between U+27E6/U+27E7), `powershell -File scripts/build_math.ps1 -DocxPath <out.docx>`
(Word COM OMaths.BuildUp), `py -3.14 scripts/fix_bold.py <out.docx>` (BuildUp drops math bold: bold vectors travel as
private-use characters and get m:sty=b / hat accents back), then build_math.ps1 again with `-PdfPath` to check.
UnicodeMath pitfalls: a private-use char cannot be a fraction numerator or sit inside a ┬ limit with ‖ ‖ (use
`(𝐝)/d`, `min┬(𝐯∈𝕊^2)`); parenthesise fraction parts; `#(5.n)` numbers display equations.
User choices (2026-12-02): say "K = 9 orientations recorded" (never the 12 recorded ones), no "outside the target
zone" paragraph, no leave-one-session-out results (keep it simple). write_sections.py also updates the numbers of
Bastien's Table X1 (KPI assessment, 5.4) inside the runs, with the user's OK. Backups of each version in D4-3/_backup/.
Conventions (user, 2026-12-02): yellow highlight, as Bastien does, on citation keys inside [..], figure/table
numbers (X..) and cross-references to D4.3 sections/equations (HIGHLIGHT regex in write_sections.py); placeholders
numbered in document order (ours Figures X2-X12 / Tables X1-X2, Bastien's KPI table -> X3, integration figure -> X13);
wording as in Bastien's text ("cooperative/broadcast operation", "MLP"). The user's hand edit of 11:31 (highlight
removed from two notes of 5.1.2) is re-applied by the script. Before regenerating, compare the deck with the last
output: if the user edited it, back it up and port the edit into the script.

## Summary slides for L. Chassagne (`Luc_slides/`, 2026-12-08)
2 slides in FRENCH and in ENGLISH (two .pptx, same layout; texts in CONTENT of build_slides.py), white background,
Arial, 16:9, to be merged by Luc into a lab deck.
RESULTS-ORIENTED (user feedback): photo with native labels | 3D error map with colour bar | CDF, then only two one-line
bullets; NO footer, NO reference/publication line, NO speaker notes, no captions (Luc knows the context).
No OPTI-6G target (red 5 cm line in the CDF, "below the target" in the bullet) on either version (user).
Slide 1 = beam-steered LED + single PD, UVSQ-LISV zone-only numbers as in the Final Event deck (NLS median 3.4 / P90
6.3 cm; hybrid Extra-Trees P90 1.8 cm); slide 2 = dual architecture at Cambridge (TIM manuscript: 3.66 / 4.10 cm,
9-point calibration, 10 ms per orientation). French typography (nbsp before : ; %, numbers + units, non-breaking
hyphen in OPTI-6G) is applied by `typo()` in build_slides.py (English: only numbers + units); decimal commas in the
French figures. Assets have a _fr / _en suffix (photos are shared).
1. `../CAMBRIDGE/database_acquisition/.venv/Scripts/python.exe make_figures.py` (matplotlib) -> `assets/cdf_*_{fr,en}.png`
   (OPTI-6G/Final_Event/results/ml_predictions.csv, CAMBRIDGE/manuscript/figures/random_results.mat) + photo crops
   (aspect 0.5; the raw Cambridge photo is extracted from fig3_testbed_annotated.svg).
2. `matlab -batch "make_3d_figures"` -> `assets/map3d_lisv_{fr,en}.png` (Final_Event/results/exp3_results.mat, NLS, vertical
   PD, same drawing as exp3_3D_error_map_zone) and `assets/map3d_cambridge_{fr,en}.png` (D3 live test, true vs estimated);
   turbo colour scale 0-10 cm on both.
3. `py -3.14 build_slides.py` -> `2026-12-08 Kevin Acuna-Condori - Principaux resultats.pptx` (FR) and
   `... - Main results.pptx` (EN); verify with the OPTI-6G `render_pptx.ps1` (-> `_render/<name>/`).

## Follow-up deck with Luc, Bastien and Hongyu (`Sumary_2026/`, 2026-12-08, meeting 09/12)
12 slides in ENGLISH, same look as the Cambridge decks (master of `CAMBRIDGE/PPTs/2026-11-03 UVSQ Follow-up
Meeting.pptx`, cover / "Thank you" in Times New Roman, titles Helvetica 24 key word accent1 lighter 40 %, Arial).
Recap of the 3 months (overview timeline + family photo, events, hackathon, scientific work at Cambridge, OPTI-6G
final event at Brunel 01/12, "Thank you for the opportunity"), current work (pending lines + tentative PhD
manuscript outline), then the paper decision asked by Bastien (contributions T1-T4 broadcast draft / E1-E6 3D
campaign / G Globecom with their place in scenario A (one journal) and B (P1 journal, P2 conference or journal),
outlines, comparison, open questions, proposal = B with the Rx tilt in P1 and P2 on the LED pattern).
1. `py -3.14 make_assets.py` -> `assets/` (photos/ supplied by the user: EduTech.jpeg has EXIF orientation 8 and is
   rotated, Steve.jpeg cropped, video posters with ffmpeg; paper_cdf.png and digital_twin_poster.png copied from
   CAMBRIDGE/PPTs/final_meeting/assets).
2. `py -3.14 build_deck.py` -> `2026-12-09 Follow-up meeting - Recap and next steps.pptx` (videos embedded from
   photos/: setup.mp4 = Cambridge testbed, MicrosoftResearch.mp4 = MSR analog optical computer demo).
3. Verify: `powershell -File ../OPTI-6G/ArchWG_Presentation/scripts/render_pptx.ps1 -PptxPath <pptx> -OutDir _render`.
- Facts used: Steve = Prof. Steve Hranilovic (McMaster); TITAN = EPSRC hub "Platform Driving The Ultimate
  Connectivity", led by Cambridge; hackathon = 2026 UK EduX Hackathon (InCubed x Cambridge University EdTech Society,
  Faculty of Education), team "The San Marcos Rangers" won Challenge 1 (event dates unknown: not shown); TCOM paper
  published Oct. 2026 (vol. 74); the Optics Express 2025 paper is Chassagne et al. (Kevin is not an author);
  Globecom 2026 campaign (300 positions) recorded before the LED-driver repair; the new 3D campaign has no
  cooperative K+1 data (stage 2 disabled). EuCNC 2027 (Dublin, 8-11 June): regular papers mid-Jan. 2027
  (indicative); Globecom 2027 (Sydney, 12-16 Dec.): deadline expected early May 2027.
- Tables: style "No Style, No Grid" + explicit top/bottom lines; give BOTH cells of an edge the same line
  (otherwise PowerPoint keeps the "no line" of the other cell).
- USER HAND EDIT 2026-12-09 00:17 (backup `Sumary_2026/_backup/..._user-edit_2026-12-09_0017.pptx`), PORTED into
  build_deck.py: no digital twin on slide 2, no 'New contacts' (5), no D4.3 line (6), shorter pending lines and no
  manuscript outline (8), T4 without numbers, E4 'done', 'contributions' bold + yellow highlight in the title (9),
  only open questions 1-2 and NO proposal line (12): do not add them back.
- Second round (user: less text, reference figures, above all for the paper proposals): one-line contributions with
  one figure per source aligned with its rows (9); outline + figure plan per section, dashed 'to do' box for the
  K study (10, 11); block diagram of the two scenarios instead of the 'Journal' / 'Length' rows (12); one figure per
  pending line (8). Reference figures = make_assets.py FIGURES (ArchWG / Final_Event / GLOBECOM / CAMBRIDGE / VCSEL
  figures, max 1000 px; two-panel figures cropped to the panel without the OPTI-6G target line; the Final_Event
  tilt panel (a) is cropped below its clipped title). Before rebuilding, compare the deck with build_deck.py output
  (text + geometry per slide) and port any new hand edit first.

## Publication strategy (`1_PlanPapers/`, 2026-12-13)
`Slides.pptx` = the two 09/12 paper slides saved by the user (contributions table + scenario B): keep it as is.
`py -3.14 build_plan.py` -> `2026-12-13 Publication strategy - Scenarios.pptx` (5 slides: cover, starting point,
scenarios A, B, C; English, same look as the 09/12 deck; figures copied into `assets/` from Sumary_2026/assets and the
Cambridge final-meeting assets; verify with the OPTI-6G render_pptx.ps1 -> `_render/`).
- Meeting of 09/12 (user): one single paper DISCARDED; the 09/12 two-paper split kept as an alternative; the advisors
  want the main paper centred on localizing SEVERAL RECEIVERS AT THE SAME TIME (new receivers will be built and
  measured simultaneously); broadcast = the means. User goal: most publications (journals and conferences) without
  weaker papers, one story per paper (no mosaic), no paper waiting for the review of another.
- USER HAND EDIT 13/12 23:24 (backup `_backup/..._user-edit_2026-12-13_2324.pptx`), ported into build_plan.py: no
  building-blocks / comparison / timeline slides, no "new contributions" (M1, M2) and "rules" boxes on the starting
  point, scenario A = two journals only (A2 timing "after the new receivers"). Do not add them back.
- User decisions (13/12, second round): NO machine learning at all (separate, complete journal; only a one-line note
  on the starting point); the 3D campaign dataset goes to Zenodo (DOI) and every paper cites it; the old scenario B
  (conferences first, EuCNC) is DISCARDED; the new B = broadcast conference first, on arXiv at submission, cited by
  the journals. The scenarios now differ only in where the broadcast method is published (inside the flagship (A),
  fast conference + arXiv (B), its own journal (C)); the direction journal is common (A1 = B2 = C2: direction only,
  needs only TCOM). C2 was a conference before because it was the 3D tilt + pattern rest of C1 (needs C1's distance).
- Fast venues checked 13/12: ICC 2027 workshops (Washington, 30 May - 3 June 2027): papers 17 Jan. 2027, decision
  7 Mar. 2027 (WS-22 Beam Engineering for 6G Communications and Sensing, WS-13 6G Connected Robotics); EuCNC 2027
  (Dublin, 8-11 June): mid-Jan. (indicative; 2026: decision about 6 weeks after the deadline). IPIN usually late
  April / early May; ICC 2028 (Chengdu) about 1 October 2027.
