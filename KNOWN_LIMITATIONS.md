# Known limitations

1. The exact installed `mace-torch` and `chgnet` package release numbers were not captured in the historical logs. Exact model artifacts and hashes, surrounding dependencies and numerical outputs are retained.
2. The dedicated CHGNet NEB path-generation script was not retained. Raw path arrays, image data, barriers and method metadata are archived.
3. Several DFT configurations were sampled after force minimisation rather than a common full-cell relaxation protocol; the calculation registry distinguishes these cases.
4. Six retained DFT logs contain a historical local path beginning `C:\Users\lyul`. It contains no credential or secret and is retained as calculation provenance.
5. The 50 ps trajectories show no fcc hydrogen hop. They support phase-contrast and residence statements, but not an absolute fcc diffusivity or an Arrhenius activation energy.
