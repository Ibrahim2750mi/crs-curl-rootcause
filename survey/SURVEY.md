# Survey: where are curl's heap memory-safety bugs fixed, relative to where ASan crashes? (2026-12-12)

Data: ARVO-Meta v3.0.0 `arvo.db`, all curl bugs with sanitizer=asan (30). Script: `survey.py` → `survey.json`.
Crash function = first frame in curl's own code (skips sanitizer, `memdebug.c` wrappers, `curl_fuzzer` harness).
Fix functions = from the fix commit's hunk headers + changed definitions (GitHub API). "Depth" = how many curl
frames up the crash stack the first fixed function appears (0 = crash function itself; — = not on the stack).
ARVO's fix mapping is automatic (`verified=0`); every fix title below was checked by hand against the crash.

## Heap bugs (22 in ARVO → 20 usable, 13 distinct fixes)

| Fix (distinct root cause) | Year | ARVO IDs | Class | Crash function | Fixed in | Depth | Verdict |
|---|---|---|---|---|---|---|---|
| urlapi UAF `02c6b984` | 2019 | 42478820, …821 | UAF | `seturl` | `seturl` (freed there too) | 0 | at crash site |
| setcharset `0b664ba9` | 2017 | 42505099 | overflow | `setcharset` | same | 0 | at crash site |
| pop3/imap/smtp get_message `8dd4edeb` | 2018 | 42516706 | overflow | `pop3_get_message` | same | 0 | at crash site |
| fnmatch `cb5accab` | 2018 | 42517205, 42518826, 42519094 | overflow | `loop` | same | 0 | at crash site |
| rtsp revert `f5e0f52d` | 2023 | 42522403 | overflow | `rtsp_rtp_readwrite` | same | 0 | at crash site |
| aws_sigv4 canon_query `a1532a33` | 2023 | 42527939 | overflow | `canon_query` | same | 0 | at crash site |
| strcpy_url `3c630f9b` | 2018 | 42539525, …527, …533, …540 | overflow | `strcpy_url` (2) / inside `mprintf` helper called by it (2) | `strcpy_url` | 0 / 2–4 | at crash site (helper-wrapped) |
| readwrite excess reads `d52dc476` | 2018 | 42530888 | overflow | `rtsp_rtp_readwrite` | `readwrite_data` (caller) | 1 | **elsewhere — caller passes bad length** |
| pingpong download buffer `c2d97362` | 2024 | 42532203 | UAF | `ftp_endofresp` (freed in `multi_done`, multi.c) | `Curl_pp_readresp`, ftp.c readers | 1 | **elsewhere — buffer ownership** |
| http2 nv copy `2a195151` | 2022 | 42508326, …327 | UAF | `h2_session_send` (freed in `Curl_dyn_free` via http.c) | `http2_send` | — | **elsewhere — not on crash stack** |
| aws_sigv4 date free `b8dabfb1` | 2023 | 42527642 | double free | `curl_slist_free_all` (1st free in `Curl_output_aws_sigv4`) | `make_headers` | — | **elsewhere — not on crash stack** |
| http restore buffer pointer `8c7b3737` | 2018 | 42537800 | overflow | `rtsp_rtp_readwrite` | `Curl_http_readwrite_headers` | — | **elsewhere — not on crash stack** |
| sendf line conversion `3c9a1d3f` | 2025 | 402476456 | overflow | `cr_buf_read` | `cr_lc_read` (earlier call) + ftp.c | 2* | **elsewhere — value set on an earlier call** |

\* `cr_lc_read` is on the crash stack, but the bad `infilesize++` happened during *previous* calls; the frame on the
stack is not where the value went wrong.

Excluded (ARVO fix mapping wrong): 42477466 (crash in fuzz harness `LLVMFuzzerTestOneInput`; "fix" is an HTTP/3 struct
change), 42512028 (mapped to a build-script commit).

## Result
- **Distinct heap root causes: 6 of 13 (46%) are fixed outside the crashing function**; 3 of those 13 are fixed in
  code that is **not on the crash stack at all** (+ 402476456, where the stack frame is the right function but the
  wrong call). By bug count: 7 of 20.
- **Every UAF / double free with a separate free site (4 of 5 distinct) was fixed away from the use site** — the
  freed-by stack points at multi.c / dynbuf.c / the sigv4 caller, not where ASan reported the use.
- The "fixed elsewhere" group is also the more recent one: 2022, 2023, 2024, 2025 vs mostly 2017–2018 for "at crash site".

## Non-heap ASan bugs (for completeness, not in scope)
Stack-buffer-overflow ×2 (`8346c90b`, crash `Curl_pp_readresp`, fix in conncache.c buffer size — elsewhere),
UNKNOWN READ ×3 (2 at crash site, 1 in caller `Curl_disconnect`), negative-size-param ×3 (1 at site; 2 are harness
crashes with a wrong mapping).

## Limitations
Small sample (13 distinct heap fixes). Fix-function detection uses hunk headers (approximate; checked by hand for the
"elsewhere" rows). ARVO's fix mapping is automatic; 2 heap mappings were wrong and excluded, others checked by title
only. "Fixed in the crash function" does not mean the fix was obvious from the crash.
