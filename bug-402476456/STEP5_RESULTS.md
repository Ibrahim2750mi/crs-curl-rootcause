# Step 5 results — does a tool-generated value trace help? (ARVO 402476456, 2026-12-11)

All variants: `gemini-3.8-flash`, one call per run, same crash report + same 6 stack-trace files (~117K prompt tokens),
same checker (CALIBRATION.md). Model output limit is 65,536 tokens *including* hidden thinking.

| Variant | What changes | Runs | Finished normally (STOP) | Usable patch | Fixes crash, all tests pass | Fixes crash, breaks FTP (test 475) | Matches maintainer fix |
|---|---|---|---|---|---|---|---|
| **B0** neutral prompt | — | 5 | 0/5 (all MAX_TOKENS) | 2/5 | 1 | 1 | 0 |
| **b0_generic** | + 3 generic lines¹ | 5² | 0/5 | 0/5 | 0 | 0 | 0 |
| b0_generic + `thinking_level=low` | + less hidden thinking | 1 (stopped) | 0/1 | 0/1 | 0 | 0 | 0 |
| **b0_generic_trace** | + automated value-origin trace³ | 5 | **5/5** | **4/5**⁴ | **2** | 2 | 0 |

¹ "The crash site may not be the root cause; trace where the bad length comes from." / "If your patch changes a
  variable's behavior, check its other uses."
² 3 runs + 2 runs where `thinkingBudget=32768` was sent but ignored by the model (identical condition in practice).
³ Facts only, produced by TRACE_PROCEDURE.md (written before running it; fix commit not consulted): trace points on
  every static write site of the crash statement's fields, then one level up (`data->state.infilesize`).
⁴ Run 5 wrote a "restrict to FTP" fix but the diff was malformed (corrupt hunk) → counted as no usable patch.

Mean hidden-thinking tokens / time per call: B0 68,270 / 475 s; trace 43,863 / 346 s.

## Per-run, trace variant
| Run | Thinking | Patch idea | Apply | PoV | Targeted | 1–300 |
|---|---|---|---|---|---|---|
| 1 | 48,018 | restrict `infilesize++` + text-mode conversion to FTP | clean | fixed | 4/4 | 297/297 |
| 2 | 42,193 | delete `infilesize++` | recount | fixed | **3/4 (475)** | 297/297 |
| 3 | 30,455 | byte-identical to run 2 (not re-checked) | | | | |
| 4 | 52,746 | restrict to FTP (CURLPROTO_FTP\|FTPS) | clean | fixed | 4/4 | 297/297 |
| 5 | 45,902 | restrict to FTP, malformed diff | **FAIL** | | | |

## Findings
1. **The trace changed whether the model finishes**: 0/10 normal completions without it, 5/5 with it; ~36% less
   hidden thinking and ~27% less time per call.
2. **It did not change the quality ceiling**: every patch is one of the same two ideas seen in B0 — "restrict to FTP"
   (keeps the hack; plausible alternative, behavior change for HTTP text mode untested) or "delete infilesize++"
   (maintainers' core change, but without the ftp.c update → FTP ASCII upload regression). 0/15 runs across all
   variants produced the maintainers' complete fix (delete + ftp.c size check + cr_buf_rewind).
3. **Generic instructions alone did not help** (0/5 usable); neither did lowering thinking (reasoning moved into the
   visible answer and hit the same 65,536-token ceiling).
4. The remaining gap is **side effects outside the crash path** (`ftp.c`): the natural next step is usage tracking of
   the variable the patch changes (`infilesize` is read in `ftp_done()`), fed back to the model for one revision.

## Limitations
One bug; 5 runs per variant (fewer for the low-thinking variant); one model; trace produced by a semi-manual
application of a written procedure (automating it is future work); regression check = curl tests 1–300 + 4 targeted,
not the full suite; the fix is public (March 2025), so training-data exposure cannot be ruled out.
