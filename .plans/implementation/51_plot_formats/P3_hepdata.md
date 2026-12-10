# P3 · HEPData's submission format

The format, from the hepdata-submission docs (read 2026-12-08): `submission.yaml` is multi-document YAML; an optional first document has no `data_file`; each table document has `name`, `description`, `keywords`, and `data_file` (or, in a single-file submission, `independent_variables` and `dependent_variables` inline). A data file has `independent_variables` and `dependent_variables`, each a list of `{header: {name, units}, values}`; an independent value is `{low, high}` and/or `{value}` (±`.inf` for under- and overflow); a dependent value is `{value, errors}`, an error `{symerror: e, label}` or `{asymerror: {plus, minus}, label}`, `'5%'` a percentage of the value, `''` a missing side; a non-numeric value (`'-'`) is a missing bin. Qualifiers `{name, value, units}`; `Custom Rivet identifier` names the column's object. Objects are `d<table>-x01-y<column>`, the table counted from 1 in `submission.yaml`'s order, the metadata document not counted.

## P3.1 The parser · M
- **Acceptance:** `formats.hepdata_objects(path)` reads a folder holding `submission.yaml`, the file itself, an archive (`.zip`, `.tar.gz`, `.tgz`, read in place, never unpacked into the work dir), or a single-file submission (`.yaml`). Each 1D table's each dependent column an `Estimate1D` at `/REF/<record>/d<NN>-x01-y<MM>` (R4), its errors as sources by label (`stat` kept as `stat` for the split drawing), `%` resolved, a missing side 0, a missing bin left without a value. Skipped and said once: a 2D table, a table of points (no `low`/`high`), an infinite edge's bin (said with the table). Refused, naming the file and table: a data file that is missing, a column count mismatch.
- **Files:** `formats.py` (PyYAML, imported lazily).
- **Check:** `tests/runner/test_formats.py` (a small submission written in the test: two tables, sym/asym/% errors, a missing bin, a 2D table skipped; the same as a `.zip` and as a single file)
- **Blocked by:** P2.2

## P3.2 As reference data · S
- **Acceptance:** `[plot.data] file = "hepdata/ins123v1.zip"` with a map of full paths; a map value `"hepdata:ins123v1/d03-x01-y01"` needs no `file` (as `rivet:`), finding `datasets/hepdata/ins123v1.zip` or the folder `datasets/hepdata/ins123v1/`; missing, refused with `heimdall utils hepdata ins123v1` as the hint. The page document records the record and the archive's sha256.
- **Files:** `plot_data.py`, `plot_pages.py` (`_reference`), `plot_checks.py` (a map of `hepdata:` values needs no file).
- **Check:** `tests/runner/test_formats.py` and the plot data tests
- **Blocked by:** P3.1

## P3.3 `heimdall utils hepdata <record>` · S
- **Acceptance:** `ins<N>` or `ins<N>v<V>`: asks HEPData for the record's YAML archive (`https://www.hepdata.net/record/ins<N>?format=yaml[&version=V]`), says its size before keeping it, saves `datasets/hepdata/ins<N>v<V>.zip` (the version read from the answer when not given), and writes its `datasets.toml` entry (url with the version, sha256), R5. `--list` lists the record's tables and their objects from a saved file, without the network. Run in a work dir only.
- **Files:** `formats.py` (the fetch's pure parts), `cli_house.py` or a new `cli_*` per `groups`, `cli_parse.py`, `setup.py` (the manifest write).
- **Check:** `tests/runner/test_formats.py` (the fetch with a fake opener of the real type; no network)
- **Blocked by:** P3.1

## P3.4 ⏸ A real record · XS
- **Acceptance:** one public record fetched on the developer's yes (file, source, size said first), parsed, its object names compared with HEPData's own YODA export's names for the same record (the export's size said too, and asked). Into `forge/scratch/`, never a work dir.
- **Check:** the comparison written in Progress.
- **Blocked by:** P3.3

## Log
- P3.1 done: `formats.hepdata_objects` (folder, .zip, .tar.gz/.tgz read in place, single .yaml), `is_hepdata`, `record_of`; skipped tables/bins said once through foreign_text; a column whose bins overlap is skipped too (said); `_estimate` shared with tables; as_yoda stamps a folder by every file in it. test_formats 32 passed.
- P3.2 done: `plot_data.hepdata_value`/`hepdata_record` (archive endings first, then the folder; refused with `heimdall utils hepdata <record>`), data_source takes a submission folder; plot_pages._reference records {record, sha256}; measures.run_of reads hepdata: values; plot_checks lets a map of hepdata: values go without a file; run.toml's data.file/map notes; docs and run.schema.json regenerated. test_formats/plot/docs/measure/plot_inputs: 992 passed, the mkhtml palette test failing as at HEAD.
- P3.3 done: `heimdall utils hepdata RECORD [--list]` (cli.cmd_hepdata; utils group, NEW: no bare alias). HEPData serves `HEPData-ins<N>-v<V>-yaml.tar.gz` (a .tar.gz, not the plan's .zip: headers read 2026-12-08), kept as `ins<N>v<V>.<served ending>`; `formats.hepdata_url/hepdata_served/fetch_hepdata`, `setup.list_dataset` appends the datasets.toml entry. An unversioned record finds its latest saved version, objects named by the version found (plot_pages, measures). test_imports: formats joins PLOT_DOMAIN; test_complete's endings. test_formats 41; related suites pass but the mkhtml palette test.
- P3.4 done: ins1116258 compared, 12 of 12 objects agree but for the analysis part (I3); urllib's 403 filed as I2.
