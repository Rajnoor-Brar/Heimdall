"""The plot engine (design 16, doc:live-engine): a page's numbers, from its YODA inputs, as plain functions over numpy
arrays. It reproduces Paint's per-page order (the deleted src/Apps/Paint/main.cc `one()`, Transform.hh): load →
void → align → normalise → envelope → x range and gutter → statistics' span → explicit x ends → logit x → y range →
explicit y ends → logit y → legend → statistics → ratio.

It imports numpy, and yoda in load.py alone; of the runner, `errors` and `hepfiles` only. It never imports matplotlib
or a drawing module: mpl and the statistics read what it gives.
"""
