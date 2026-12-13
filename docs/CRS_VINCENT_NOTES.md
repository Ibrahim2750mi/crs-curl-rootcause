# crs-vincent — how it compares to this proposal (read 2026-12-12, repo Team-Atlanta/crs-vincent @ 44707f6)

## How it works
- Pipeline (LLM-driven, static): root-cause analysis → property analysis → patch → validate via libCRS
  (`apply-patch-build`, `run-pov`, `apply-patch-test`), with compile / PoV / test feedback loops.
- The LLM pulls code through typed requests the orchestrator answers: `definition`, `reference`,
  `similar` (embedding search, needs `text-embedding-3-large`), `import`, `line` (+ `java_definition`).
- RCA prompt (`prompts/vincent_system_prompt`, "Root Cause Analysis"): explicitly tells the model the sanitizer
  shows symptoms, e.g. "An integer overflow bug might lead to a heap overflow ... due to the use of the corrupted
  length variable." So the *goal* (crash site ≠ root cause) is already recognised.
- Property analysis: the LLM infers program invariants ("[PROP] ... [/PROP]") from code it requested.

## Gaps relevant to this proposal (verified in code)
1. **No runtime information reaches the model.** A `value` request type exists in the parser
   (`functions.py:154`, `LLMRequestType.RUNTIME_VALUE`) and dispatcher (`request_handler.py:100`), but
   `RuntimeValueRequestHandler.handle_request` returns `""` (16-line stub), and the type is not listed in the
   prompt's "Request Types" section. → Root-cause analysis is purely static reasoning.
2. **Usage lookup is LLM-initiated and sampled.** `reference` requests return at most 10 snippets, "randomly
   selected" when there are more (`reference_handler.py:46,70`). For `infilesize` (14 write sites + many reads)
   a random 10 can miss `ftp.c`. Nothing automatically checks the uses of what a candidate patch changes.

## Why is the `value` handler empty? (checked 2026-12-12)
- No recorded reason. The stub came in with crs-vincent's first commit (f78851e, 2026-03-10, "import vincent patcher
  implementation") unchanged since; it was copied from Team-Atlanta/aixcc-afc-atlantis, where it is already
  `return ""` in that repo's initial commit (aab598f, 2025-08-06). crs-vincent has 7 commits, 1 PR, no issues on it.
- Asked in Slack (user's own message): why CRSs don't use gdb/rr runtime info, and whether the stub is just unimplemented.

## rr as a localizer backend (from rr docs / forums, not tested)
- Docker: needs `--cap-add=SYS_PTRACE` and seccomp allowing `ptrace`, `perf_event_open`, `process_vm_writev`
  (documented fix: `seccomp=unconfined`; no audited narrow profile exists). Security trade-off for a CRS runner.
- VMs: works only if the hypervisor virtualizes CPU perf counters (KVM/VMware yes, Xen no). Unknown for Docker
  Desktop's VM. Some cloud CI runners block it (GitLab issue 423460).
- ASan works under rr (rr author's blog; Firefox ASan docs). AMD Zen supported with a workaround (SpecLockMap).
- rr.soft: third-party fork without hardware counters — unknown maturity.
- Speed is not the issue (one recorded PoV run, ~0.4 s natively); setup/permissions are.
- AURORA: needs hours of crash-exploration fuzzing + Intel Pin; output is a predicate, not a value history.
