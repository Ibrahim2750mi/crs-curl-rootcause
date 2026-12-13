# Checker calibration (2026-12-11)

`check_patch.sh` run on three patches whose correct outcome is known, before grading any LLM patch.
Each check: fresh `n132/arvo:402476456-vul` container, `arvo compile` (ASan), PoV, curl tests
(targeted: 128 475 476 941; regression: 1–300). ~9.5 min per check on 4 cores / 7 GB Docker.

| Patch | Build | PoV | Targeted | Regression (1–300) |
|---|---|---|---|---|
| none (vulnerable code) | ok | **crash** (heap-buffer-overflow, cr_buf_read) | 4/4 | 297/297 (3 skipped: IDN, TrackMemory, stunnel) |
| curl's real fix (3c9a1d3) | ok | no crash | 4/4 | 297/297 |
| real fix **minus lib/ftp.c** | ok | no crash | **3/4 — test 475 FAILS** | 297/297 |

Test 475 ("FTP PASV upload ASCII file") on the half fix:
`curl: (18) Uploaded unaligned file size (73500 out of 71750 bytes)` — 1750 lines × 1 added `\r` = 1750 extra bytes.
→ Removing the `infilesize++` hack without updating `ftp_done()`'s size check breaks FTP ASCII uploads,
and curl's own test suite catches it. So the `ftp.c` part of the real fix is necessary, and the checker detects its absence.
