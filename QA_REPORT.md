# Public release QA report

Version: 1.0.0  
Date: 2026-08-25

## Package assembly

- MACE-OMat census CSV files and 1,562 relaxed-structure NPZ files: present.
- MACE-OMat NEB summaries and 24-condition, 50 ps MD summaries/time series: present.
- CHGNet fcc/bcc archived NEB paths and barrier table: present.
- Curated DFT inputs and outputs: 32 matched pairs, with selection/convergence registry.
- Exact DFT pseudopotentials: five files, each fixed by SHA-256 in the registry.
- External MACE and CHGNet weights: not redistributed; immutable URLs and hashes recorded.

## Figure reproduction

The portable figure script was executed from the package root and regenerated all five
PNG files and all five SVG files. Output dimensions were:

- Fig. 1: 8976 × 4346 px
- Fig. 2: 8976 × 5669 px
- Fig. 3: 8976 × 3259 px
- Fig. 4: 8976 × 5858 px
- Graphical abstract: 8976 × 2929 px

The automated geometry checker reported a possible Fig. 2 overlap between the legend
text `317` and a tick-label bounding box. Visual inspection showed no actual overlap;
this is a false positive caused by comparing artists in different axes.

## Provenance and privacy

No passwords, access tokens, API keys or private keys were detected. Six Quantum
ESPRESSO logs retain the historical local path prefix `C:\Users\lyul`; it is not a
credential and is retained as provenance. Creator contact information appears
intentionally in citation metadata.

## Closed metadata decisions

- Release/version: 1.0.0.
- Creator: Ugwiyeon Lee, Korea Gas Safety Corporation.
- Original code: MIT.
- Original data: CC BY 4.0.
- Third-party pseudopotentials: upstream GNU terms, with exact files and notices.
- Missing CHGNet generator: declared limitation; archived numerical paths are primary evidence.

Final file checksums were regenerated after figure reproduction. The ZIP integrity test
reported no damaged member; it contains 1,698 files, exactly five registered UPF files,
and no `.model`, `.pth`, `.pt` or `.pth.tar` model-weight file. A DOI is intentionally
not stated until the repository record is actually deposited.
