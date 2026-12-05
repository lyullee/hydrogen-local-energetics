# Data and code for local hydrogen energetics and lattice-controlled mobility

Version 1.0.0 (25 August 2026)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.22090127.svg)](https://doi.org/10.5281/zenodo.22090127)

Creator: Ugwiyeon Lee, Korea Gas Safety Corporation (`lyullee@kgs.or.kr`)

This archive supports the associated International Journal of Hydrogen Energy manuscript. It contains the curated DFT inputs and outputs, archived MACE-OMat-0 and CHGNet result arrays, analysis tables, figure-generation code, and the exact pseudopotential files used in the DFT calculations.

<!-- readme-navigation:start -->
**On this page**

- **Scope** · [Contents](#contents) · [Models](#models)
- **Getting started** · [Reproduce the figures](#reproduce-the-figures)
- **Evidence and limitations** · [Important provenance rule](#important-provenance-rule) · [Known limitation](#known-limitation)
- **License and citation** · [Licensing](#licensing)
<!-- readme-navigation:end -->

## Contents

- `data/dft/`: 32 Quantum ESPRESSO input/output pairs and calculation registry.
- `data/mace_omat0/`: archived MACE-OMat-0 result arrays and summaries.
- `data/chgnet_comparator/`: archived CHGNet comparison paths and summaries.
- `scripts/analysis/`: portable script that regenerates all manuscript figures.
- `third_party/pseudopotentials/`: the five exact pseudopotential files used.
- `manifest/`: file checksums and model/pseudopotential registries.
- `docs/`: method and provenance notes.

## Reproduce the figures

From the archive root, install the packages listed in `environment/analysis-requirements.txt`, then run:

```bash
python scripts/analysis/generate_all_ijhe_figures_v12.py
```

PNG and SVG outputs are written below `scripts/analysis/IJHE_figures_v12/`. The script uses only archived tables and arrays; it does not require the external machine-learning model weights.

## Important provenance rule

For the Mo in-plane DFT configuration, the reported value uses energy record 10 (`-10347.47299619 Ry`) in `hostH_Mo_Hi1.out`, not the later final-energy line. This selection and its rationale are fixed in the DFT calculation registry.

## Models

MACE-OMat-0 and CHGNet weights are not redistributed. Immutable upstream URLs and SHA-256 hashes are recorded in `manifest/model_registry.csv`. The archived numerical outputs are the primary reproducibility record for the published analysis.

## Licensing

- Original code: MIT License (`LICENSE_CODE`).
- Original tabular data and generated structures: CC BY 4.0 (`LICENSE_DATA.md`).
- Included pseudopotentials: redistributed under their upstream GNU licences; see `THIRD_PARTY_NOTICES.md` and `manifest/pseudopotential_registry.csv`.

## Known limitation

The dedicated CHGNet NEB generation script was not retained. The complete archived path arrays, barriers, cell definitions and method record are provided, and no replacement calculation was performed during packaging. See `docs/CHGNET_NEB_METHOD.md` and `KNOWN_LIMITATIONS.md`.
