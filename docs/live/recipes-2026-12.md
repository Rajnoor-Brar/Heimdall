---
id: live-recipes-2026-12
summary: the recipes moved to the releases of 2026-12-02 (ROOT 6.42.00 among them), unbuilt; iminuit a framework package
affects: stack, base, build-fixes, build-fixes-generators, toolkits, platforms
issue: none
---

# The recipes of 2026-12 (live)

## Now holds

- **The releases** (`recipes/toolkits/standard.toml`, checked against each project's release page on 2026-12-02):
  - core: ROOT 6.42.00, FastJet 3.5.3, fjcontrib 1.105, YODA 2.1.5, Rivet 4.1.5;
  - extra: HDF5 2.3.0, Geant4 11.4.3, Whizard 3.2.0;
  - by name: MadAnalysis5 1.11.3, SuperChic 5.7.3, podio 01-10, EDM4hep 01-03-01;
  - the base's pixi 0.85.0 (`recipes/base.toml`).
- **None of these is built here yet.** The stack installed on the lab PC is still the old releases. Its next build of a bumped package rebuilds it and what depends on it, App_Pythia included, so every point run on it reruns.
- **Checksums:** HDF5's and pixi's are the releases' published digests. The other bumped recipes have no `sha256` until a build downloads them; the build says "no sha256 pinned", and `python3 recipes/build_stack.py --sha256` prints the lines to add.
- **ROOT 6.42** no longer falls back to its builtins for pcre2, civetweb, vdt and GSL (its release notes, "Moving from builtin dependencies"):
  - pcre2, vdt and GSL are in the base's `root` libraries; `apt_packages` has `libpcre2-dev` in place of `libpcre3-dev`;
  - `-Dbuiltin_civetweb=ON` (not on conda-forge) and `-Dbuiltin_vdt=ON` (one argument list for both bases), both fetched from SPI during the build;
  - `-Dbuiltin_pcre=ON` is gone.
- **The FastJet patch** was made on 3.5.0. Whether it applies to 3.5.3 is unproven until a build tries it.
- **iminuit** is in `python_packages`: the plots' fits of models other than polynomials need it.
- `recipes/build_by_hand.txt` follows the same releases and ROOT flags.

## No longer holds

- build-fixes: "pinned to 6.40.04" (ROOT); the 6.40.00 regression stays a reason not to take a release unseen.
- platforms: `libpcre3-dev` on `base=system`.

## Decisions

- All of the newer releases were taken on the developer's word, recipes only, with no rebuild (2026-12-02).
- No tarball was downloaded to compute a checksum.

## Stable pages need

- `build-fixes`: the ROOT rows for 6.42 (pcre2, civetweb, vdt, GSL).
- `stack`: Delphes 3.5.1 with ROOT 6.42 is untested.
- `environment`: iminuit as a framework package.
