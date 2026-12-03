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
- **None of these is built here yet.** The stack installed on the lab PC is still the old releases. A bumped package's stamp is named by its release, so the next build builds it, and what depends on it, App_Pythia included, so every point run on it reruns.
- **Until then, `heimdall u-env stack status`** shows a bumped package as `installed` with no release, and nearly every other package built from source as `changed`: the base's library list grew (pcre2, vdt, cfitsio), which is in every such package's digest (`build_stack.base_hash`), and iminuit joined `python_packages`, in `python`'s. A changed package is only reported ("--rebuild <name> applies it"); nothing rebuilds for it.
- **Checksums:** every bumped recipe pins its archive's sha256. HDF5's and pixi's are the releases' published digests; the other eight were hashed from the archive downloaded once from the recipe's URL, on 2026-12-02, and not kept.
- **ROOT 6.42** no longer falls back to its builtins for pcre2, civetweb, vdt and GSL (its release notes, "Moving from builtin dependencies"):
  - nor for ftgl, gl2ps, nlohmann_json and xxhash, which the base already held;
  - nor for CFITSIO (`fitsio`, on by default): `hpc`'s first 6.42 configure stopped at `The required package CFITSIO was not found` (2026-12-02);
  - pcre2, vdt, GSL and cfitsio are in the base's `root` libraries;
  - `base = "system"`: `apt_packages` has `libpcre2-dev` in place of `libpcre3-dev`, and `libgl2ps-dev`, `nlohmann-json3-dev`, `libxxhash-dev`, `libcfitsio-dev`; the Mac's Brewfile has `pcre2`, `gl2ps`, `ftgl`, `nlohmann-json`, `xxhash`, `cfitsio`;
  - `-Dbuiltin_civetweb=ON` (not on conda-forge) and `-Dbuiltin_vdt=ON` (one argument list for both bases), both fetched from SPI during the build;
  - `-Dbuiltin_pcre=ON` is gone.
  - on the conda base, ROOT's builtin xrootd is told not to look for systemd (`recipes/base.toml`'s `[packages.root] pre`): it is configured with none of ROOT's settings, so on `hpc`'s nodes it found `/usr/include/systemd`, which the base's compiler does not see. ROOT uses xrootd's client only.
- **FastJet 3.5.3 is patched by `recipes/patches/fastjet-3.5.3-siscone-thread-local-ranlux.patch`** (`fastjet.patch` in `recipes/toolkits/standard.toml`): the 3.5.0 patch's change, rebased where 3.5.3 marks the two `eta_min`/`eta_max` declarations `SISCONE_WINDLL` (empty off Windows). The 3.5.0 patch stays for a stack pinned to 3.5.0. Applied by hand and with `patch -p0` to a fresh 3.5.3 on `hpc`.
- **The build's own library path has each install's `lib64/` beside `lib/`** (`build_stack.environment`), as `env/heimdall_env.sh` already had: CMake installs there on a RHEL-like OS (`hpc`: HepMC3), and Rivet's checks found no `libHepMC3.so.4` (job 174819, 2026-12-03). And every CMake build is given `-DCMAKE_INSTALL_LIBDIR=lib`: what needs a package names `<install>/lib` (Pythia's configure then found no HepMC3, job 175406). The command line is in no digest: a stack built where CMake chose `lib/` (Debian, macOS) is unchanged.
- **iminuit** is in `python_packages`: the plots' fits of models other than polynomials need it.
- `recipes/build_by_hand.txt` follows the same releases and ROOT flags.

## No longer holds

- build-fixes: "pinned to 6.40.04" (ROOT); the 6.40.00 regression stays a reason not to take a release unseen.
- platforms: `libpcre3-dev` on `base=system`.

## Decisions

- All of the newer releases were taken on the developer's word, recipes only, with no rebuild (2026-12-02).
- The checksums pinned from one download each (the developer's yes, 2026-12-02, after the review found `test_pinned_checksums_are_sha256s` failing).

## Stable pages need

- `build-fixes`: the ROOT rows for 6.42 (pcre2, civetweb, vdt, GSL, CFITSIO).
- `build-fixes` and internals/cxx-kits.md: the FastJet patch is the 3.5.3 one; `build-fixes`: the build's `lib64/`.
- `stack`: Delphes 3.5.1 with ROOT 6.42 is untested.
- `environment`: iminuit as a framework package.
