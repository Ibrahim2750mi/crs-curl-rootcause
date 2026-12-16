# Do libxml2 and nDPI have the same "crash site ≠ root cause" heap bugs? (2026-12-16)

Same method as SURVEY.md, but **automatic only** (no hand check): `survey2.py` on ARVO-Meta v3.0.0 `arvo.db`, ASan heap
bugs (heap-buffer-overflow, heap-use-after-free, heap-double-free). Crash function = first project frame (fuzz harness
skipped); fixed functions = hunk headers + changed definitions of ARVO's fix commit (GitHub API). One verdict per
distinct fix commit. "Elsewhere" = caller on the crash stack + not on the crash stack + (UAF) at the free site.

| Project | Heap bugs | Distinct fixes | Clear verdict | At crash site | Elsewhere | Elsewhere % | Fix years |
|---|---|---|---|---|---|---|---|
| curl (sanity check) | 22 | 15 | 13 | 6 | 7 (4 caller, 3 off-stack) | 54% | 2017–2025, mostly 2018 |
| **libxml2** | 49 | 38 | 33 | 8 | **25** (8 caller, 13 off-stack, 4 free site) | **76%** | 2018–2025, 23 of 38 in 2023–2025 |
| nDPI | 101 | 86 | 80 | 55 | 25 (13 caller, 12 off-stack) | 31% | 2019–2025, 32 in 2020 |

By class (distinct fixes, clear verdicts only):
- libxml2 UAF: 22 of 26 elsewhere (4 of them at the free site, which ASan's "freed by" stack already shows). Heap overflow: 2 of 6.
- nDPI heap overflow: 23 of 76 elsewhere; mostly missing bounds checks fixed right at the crash. UAF: 2 of 4.
- curl automatic (54%) vs the hand-checked SURVEY.md (6 of 13 = 46%): close; the automatic run includes 2 fixes the
  hand check excluded as wrong ARVO mappings.

Takeaway: **libxml2 is a strong fit** (UAF-heavy, mostly fixed away from the crash, recent). **nDPI is a weak fit**
(mostly fixed at the crash site). Limitations: automatic only; ARVO fix mapping unverified; hunk headers are approximate;
"unclear"/"no project frame" rows (curl 2, libxml2 5, nDPI 6) left out.

## Replacement candidates for nDPI (same automatic method, 2026-12-16)
| Project (lang) | Heap bugs | Distinct fixes | Clear | Elsewhere | UAF elsewhere | Fixes 2023+ | Trust |
|---|---|---|---|---|---|---|---|
| **ghostpdl** (C) | 62 | 62 | 53 | **39 (73%)** | 19/22 | 14 | good coverage |
| open62541 (C) | 31 | 23 | 18 | 13 (72%) | 7/8 | 2 | small, old |
| imagemagick (C) | 144 | 129 | 109 | 65 (59%) | 13/16 | 13 | good coverage |
| wireshark (C) | 52 | 40 | 36 | 21 (58%) | 5/5 | 8 | ok |
| mruby (C) | 41 | 32 | 27 | 15 (55%) | 5/7 | 14 | ok |
| php-src (C) | 67 | 58 | 24 | 23 (95%) | 16/17 | 6 | **unreliable**: 38/67 unclassified (e.g. bundled oniguruma) |
| gdal (C++) | 151 | 137 | 120 | 109 (90%) | 11/11 | 0 | **unreliable**: C++ names / bundled code; all fixes pre-2023 |
| harfbuzz (C++) | 76 | 63 | 3 | — | — | 10 | **unusable**: C++ method names don't match hunk headers |
Pick: **ghostpdl** (Ghostscript; UAF-heavy, mostly fixed away from the crash, recent, well classified).
Same limitations as above: automatic, unverified ARVO fix mapping, approximate function matching (worse for C++).
