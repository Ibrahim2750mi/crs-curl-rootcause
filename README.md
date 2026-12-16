# Crash site ≠ root cause: LLM patching of a curl heap bug, with and without a value trace

<!-- TODO (write in your own words): 2–4 sentences on what this is and why you did it. -->

Work done for the OSS-CRS LFX mentorship (Winter 2027) application. One real curl bug, several ways of asking an LLM
to fix it, one existing OSS-CRS patching agent, and a checker that grades every patch the same way.

## The bug
[ARVO 402476456](https://github.com/n132/ARVO-Meta): heap-buffer-overflow in curl's `cr_buf_read` (`lib/sendf.c`),
found by OSS-Fuzz (`curl_fuzzer_http`). The crash site is not the cause: `cr_lc_read` bumps `data->state.infilesize`
on earlier calls, and HTTP POST later uses that size as the buffer length. Maintainers' fix:
[curl 3c9a1d3](https://github.com/curl/curl/commit/3c9a1d3f) (sendf.c + ftp.c). Not a CVE.

## Results (all `gemini-3.8-flash`)
| Setup | Runs | Fixes crash, all tests pass | Fixes crash, breaks FTP test 475 | No usable patch |
|---|---|---|---|---|
| One call, neutral prompt | 5 | 1 | 1 | 3 (token limit) |
| One call + 3 generic hints | 5 | 0 | 0 | 5 |
| One call + automated value trace | 5 | 2 | 2 | 1 (malformed diff) |
| crs-gemini-cli in OSS-CRS (agent with tools) | 2 | 1¹ | 0 | 1 (quota) |

¹ Run 2 wrote a patch but hit the free-tier quota before validating it; graded afterwards by our checker. It took
92 model calls and 6.7M prompt tokens. Run 1 stopped on quota after 54 calls with no edit.

No patch matched the maintainers' fix. Details: [STEP5_RESULTS.md](bug-402476456/STEP5_RESULTS.md),
[B0_RESULTS.md](bug-402476456/B0_RESULTS.md), [B1_RESULTS.md](bug-402476456/B1_RESULTS.md).

Checker ([check_patch.sh](bug-402476456/check_patch.sh)): apply → ASan build → PoV → curl tests 128/475/476/941 +
1–300. Validated first on known patches ([CALIBRATION.md](bug-402476456/CALIBRATION.md)): it passes the real fix and
catches the real fix minus `ftp.c` (test 475).

## Limitations
One bug, small N (≤5 runs per setup), one model, free-tier API. 304 of curl's ~1,789 tests. The fix is public
(March 2025), so the model may have seen it. The trace was produced by my scripts, not by a CRS.

<!-- TODO (your words): approach + open questions, mapped to the program weeks
     (gdb/rr vs trace points, vincent's empty `value` request, use-after-free). -->

## Layout
- `bug-402476456/` — runner (`baseline.py`), prompts, checker, raw runs (`runs/`), checker output (`results/`),
  value trace (`trace/`, `TRACE_PROCEDURE.md`), maintainers' fix (`reference/`).
- `b1/` — OSS-CRS setup for crs-gemini-cli: target from the ARVO image, compose + LiteLLM config (key names only),
  `crs-gemini-cli.patch` (2 prompt lines + `required_llms`, on Team-Atlanta/crs-gemini-cli@23d9bb4), run logs.
- `survey/` — where curl's ARVO heap bugs were fixed relative to the crash ([SURVEY.md](survey/SURVEY.md), hand-checked),
  and the same check run automatically on libxml2, Ghostscript and others ([SURVEY2_OTHER_PROJECTS.md](survey/SURVEY2_OTHER_PROJECTS.md)).
- `docs/` — curl CVE survey, ARVO curl bug list, notes on crs-vincent.
- `setup/` — OSS-CRS local setup notes and the libxml2 crs-libfuzzer run.

## Reproduce (outline)
- One-shot run: `python3 bug-402476456/baseline.py --help` (needs `GEMINI_API_KEY` in the environment).
- Check a patch: `bug-402476456/prebuild.sh` once (~13 min, ~15 GB disk), then
  `bug-402476456/check_patch.sh <patch.diff> <out_dir>`.
- B1: see `b1/compose.yaml`; run with `uv run oss-crs run --compose-file b1/compose.yaml --fuzz-proj-path
  b1/target-curl-402476456 --target-harness curl_fuzzer_http --pov b1/pov/402476456.poc --timeout 4500`
  from an OSS-CRS checkout (paths in `compose.yaml` are absolute to my machine).
