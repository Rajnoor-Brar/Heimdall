---
id: images
summary: Heimdall and Himinbjorg as one Apptainer image: building, using, what it can and cannot do
code: framework/runner/image.py, recipes/platforms/container/heimdall.def
---

# Apptainer images

An image holds a clean copy of this Heimdall and Himinbjorg built inside it (`/opt/heimdall`, `/opt/himinbjorg`), read-only, in Himinbjorg's `images/`. Work dirs stay outside, bound at their own paths, so paths in provenance mean the same on both sides. No Docker.

**Needs:** the system's `apptainer`, else `singularity` (setuid or user namespaces, so never in Himinbjorg). To build without sudo, the user in `/etc/subuid` and `/etc/subgid`. About 3 GB for `@core-conda`, 10 GB for `@primary`, 25 GB free while building, and 3 GB of memory per ROOT or Rivet compiler. It downloads Ubuntu and the stack, and takes minutes with a ready-made set, hours from source.

```bash
heimdall u-env image build packages=@core-conda root_cores=2 [--name NAME]   # → images/core-conda.sif
heimdall u-env image                                                         # the images and their labels
gjallarhorn --image core-conda <title>                                 # a shell in it, in that work dir
launch.sh --image core-conda heimdall run Jets/jets                    # one command
launch.sh --image core-conda --dev …                                   # binds this checkout over the image's Heimdall
```

- A checkout with uncommitted changes is refused (`--dirty`). Labels say Heimdall's revision, the toolkit, the date.
- The host's environment never reaches it (`--cleanenv`).
- A point run inside records the image in provenance; the identity is the tools' binaries', as always.
- **It is read-only.** Runs write only the work dir. A change of Heimdall is a new image, or `--dev`.
- Keep images private: move them as files, never push to a registry.
- On a site whose stack is an image, its Heimdall is a checkout bound over the image's, and a new tool is a new image: [updates](updates.md).

Checks: `launch.sh --image <name> heimdall u-env where --heimdall` prints `/opt/heimdall`; `launch.sh --image <name> heimdall utils check` exits 0 in a work dir. A real image has not been built and run end to end everywhere: treat a failure as a finding.
