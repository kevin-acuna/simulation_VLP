# Formulario de Zenodo: valores para copiar

Campos del formulario **New upload** de https://zenodo.org. Lo que está entre [corchetes] queda por completar con el
profesor. Los textos que se pegan están en inglés, como el README.

| Campo | Valor |
|---|---|
| Files | Los 16 archivos de `upload/`; vista previa por defecto: `README.md` |
| Do you already have a DOI? | No → **Get a DOI now!** (copiar el DOI en `build_package.py`, ver LEEME.md) |
| Resource type | Dataset |
| Title | 3-D Visible Light Positioning With a Single LED and a Single Reorientable Photodiode: Measurement Datasets (idéntico a `AcunaDataset2026` en references.bib) |
| Publication date | La del día de publicación (valor por defecto) |
| Creators | En este orden, con su ORCID [ ]: Acuna-Condori, Kevin; Béchadergue, Bastien; Guan, Hongyu; Chassagne, Luc — afiliación: Université Paris-Saclay, UVSQ, LISV. Tavakkolnia, Iman — afiliación: University of Cambridge (LiFi Research and Development Centre) |
| Licenses | Creative Commons Attribution 4.0 International (CC BY 4.0) |
| Keywords | visible light positioning; VLP; indoor positioning; received signal strength; RSS; single LED; photodiode; reorientable receiver; optical wireless communications; 3-D positioning |
| Languages | English |
| Dates | Collected: 2026-10-13/2026-10-16 (description: "Acquisition of the datasets") |
| Version | 1.0 |
| Publisher | Zenodo (valor por defecto) |
| Related works | Is supplement to: DOI del paper, resource type Publication / Journal article. Se añade cuando el paper tenga DOI, editando los metadatos (sin nueva versión) |
| Funding | European Commission — 101139292 (OPTI-6G); UK Research and Innovation / EPSRC — EP/X04047X/1 y EP/Y037243/1 (TITAN). Buscarlos en el buscador del campo; si un número no aparece, añadirlo como "custom" |
| Locations (opcional) | LiFi Research and Development Centre, University of Cambridge, Cambridge, United Kingdom |
| Communities (opcional) | [Comunidad Zenodo del laboratorio o de la universidad, si existe] |
| Visibility | Public; o Restricted con embargo hasta [fecha], según se decida |

## Description (pegar en el campo Description)

This dataset contains the measurements of the article "3-D Visible Light Positioning With a Single LED and a Single
Reorientable Photodiode: Bounds, Calibration, and Experimental Validation", submitted to IEEE Transactions on
Instrumentation and Measurement.

A tilted photodiode, turned by a motorized rotation stage, measures the received signal strength (RSS) of a
ceiling-mounted LED, 3 m above the floor, at a few known orientations. A Cartesian gantry moves the receiver to known
positions, which give the ground truth. Four LEDs on the ceiling are modulated at 300, 500, 700 and 900 kHz and
recorded together.

The record contains the three datasets of the article:

- D1, calibration scan: 19 881 positions on a 141 × 141 grid (10 mm step), photodiode facing up.
- D2, regular grid: 125 positions at five heights, 10 orientations each.
- D3, blind test: 131 random positions, 5 orientations each, estimated live.

Each dataset includes an analysis-ready table (position, orientation and RSS of every record) and the raw 100 ms
oscilloscope waveforms. README.md describes the files, and Python and MATLAB examples show how to read them.

## Copyright (campo opcional)

Copyright (C) 2026 The Authors.
