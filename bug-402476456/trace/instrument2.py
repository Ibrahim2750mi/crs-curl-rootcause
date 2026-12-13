#!/usr/bin/env python3
"""Level 2 (step 5 -> steps 3-4 again): trace every static write site of data->state.infilesize found by grep.
Each one-line write statement `S;` becomes `{ S; log(value); stack(); }` on the same line, so unbraced
if/else bodies keep their meaning. Usage: instrument2.py <curl_src_root>"""
import re, sys, collections

ROOT = sys.argv[1]
SITES = """lib/sendf.c:1036 lib/transfer.c:585 lib/transfer.c:588 lib/transfer.c:590 lib/transfer.c:593
lib/http.c:2132 lib/http.c:2195 lib/ftp.c:1578 lib/imap.c:796 lib/smtp.c:713 lib/smtp.c:1848
lib/vssh/wolfssh.c:673 lib/vssh/libssh.c:1307 lib/vssh/libssh2.c:1199""".split()

by_file = collections.defaultdict(list)
for s in SITES:
    f, ln = s.split(":")
    by_file[f].append(int(ln))

for f, lns in by_file.items():
    path = f"{ROOT}/{f}"
    lines = open(path).read().split("\n")
    for orig_ln in lns:
        # other instrumentation may have shifted lines: take the nearest one-line write of infilesize within +-10
        cands = [i for i in range(max(1, orig_ln - 10), min(len(lines), orig_ln + 10) + 1)
                 if re.search(r"infilesize\s*([+\-]?=[^=]|\+\+|--)", lines[i - 1])
                 and lines[i - 1].rstrip().endswith(";") and "[W2]" not in lines[i - 1]]
        assert cands, f"write site not found near {f}:{orig_ln}"
        ln = min(cands, key=lambda i: abs(i - orig_ln))
        src = lines[ln - 1]
        indent = re.match(r"\s*", src).group(0)
        stmt = src.strip()
        log = (f'fprintf(stderr, "\\n[W2] {f}:{orig_ln} {stmt.replace(chr(34), chr(39))} -> infilesize=%lld\\n", '
               f'(long long)data->state.infilesize); __sanitizer_print_stack_trace();')
        lines[ln - 1] = f"{indent}{{ {stmt} {log} }}"
    text = "\n".join(lines)
    header = []
    # curl's checksrc fails the build on long lines and on the `{ stmt; log; }` wrapping (BRACEPOS);
    # add each disable only once (instrument.py may already have added LONGLINE to sendf.c)
    if "!checksrc! disable LONGLINE" not in text:
        header.append("/* !checksrc! disable LONGLINE all */")
    header.append("/* !checksrc! disable BRACEPOS all */")
    if "void __sanitizer_print_stack_trace(void);" not in text:
        header.append("#include <stdio.h>\nvoid __sanitizer_print_stack_trace(void);")
    lines.insert(0, "\n".join(header))
    open(path, "w").write("\n".join(lines))
    print(f"instrumented {len(lns)} site(s) in {f}")
