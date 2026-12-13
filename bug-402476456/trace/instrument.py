#!/usr/bin/env python3
"""Step 4 via trace points: insert a log line at each static write site found in step 3 (and before the crash line).
Runs inside the throwaway container on /src/curl/lib/<file>. Each entry: (line, before?, fmt, args, stack?)."""
import sys

FILE = sys.argv[1]
SITES = [  # from step 3 + the crash statement (line numbers in the vulnerable sendf.c)
    (1298, True,  "[C] sendf.c:1298 cr_buf_read memcpy: index=%lu nread=%lu ctx->blen=%lu",
                  "(unsigned long)ctx->index, (unsigned long)nread, (unsigned long)ctx->blen", False),
    (1300, False, "[W] sendf.c:1300 cr_buf_read ctx->index += nread -> index=%lu (blen=%lu)",
                  "(unsigned long)ctx->index, (unsigned long)ctx->blen", False),
    (1342, False, "[W] sendf.c:1342 cr_buf_resume_from ctx->buf += boffset (boffset=%lu)",
                  "(unsigned long)boffset", True),
    (1343, False, "[W] sendf.c:1343 cr_buf_resume_from ctx->blen -= boffset -> blen=%lu",
                  "(unsigned long)ctx->blen", False),
    (1373, False, "[W] sendf.c:1373 Curl_creader_set_buf ctx->buf = buf (%p)", "(void *)buf", False),
    (1374, False, "[W] sendf.c:1374 Curl_creader_set_buf ctx->blen = blen -> blen=%lu",
                  "(unsigned long)ctx->blen", True),
    (1375, False, "[W] sendf.c:1375 Curl_creader_set_buf ctx->index = 0", "0", False),
]

lines = open(FILE).read().split("\n")
for ln, before, fmt, args, stack in sorted(SITES, key=lambda s: -s[0]):  # bottom-up keeps numbers valid
    stmt = f'fprintf(stderr, "\\n{fmt}\\n", {args});'
    if stack:
        stmt += " __sanitizer_print_stack_trace();"
    idx = ln - 1 if before else ln
    lines.insert(idx, "  " + stmt)
# curl's maintainer-mode style checker (checksrc) fails the build on lines > 79 chars; disable that check here
lines.insert(0, "/* !checksrc! disable LONGLINE all */\n#include <stdio.h>\nvoid __sanitizer_print_stack_trace(void);")
open(FILE, "w").write("\n".join(lines))
print(f"instrumented {len(SITES)} sites in {FILE}")
