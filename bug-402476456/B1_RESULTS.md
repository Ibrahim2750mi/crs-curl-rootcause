# B1 — OSS-CRS patching agent (crs-gemini-cli) on ARVO 402476456 (1 run, 2026-12-11 23:33 → 00:25 IST)

Setup: `mentorship/b1/` — target packaged from the ARVO image (WORKDIR = curl), local crs-gemini-cli @ 23d9bb4 with
(a) 2 generic prompt lines added, (b) `required_llms` changed gemini-3-pro-preview → gemini-3.8-flash. Model
gemini-3.8-flash via LiteLLM over 4 API keys; llm_budget $5; AGENT_TIMEOUT 3600 s. PoV reproduced inside OSS-CRS first.

## Outcome: no patch — stopped by API quota, not by the agent
- Gemini CLI ran 49 min, then exited rc=1 after repeated HTTP 429:
  `generate_content_free_tier_requests, limit: 20 ... per day` on all keys.
- LiteLLM proxy: 76 requests — 54 OK, 19 × 429 (quota), 3 × 400.
- Tokens: 2,442,048 prompt + 29,740 completion; LiteLLM-reported spend $0.77.
- Source edits at the stop: 0 (agent was still investigating).

## What the agent did in 54 successful steps (from gemini_stdout.log)
Read the crash stack (cr_buf_read, add_chunk) → Curl_creader_set_buf → http.c set_reader → postfieldsize /
infilesize in transfer.c → cr_lc_read (sendf.c 970-1060) → decoded the PoV with read_corpus.py → CURLOPT_TRANSFERTEXT,
set.crlf, CURL_PREFER_LF_LINEENDS, prefer_ascii → git history of cr_lc_read → docs for TRANSFERTEXT/CRLF →
PROTO_FAMILY_FTP → callers of Curl_creader_set_* → readers in **ftp.c** (last step).
So, with tools, it reached the root cause *and* the FTP side of the coupling unaided — the part every single-call run
missed — but it was cut off before editing.

## Interpretation (careful)
- Inconclusive as a patching result (0 patches, but due to quota). Not comparable to B0's 1/5 success rate.
- Cost signal: one agent run made ~54+ model calls and sent ~2.4M prompt tokens (≈20× a single B0 call's ~117K),
  without finishing. Agent workflows on this bug need far more than a free-tier daily quota.
- Setup findings worth reporting (after verification): OSS-CRS `/tmp` compose dir not visible on Docker Desktop for
  Linux (same root cause as ossf/oss-crs#579; fix in open PR #602); crs-gemini-cli hard-codes `required_llms`
  even though GEMINI_MODEL is configurable.

---
# B1 run 2 (2026-12-12 13:33 → 14:32 IST, same setup, 5 keys)
Run dir: `.oss-crs-workdir/.../runs/1797062598yl1j8o`; copies in `mentorship/b1/run2/`.

## Outcome: no submitted patch — again stopped by free-tier quota, this time *after* writing a fix
- OSS-CRS result: Patches 0 / POVs 0. Gemini CLI exited at 14:32 after 28 retried 429s ("limit: 20 per day").
- LiteLLM: 92 × 200, 30 × 429, 5 × 503 on gemini-3.8-flash; 7 × 400 to `gemini-3-flash-preview` (Gemini CLI's
  own side calls, not routed to our model). Tokens: 6,701,005 prompt + 51,115 completion; reported spend $1.59.
- libCRS calls: 1 `run-pov` (baseline crash confirmed). It never reached `apply-patch-build` / `run-pov` / tests.
- The last agent line: "I will generate the patch diff and run `libCRS apply-patch-build`." So the working-tree
  diff (`b1/run2/worktree.diff`) is its intended patch, **not validated by the agent**.

## The agent's patch (3 hunks)
1. `http.c set_reader`, HTTPREQ_POST: recompute `postsize` from `postfieldsize`/`strlen(postfields)` and reset
   `infilesize` → the buffer reader can no longer get a length larger than the buffer (guards the crash path).
2. `sendf.c cr_lc_read`: only `infilesize++` when the protocol is FTP (maintainers removed the bump and adjusted
   ftp.c's size check instead).
3. `sendf.c do_init_reader_stack`: `prefer_ascii` adds the LF converter only for FTP — inside
   `#ifdef CURL_PREFER_LF_LINEENDS`, so likely a no-op in this Linux build.
Static read (not yet tested): different from the maintainer fix, keeps FTP behaviour as before (so test 475 may
pass), and changes HTTP POST size handling. Category pending the checker: likely "plausible alternative".

## Checker (run after the agent, by us — results/b1_run2/)
apply clean · build ok · **PoV: no crash** · targeted tests 128/475/476/941: 4/4 OK · regression 1–300: 297/297 OK.
Category: **plausible alternative** — fixes the crash and passes every test we run, including FTP test 475 that broke
2 of the trace-hint patches, but differs from the maintainer fix (keeps the FTP `infilesize++` instead of removing it
and changing ftp.c; adds an HTTP POST size recomputation). Caveats: the agent never validated it itself (quota);
our test set is 304 tests, not the full suite; 1 run only.
(First checker attempt failed on disk: a `docker commit` outlived the disk guard; fixed by freeing space and rerun.)

## Maintainer fix vs B1 patch — intent
- **Maintainers (3c9a1d3):** "the size should never lie" — delete the `infilesize++` bump entirely, make ftp.c's
  end-of-upload check accept more bytes sent when line conversion is on, add `cr_buf_rewind`. Removes the cause.
- **B1:** "the size may lie, but not hurt HTTP" — keep the bump for FTP only, and make HTTP POST recompute the size
  from the real data. Contains the problem instead of removing it; no rewind.
- Both fix the PoV and pass our 301 tests; the maintainers' fix is cleaner (one true size). B1's would likely not be
  accepted upstream as is.

## Process observations from run 2
- It followed the same path as run 1 (crash stack → set_reader → cr_lc_read → TRANSFERTEXT/CRLF docs → git history →
  ftp.c) and then went further: redirect/rewind code (`Curl_follow`, `Curl_req_soft_reset`), tests (lib549.c).
- ~92 calls and ~6.7M prompt tokens to reach a first patch — about 57× one B0 call's input.
