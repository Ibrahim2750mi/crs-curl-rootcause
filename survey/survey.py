#!/usr/bin/env python3
"""Survey: for curl ASan bugs in ARVO, does the fix change the function where ASan crashed?

Usage: python3 -I survey.py <arvo.db> <out.json>
Crash function = first stack frame in curl's own code (skipping sanitizer/libc frames, memdebug.c wrappers and
curl_fuzzer harness). For use-after-free / double-free also the 'freed by' frame.
Fix functions = enclosing-function names from the fix commit's hunk headers (git's @@ ... @@ <context>), plus
function definitions whose body lines appear changed. Approximate: hunk headers name the function at the hunk START.
"""
import json, re, sqlite3, subprocess, sys

DB, OUT = sys.argv[1], sys.argv[2]
FRAME = re.compile(r"#\d+ 0x[0-9a-f]+ in (\S+) (/src/curl/\S+?):(\d+)")
SKIP_FILES = ("lib/memdebug.c", "/src/curl_fuzzer/")
HEAP = ("heap-buffer-overflow", "heap-use-after-free", "heap-double-free")


def strip_ansi(s): return re.sub(r"\x1b\[[0-9;]*m", "", s).replace("\r\n", "\n")


def first_curl_frame(section):
    for fn, path, line in FRAME.findall(section):
        if any(s in path for s in SKIP_FILES):
            continue
        return {"func": fn, "file": path.replace("/src/curl/", ""), "line": int(line)}
    return None


def crash_frames(out):
    out = strip_ansi(out)
    i = out.find("ERROR: AddressSanitizer")
    body = out[i:] if i >= 0 else out
    parts = re.split(r"\n(?=(?:freed|previously allocated|allocated) by thread)", body)
    res = {"crash": first_curl_frame(parts[0])}
    for p in parts[1:]:
        if "freed by thread" in p.splitlines()[0]:
            res["freed"] = first_curl_frame(p)
    return res


def fix_info(sha):
    j = json.loads(subprocess.run(["gh", "api", f"repos/curl/curl/commits/{sha}"], capture_output=True,
                                  text=True, check=True).stdout)
    files, funcs = [], set()
    for f in j.get("files", []):
        name = f["filename"]
        if not re.match(r"(lib|src|include)/", name):
            continue
        files.append(name)
        for hdr in re.findall(r"^@@ [^@]+ @@ ?(.*)$", f.get("patch", ""), re.M):
            m = re.search(r"([A-Za-z_]\w*)\s*\(", hdr)
            if m:
                funcs.add((name, m.group(1)))
        for line in f.get("patch", "").splitlines():  # changed lines that are themselves a function definition
            m = re.match(r"^[+-](?:static\s+)?[\w\s\*]+?\b([A-Za-z_]\w*)\s*\([^;]*$", line)
            if m and m.group(1) not in ("if", "while", "for", "switch", "return", "sizeof"):
                funcs.add((name, m.group(1)))
    return {"date": j["commit"]["author"]["date"][:10], "title": j["commit"]["message"].splitlines()[0],
            "files": files, "funcs": sorted(f"{a}:{b}" for a, b in funcs)}


def classify(frame, fix):
    if not frame:
        return "no curl frame"
    names = {x.split(":")[1] for x in fix["funcs"]}
    if frame["func"] in names:
        return "same function"
    if frame["file"] in fix["files"]:
        return "same file, other function"
    return "different file"


rows, cache = [], {}
c = sqlite3.connect(DB)
for lid, ctype, sha, out, target in c.execute(
        "select localId, crash_type, fix_commit, crash_output, fuzz_target from arvo "
        "where project='curl' and sanitizer='asan' order by localId"):
    fr = crash_frames(out)
    if sha not in cache:
        cache[sha] = fix_info(sha)
    fix = cache[sha]
    rows.append({"id": lid, "type": ctype, "target": target, "heap": any(h in ctype.lower() for h in HEAP),
                 "crash": fr.get("crash"), "freed": fr.get("freed"), "fix_sha": sha[:12], **fix,
                 "crash_vs_fix": classify(fr.get("crash"), fix),
                 "free_vs_fix": classify(fr["freed"], fix) if fr.get("freed") else None})
json.dump(rows, open(OUT, "w"), indent=1)
print(f"{len(rows)} bugs, {len(cache)} distinct fix commits -> {OUT}")
