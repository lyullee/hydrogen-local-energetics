# Third-party notices

## MACE-OMat-0

The MACE project is developed by ACEsuit. The exact external model artifact used was `mace-omat-0-medium.model` (79,463,999 bytes; SHA-256 `d4b14be9afa294eebdbe31a0280b26a0fa29715771e978cbfd3ca24e0d90307a`) from https://github.com/ACEsuit/mace-mp/releases/download/mace_omat_0/mace-omat-0-medium.model. The model is not redistributed here. Upstream identifies the project/model under the Academic Software License; consult the upstream repository for the controlling terms.

## CHGNet

CHGNet is developed by the Ceder Group. The exact external `0.3.0` MPtrj artifact used was `chgnet_0.3.0_e29f68s314m37.pth.tar` (4,863,221 bytes; SHA-256 `d14ab7c0f093efe64b60a7bcd540bca10e74fb7f46c86108a079af60524659d1`) from https://raw.githubusercontent.com/CederGroupHub/chgnet/main/chgnet/pretrained/0.3.0/chgnet_0.3.0_e29f68s314m37.pth.tar. The weight file is not redistributed. CHGNet source code is distributed upstream under BSD-3-Clause terms.

## Quantum ESPRESSO pseudopotentials

Five exact pseudopotential files are included in `third_party/pseudopotentials/` because they are required to reconstruct the DFT inputs. Fe and H originate from PSLibrary, which is distributed under GPL-2.0-or-later. Cr, Ni and Mo originate from the GBRV library, whose upstream site describes the files as open source under the GNU General Public License. Exact filenames, upstream URLs, sizes and SHA-256 hashes are recorded in `manifest/pseudopotential_registry.csv`. For Fe and H, the current upstream files bearing the same names are byte-different; the archived hashes therefore define the calculation artifacts used here.
