# OSS-CRS local setup notes (step 1)

Running log of every step that was unclear, broke, or needed a workaround.
Host: Linux (Ubuntu-ish), 8 CPU, 14 GB RAM, Docker Desktop 28.1.1 (client 29.9.3), Python 3.12.3.

## Log

### 2026-12-10 — prerequisites check
- `uv` not installed (README lists it as a prerequisite; no install command given in README — link only).
- Docker Desktop VM capped at **3.5 GiB RAM** (host has 14 GB). README/setup.md don't state minimum RAM/disk for a run.
- Host disk: **14 GB free** (97% full). README doesn't state how much disk OSS-Fuzz base images + a target build need.
- Docker Desktop already reports `Cgroup Driver: cgroupfs`, but `oss-crs setup` docs assume a native systemd Docker
  (`/etc/docker/daemon.json`, `systemctl restart docker`). Unclear how setup behaves under Docker Desktop. (docs/faq-macos.md exists; no Linux+Docker Desktop note.)

### 2026-12-10 — after fixing prerequisites
- Installed uv 0.13.14 (Astral installer), raised Docker Desktop memory to 8 GB, freed disk to 28 GB.
- Sparse clone of OSS-Fuzz (`projects/` only) worked as documented: 1416 projects.
- `oss-fuzz/` is cloned *inside* the oss-crs repo per README, but `.gitignore` only covers `.oss-crs-workdir/`,
  so `git status` shows `oss-fuzz/` as untracked. Workaround: added to `.git/info/exclude`. (Possible docs/gitignore PR.)
- `example/crs-libfuzzer/compose.yaml` requests `memory: 16G` for infra **and** 16G for the CRS (32G total) and
  pins cpuset 0-3 / 4-7 (needs 8 cores). README doesn't mention these are machine-specific or that you should edit them
  on a smaller machine.

### 2026-12-10 — `oss-crs prepare` failed (host issue, not oss-crs)
- uv created `.venv` and installed oss-crs fine; it cloned `Team-Atlanta/crs-libfuzzer` OK.
- **FAIL oss-crs-infra**: building the infra sidecar couldn't pull `python:3.12-slim`:
  `error getting credentials ... gpg: public key decryption failed: No passphrase given`.
- Cause: Docker Desktop on Linux sets `"credsStore": "desktop"` in `~/.docker/config.json`, backed by `pass`/GPG.
  Even pulling a *public* image calls the credential helper, which needs the GPG passphrase unlocked; a non-interactive
  run can't prompt for it.
- oss-crs's error message just says "Failed to build infra sidecar image"; the real cause is only in the docker output above it.
- Docs gap: no mention of Docker Desktop on Linux / credential helper issues (docs/faq-macos.md covers macOS only).

### 2026-12-10 — PC froze during `prepare`; credsStore came back
- Removing `credsStore` from `~/.docker/config.json` doesn't stick: **Docker Desktop re-adds it on restart**.
  Durable workaround: a separate `DOCKER_CONFIG=~/.docker-osscrs` (no credsStore) + `DOCKER_HOST` pointing at the
  Desktop socket — see `mentorship/env.sh`. Public pulls then work without GPG.
- Host froze (journal: "your system is too slow", input lag, then hard hang) while `prepare` was building the infra
  image. Cause: host RAM exhaustion — 14 GiB host, 8 GiB given to the Docker Desktop VM, plus desktop/browser.
- Made `mentorship/libfuzzer-small.yaml` (infra 2G / cpus 0-1, CRS 4G / cpus 2-5) instead of the example's 16G+16G on all 8 cores.
- Docs gap: no stated minimum RAM/CPU for running even the simplest example CRS.

### 2026-12-10 — prepare + build-target succeeded
- With `source mentorship/env.sh` and `mentorship/libfuzzer-small.yaml`, `prepare` passed (~6 GB of images:
  runner, runner-sidecar, builder-sidecar, exchange, deps) and `build-target` on libxml2 passed (~3 GB more disk).
- README's `oss-crs run` example has **no `--timeout`**, so a first-time user's run never ends on its own. `--timeout <sec>`
  exists in `oss-crs run --help` — worth adding to the quick-start. (Good docs-PR candidate.)
- Noted for later (remediation): `run` accepts `--pov`, `--patch`, `--diff`, `--bug-candidate` to pre-seed inputs.

### 2026-12-10 — `oss-crs run` worked end to end ✅
Command: `oss-crs run --compose-file mentorship/libfuzzer-small.yaml --fuzz-proj-path oss-fuzz/projects/libxml2 --target-harness xml --timeout 600`
- Result (10 min, 4 cores, ASan): ~3.76M execs, coverage 2352 edges / 11332 features, corpus 2424,
  **0 crashes / 0 OOM / 0 timeouts**. 2426 seeds written to the exchange dir; 0 PoVs (expected: libxml2 is heavily fuzzed by OSS-Fuzz).
- A clean `--timeout` stop prints `Error (Run CRSs!): ■ Timed out.` and exits **124** (`oss_crs/src/crs_compose.py:2019`).
  Looks like a failure to a new user; README doesn't say this is the expected outcome.
- Results land deep in `.oss-crs-workdir/crs_compose/<hash>/address/runs/<run-id>/EXCHANGE_DIR/<proj>_<hash>/<harness>/{seeds,povs,bug-candidates,patches,diffs,reports}`;
  the actual libFuzzer stats are in `runs/<run-id>/crs/crs-libfuzzer/<proj>_<hash>/LOG_DIR/<harness>/stderr.log`.
  CORRECTION (2026-12-11): the CLI **does** print a "CRS Run Results" summary at the end (patches/POVs/seeds counts + SUBMIT_DIR path).
  What's still hard to find: the libFuzzer stats (cov, exec/s) — only in LOG_DIR/<harness>/stderr.log; `services/crs-libfuzzer_fuzzer.stderr.log` is empty.

## Candidate issues/PRs for step 7
1. Quick-start `run` examples: add `--timeout`, explain exit 124 / "Timed out" is a normal stop.
2. ~~Print where outputs are written~~ (already does). Maybe: also print where the fuzzer's own log (LOG_DIR) is.
3. Document minimum RAM/CPU, and note example compose resource values are machine-specific.
4. `.gitignore` `oss-fuzz/` since README clones it into the repo root.
5. Linux + Docker Desktop: credsStore/GPG prompt breaks non-interactive image pulls.

### 2026-12-11 — my own run (xpath harness, 300 s)
- `CRS Run Results`: Patches 0, POVs 0, Seeds 1680, Bug Candidates 0.
