#!/usr/bin/env python3
"""B0 baseline: one plain LLM call -> patch, for ARVO bug 402476456 (curl).

What the model gets (and nothing else):
  - the ASan crash report (crash.log)
  - the full source of every curl file that appears in the crash stack trace
  - the prompt template (prompts/*.txt)

Usage:
  python3 baseline.py --runs 5                                  # B0, neutral prompt
  python3 baseline.py --runs 5 --prompt prompts/b0_rootcause.txt --tag b0_rootcause   # step 5

Each run is saved to runs/<tag>/runN/: prompt.txt, response.json, response.txt, patch.diff, meta.json
Then check each patch with:  ./check_patch.sh runs/<tag>/runN/patch.diff results/<tag>/runN
"""
import argparse
import datetime
import http.client
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "curl-vul"
API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def load_api_key(name: str = "GEMINI_API_KEY") -> str:
    """API key `name` from the environment, else from oss-crs/.env (never printed)."""
    if os.environ.get(name):
        return os.environ[name]
    env_file = HERE.parents[1] / ".env"
    for line in env_file.read_text().splitlines():
        if line.startswith(f"{name}="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit(f"{name} not found in environment or .env")


def files_in_stack_trace(crash_log: str) -> list[str]:
    """curl source files named in the stack trace, in order of first appearance.
    Only /src/curl/... (not the fuzzer harness or llvm runtime)."""
    seen = []
    for m in re.finditer(r"/src/curl/([\w/.-]+\.[ch]):\d+", crash_log):
        if m.group(1) not in seen:
            seen.append(m.group(1))
    return seen


def build_prompt(template: str, crash_log: str, files: list[str]) -> str:
    blocks = []
    for rel in files:
        code = (SRC / rel).read_text(errors="replace")
        blocks.append(f'<file path="{rel}">\n{code}\n</file>')
    return template.format(crash_report=crash_log.strip(), source_files="\n\n".join(blocks))


def call_gemini(model: str, key: str, prompt: str, thinking_budget: int | None = None,
                thinking_level: str | None = None) -> dict:
    payload = {"contents": [{"role": "user", "parts": [{"text": prompt}]}]}
    tc = {}
    if thinking_budget is not None:
        # NOTE: accepted but IGNORED by gemini-3.8-flash (tb32k runs still used ~63K thinking tokens)
        tc["thinkingBudget"] = thinking_budget
    if thinking_level is not None:
        # Gemini 3+ control. gemini-3.8-flash: low | medium (default) | high. No numeric cap is documented;
        # thinking + visible output share the model's 65,536 outputTokenLimit.
        tc["thinkingLevel"] = thinking_level.upper()
    if tc:
        payload["generationConfig"] = {"thinkingConfig": tc}
    body = json.dumps(payload).encode()
    req = urllib.request.Request(
        API.format(model=model), data=body,
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    attempts = 6
    for attempt in range(1, attempts + 1):  # retry server overload AND dropped connections
        try:
            # run1 took 592s (~70K "thinking" tokens), so allow up to 30 min per call
            with urllib.request.urlopen(req, timeout=1800) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")
            if e.code == 429 and ("PerDay" in msg or "per day" in msg.lower()):
                sys.exit("daily request quota exhausted (free tier: 20/day for this model) - retrying won't help; "
                         + (re.search(r"retry in [^.\n]*", msg) or [""])[0])
            if e.code not in (429, 500, 502, 503, 504):
                sys.exit(f"API error {e.code}: {msg[:500]}")
            reason = f"HTTP {e.code}"
        except (http.client.IncompleteRead, http.client.RemoteDisconnected,
                ConnectionError, urllib.error.URLError, TimeoutError,
                json.JSONDecodeError) as e:
            reason = f"connection problem ({type(e).__name__})"
        if attempt == attempts:
            sys.exit(f"giving up after {attempts} attempts ({reason})")
        wait = 30 * attempt
        print(f"  {reason}, retrying in {wait}s (attempt {attempt}/{attempts})")
        time.sleep(wait)


def looks_like_diff(s: str) -> bool:
    """A real unified diff has a +++ file header and at least one @@ hunk header."""
    return bool(re.search(r"^\+\+\+ \S", s, re.M) and re.search(r"^@@ .* @@", s, re.M))


def extract_diff(text: str) -> str:
    """Return the last ```diff block that is a real unified diff, else "" (no patch).
    (The old fallback grabbed any text after '--- ', which turned reasoning monologue into a fake 'diff'.)"""
    blocks = re.findall(r"```(?:diff|patch)\s*\n(.*?)```", text, re.S)
    for b in reversed(blocks):
        if looks_like_diff(b):
            return b.rstrip() + "\n"
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="gemini-3.8-flash")
    ap.add_argument("--prompt", default="prompts/b0_neutral.txt")
    ap.add_argument("--tag", default="b0_neutral")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--crash-log", default="../402476456-crash.log")
    ap.add_argument("--dry-run", action="store_true", help="build and save the prompt, don't call the API")
    ap.add_argument("--key-name", default="GEMINI_API_KEY",
                    help="which .env/environment variable holds the API key (e.g. GEMINI_API_KEY_BACKUP)")
    ap.add_argument("--thinking-budget", type=int, default=None,
                    help="thinkingBudget (older models). IGNORED by gemini-3.8-flash - use --thinking-level")
    ap.add_argument("--thinking-level", choices=["low", "medium", "high"], default=None,
                    help="Gemini 3+ thinking depth; gemini-3.8-flash default is medium")
    args = ap.parse_args()

    crash_log = (HERE / args.crash_log).read_text()
    files = files_in_stack_trace(crash_log)
    prompt = build_prompt((HERE / args.prompt).read_text(), crash_log, files)
    print(f"files given to the model: {files}")
    print(f"prompt size: {len(prompt):,} chars")

    out_root = HERE / "runs" / args.tag
    out_root.mkdir(parents=True, exist_ok=True)
    (out_root / "prompt.txt").write_text(prompt)
    if args.dry_run:
        print(f"dry run: prompt saved to {out_root / 'prompt.txt'}")
        return

    key = load_api_key(args.key_name)
    for _ in range(args.runs):
        # next run number = 1 + highest *completed* run (a run counts once response.txt exists)
        done = [int(p.parent.name[3:]) for p in out_root.glob("run*/response.txt")]
        n = max(done, default=0) + 1
        d = out_root / f"run{n}"
        print(f"[{args.tag} run{n}] calling {args.model} ...")
        t0 = time.time()
        resp = call_gemini(args.model, key, prompt, args.thinking_budget, args.thinking_level)
        secs = time.time() - t0
        d.mkdir(exist_ok=True)  # created only after a successful response: no empty folders
        text = "".join(
            p.get("text", "") for c in resp.get("candidates", [])[:1]
            for p in c.get("content", {}).get("parts", [])
        )
        diff = extract_diff(text)
        (d / "response.json").write_text(json.dumps(resp, indent=2))
        (d / "response.txt").write_text(text)
        (d / "patch.diff").write_text(diff)
        (d / "meta.json").write_text(json.dumps({
            "model": args.model, "prompt_file": args.prompt, "files_given": files,
            "time_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "seconds": round(secs, 1), "usage": resp.get("usageMetadata"),
            # STOP = finished normally; MAX_TOKENS = ran out of output budget (likely no real diff)
            "finish_reason": (resp.get("candidates") or [{}])[0].get("finishReason"),
            "settings": "API defaults (no temperature/top_p set)",
            "thinking_budget": args.thinking_budget,
            "thinking_level": args.thinking_level or "API default (medium for gemini-3.8-flash)",
        }, indent=2))
        files_touched = re.findall(r"^\+\+\+ b?/?(\S+)", diff, re.M)
        print(f"  {secs:.0f}s, diff {'EMPTY' if not diff else f'{len(diff)} chars'}, files: {files_touched}")


if __name__ == "__main__":
    main()
