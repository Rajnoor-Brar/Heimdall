# Round 06: implementation notes

## P1.1 the inventory

`forge/scratch/v3_inventory.py` (an ast walk of config.py's four classes and of v3.py's translating functions, one class each; counts by `grep -rEc --include=*.py`, since the suite's __pycache__ inflated the plain grep). Each field, the v3 key the translation reads it from (- none), its reads in framework/runner and tests:

```
## Tool
tag                    -          169
tool                   uses       38
baseconfig             card       9
input                  -          11
output_file            output     18
timeout                -          3
stall_after            -          5
status                 -          33
executable             -          24
arguments              -          1
consumes               -          1
config                 -          137
streamable             -          1
consumes_events        -          2
shards                 -          5
settings               -          25
cores                  -          7
filters                -          11
extra                  -          16
## Quantity
name                   -          814
values                 -          269
tags                   -          38
labels                 -          35
styles                 -          9
shape                  -          15
key                    -          190
target                 -          16
format                 -          41
description            -          6
exclude                -          6
silent                 -          6
derived_from           -          9
## Configuration
key                    -          190
label                  folder     72
serial                 -          45
description            -          6
event_count            events     20
threads                -          58
sweeps                 vary       16
plot_points            -          8
tools                  chain      86
post                   -          23
static                 fixed      12
prelim                 -          19
pre                    -          25
generate_cards         -          5
combine                -          14
parallelism            -          35
parallelism_auto       -          4
swept                  -          5
title                  -          61
run_folder             -          10
seed_type              seed       22
manual_seed            seed       11
origins                -          8
cluster                -          18
serial_auto            -          16
stages                 -          15
draw                   -          35
library                -          81
serial_note            -          9
serial_mode            -          7
serial_lines           -          18
serial_offer           -          2
serial_answer          -          3
serial_removal         -          5
inference              -          2
own                    -          11
tag                    -          169
## Errand
path                   -          184
assignment             -          88
name                   -          814
serial                 -          45
default_configuration  -          3
configurations         -          67
prelim                 -          19
static                 fixed      12
tools                  -          86
quantities             -          128
plot                   -          191
master_toml            -          27
raw                    -          12
sweep_runs             -          25
sweep_list             -          2
sets                   -          59
included               -          17
presets                -          15
imported               -          3
meta                   -          17
families               -          8
stats                  -          42
ranking                -          16
applied                -          5
report                 -          15
templates              -          1
```

- Every renamed field is in the name table with the same v3 name: tool→uses, baseconfig→card, output_file→output, label→folder, event_count→events, sweeps→vary, tools→chain (Configuration only; Errand.tools is [tools]), static→fixed (Configuration, Errand), seed_type and manual_seed→seed.
- The table's `Quantity.static` row names no field: Quantity has none. The quantities' fixed values are translate's [static], so Errand.static.
- `Errand.default_configuration` is G4's row, not v3.py's: [errand] configuration passes through by its own name.
- Seam: label → folder, 72 by the script and by hand; tag → -.

errand.raw is the v2 form (`_form` translates). Its readers:
- session.py:957 `[errand].notify`; session.py:1075 `[errand].cfgs.<key>`; session.py:1090 `[static]`; report.py:283 `[config].presets` (via presets_of); house.py:108 `[errand].configuration`.
