#!/usr/bin/env python3
"""Generalised crash-function vs fix-function survey (same method as survey/survey.py, any ARVO project).
Usage: python3 -I survey2.py <arvo.db> <project> <src_dir> <github owner/repo> <out.json>
Heap bugs only (heap-buffer-overflow, heap-use-after-free, heap-double-free), sanitizer asan.
Per bug: crash function = first frame under /src/<src_dir>/ that is not a fuzz harness; fixed functions = hunk-header
function names + changed definition lines of the fix commit (GitHub API). Approximate, unverified by hand.
"""
import json, re, sqlite3, subprocess, sys, collections

DB, PROJ, SRC, REPO, OUT = sys.argv[1:6]
FRAME = re.compile(r"#\d+ 0x[0-9a-f]+ in (\S+) /src/" + re.escape(SRC) + r"/(\S+?):(\d+)")
SKIP = ("fuzz/", "memdebug", "test")


def clean(s): return re.sub(r"\x1b\[[0-9;]*m", "", s).replace("\r\n", "\n")


def frames(section):
    out = []
    for fn, path, line in FRAME.findall(section):
        if any(k in path for k in SKIP):
            continue
        out.append({"func": fn, "file": path, "line": int(line)})
    return out


def parse(out):
    out = clean(out)
    i = out.find("ERROR: AddressSanitizer")
    body = out[i:] if i >= 0 else out
    parts = re.split(r"\n(?=(?:freed|previously allocated|allocated) by thread)", body)
    res = {"stack": frames(parts[0]), "freed": []}
    for p in parts[1:]:
        if "freed by thread" in p.splitlines()[0]:
            res["freed"] = frames(p)
    return res


def fix_info(sha):
    r = subprocess.run(["gh", "api", f"repos/{REPO}/commits/{sha}"], capture_output=True, text=True)
    if r.returncode:
        return None
    j = json.loads(r.stdout)
    files, funcs = [], set()
    for f in j.get("files", []):
        name = f["filename"]
        if any(k in name for k in SKIP) or not re.search(r"\.(c|h|cc|cpp)$", name):
            continue
        files.append(name)
        patch = f.get("patch", "")
        for hdr in re.findall(r"^@@ [^@]+ @@ ?(.*)$", patch, re.M):
            m = re.search(r"([A-Za-z_]\w*)\s*\(", hdr)
            if m:
                funcs.add(m.group(1))
        for line in patch.splitlines():
            m = re.match(r"^[+-](?:static\s+)?[\w\s\*]+?\b([A-Za-z_]\w*)\s*\([^;]*$", line)
            if m and m.group(1) not in ("if", "while", "for", "switch", "return", "sizeof"):
                funcs.add(m.group(1))
    return {"date": j["commit"]["author"]["date"][:10], "title": j["commit"]["message"].splitlines()[0],
            "files": files, "funcs": sorted(funcs)}


def classify(stack, freed, fix):
    if not stack:
        return "no project frame"
    if not fix or not fix["funcs"]:
        return "unclear (no C function in fix)"
    names = set(fix["funcs"])
    if stack[0]["func"] in names:
        return "at crash site"
    depth = next((i for i, f in enumerate(stack) if f["func"] in names), None)
    if depth is not None:
        return "caller on crash stack"
    if freed and any(f["func"] in names for f in freed):
        return "at free site"
    return "not on crash stack"


c = sqlite3.connect(DB)
rows, cache = [], {}
for lid, ctype, sha, out in c.execute(
        "select localId, crash_type, fix_commit, crash_output from arvo where project=? and sanitizer='asan' "
        "and (lower(crash_type) like 'heap-buffer-overflow%' or lower(crash_type) like 'heap-use-after-free%' "
        "or lower(crash_type) like 'heap-double-free%') order by localId", (PROJ,)):
    p = parse(out)
    sha = (sha or "").strip()
    if sha and sha not in cache:
        cache[sha] = fix_info(sha)
    fix = cache.get(sha)
    rows.append({"id": lid, "type": ctype, "sha": sha[:12], "crash": p["stack"][0] if p["stack"] else None,
                 "fix": fix, "verdict": classify(p["stack"], p["freed"], fix)})
json.dump(rows, open(OUT, "w"), indent=1)

# distinct fixes: one verdict per fix commit (first bug's verdict)
by_fix = {}
for r in rows:
    by_fix.setdefault(r["sha"], r)
print(f"{PROJ}: {len(rows)} heap bugs, {len(by_fix)} distinct fix commits")
for label, pool in (("by bug", rows), ("by distinct fix", list(by_fix.values()))):
    print(" ", label, dict(collections.Counter(r["verdict"] for r in pool)))
for t in ("Heap-buffer-overflow", "Heap-use-after-free"):
    pool = [r for r in by_fix.values() if r["type"].startswith(t)]
    print(" ", t, "distinct:", dict(collections.Counter(r["verdict"] for r in pool)))
years = collections.Counter((r["fix"] or {}).get("date", "????")[:4] for r in by_fix.values())
print("  fix years:", dict(sorted(years.items())))
