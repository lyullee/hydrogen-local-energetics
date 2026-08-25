# CHGNet NEB comparator: archived method record

The CHGNet comparator used the upstream CHGNet 0.3.0 MPtrj model identified in `manifest/model_registry.csv`. Five-image paths were evaluated for pure-Fe fcc and bcc cells. The archived production paths are:

- `data/chgnet_comparator/neb_fcc_pureFe_prod.npz`
- `data/chgnet_comparator/neb_bcc_pureFe_prod.npz`
- `data/chgnet_comparator/neb_barrier_DB_total.csv`

The recorded barriers are 0.2439 eV for fcc and 0.0300 eV for bcc (calculation date 6 July 2026). Cell definitions and image-level energies/coordinates are retained in the arrays and companion tables.

The dedicated script that originally generated these two CHGNet paths was not retained. This release therefore treats the archived paths and hashes as the primary record. No reconstructed script and no replacement calculation were introduced during packaging, avoiding an undocumented change to the evidence base.
