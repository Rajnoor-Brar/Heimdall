# Round 38: postponed

Each item read and not built, and why.

- **P4.3 `build_stack.py --fetch-only`**: not built. P6.2's probe on `hpc` shows the nodes reach conda-forge and PyPI (`reach conda-forge`, `reach pypi`: `same`, reached on node n38), so the build fetches in its job. Built if a site's nodes cannot.
