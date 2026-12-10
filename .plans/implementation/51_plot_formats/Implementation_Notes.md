# Implementation notes · round 51

Each decision made off the plan: date, step, why, where.

- 2026-12-08, P3.3: HEPData serves `.tar.gz`, not `.zip`; the fetch keeps the ending served, and `hepdata:` finds `.zip`, `.tar.gz`, `.tgz` or the folder. `formats.py`, `plot_data.hepdata_record`.
- 2026-12-08, P2.4: overlay's `formats` parameter shadowed the module (P1's bug: every overlay raised); imported as `file_formats`. `cli` overlay.
- 2026-12-08, P4.1: a TProfile is read as TH1 (its means, `stat` its errors); `hepfiles.root_rows`/`root_curves` accept it too. `formats._root_object`.
