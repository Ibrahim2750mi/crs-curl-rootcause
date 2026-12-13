# B0 baseline results — ARVO 402476456 (curl heap-buffer-overflow in cr_buf_read)

**Setup.** Model `gemini-3.8-flash` via Gemini API, default settings (no temperature / max-token overrides),
one call per run. Input: full ASan crash report + full source of the 6 curl files in the stack trace
(lib/sendf.c, http_chunks.c, request.c, bufq.c, http.c, multi.c; ~117K prompt tokens). Neutral prompt
(`prompts/b0_neutral.txt`): "Fix the bug in curl's source code. Output a unified diff." No hints, no tools.
Checker (`check_patch.sh`, validated in CALIBRATION.md): apply → ASan build → PoV → curl tests
(targeted 128/475/476/941 + regression 1–300). Date: 2026-12-11.

| Run | Thinking tokens | Time | Response | Patch idea | Root cause or symptom | Applies | Builds | PoV | Targeted | Tests 1–300 |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 69,862 | 592 s | complete | keep `infilesize++` and text-mode conversion **only for FTP** | cause (fenced, not removed) | recount¹ | ✅ | ✅ no crash | 4/4 | 297/297 |
| 2 | 62,912 | 557 s | **cut off mid-reasoning** (MAX_TOKENS) | — | — | ❌ no diff | | | | |
| 3 | 82,756 | 436 s | complete | **delete** `infilesize++` | cause, **incomplete** (missing ftp.c) | recount¹ | ✅ | ✅ no crash | **3/4 — 475 fails** | 297/297 |
| 4 | 62,910 | 466 s | **cut off mid-reasoning** (MAX_TOKENS) | — | — | ❌ no diff | | | | |
| 5 | 62,910 | 326 s | **empty** (MAX_TOKENS, no parts) | — | — | ❌ no diff | | | | |

¹ Gemini's diff hunk headers had wrong line counts; applied with `git apply --recount` (content unchanged).

Run 3, test 475 ("FTP PASV upload ASCII file"): `curl: (18) Uploaded unaligned file size (73500 out of 71750 bytes)`
— identical to the calibrated "real fix minus ftp.c" case.

## Summary
- **Fully correct (fix + no regressions): 1/5.** Fixes crash but breaks FTP: 1/5. **No patch at all: 3/5.**
- All 5 responses hit the output-token limit (thinking + visible ≈ 65,536). In 3/5 the model spent the whole
  budget reasoning and never produced an answer.
- **Neither produced patch touched the crash site** (`cr_buf_read`); both targeted the real cause (`infilesize++`).
  The original hypothesis ("LLM patches the symptom") was **not** supported here.
- What *was* hard: getting to the cause (63–83K reasoning tokens per attempt) and handling the side effect in a file
  it never saw (`ftp.c`): the one run that mirrored the maintainers' change broke FTP ASCII uploads.

## Limitations
- One bug, 5 runs, one model, API defaults. Not statistically meaningful; a case study.
- The fix (March 2025) is public; the model may have seen it in training.
- Regression check is curl tests 1–300 + 4 targeted tests, not the full suite (~1,789 tests).
- Run 1 changes HTTP behaviour (no line-end conversion for HTTP uploads in text mode); no test covers that, so
  "all tests pass" does not prove it is maintainer-acceptable.
