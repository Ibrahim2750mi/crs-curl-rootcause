# curl bugs in ARVO (from ARVO-Meta release v3.0.0, arvo.db)

All 39: reproduced=1, patch_located=1, verified=0 (no human check). Images: `n132/arvo:<ID>-vul` / `-fix`.

| ARVO ID | Fuzz target | Sanitizer | Crash type | Severity | Fix commit |
|---|---|---|---|---|---|
| 42470017 | curl_fuzzer_http | ubsan | Null-dereference READ | Medium | [78d5302b5c05](https://github.com/curl/curl/commit/78d5302b5c05a49ecfa2ee8b8f1a21a2902357d3) |
| 42472402 | curl_fuzzer_ftp | asan | UNKNOWN READ | Medium | [f3ce38739fa4](https://github.com/curl/curl/commit/f3ce38739fa49008e36959aa8189c01ab1bad5b5) |
| 42477423 | curl_fuzzer_rtmp | asan | Negative-size-param | Medium | [65fda739ee35](https://github.com/curl/curl/commit/65fda739ee35c090b2e6d91229287de734f0fbae) |
| 42477424 | curl_fuzzer_pop3 | msan | Use-of-uninitialized-value | Medium | [65fda739ee35](https://github.com/curl/curl/commit/65fda739ee35c090b2e6d91229287de734f0fbae) |
| 42477426 | curl_fuzzer_pop3 | msan | Use-of-uninitialized-value | Medium | [84ced9389e1a](https://github.com/curl/curl/commit/84ced9389e1a7f576812e0675b37056331c4dbcd) |
| 42477432 | curl_fuzzer_smtp | asan | Negative-size-param | Medium | [65fda739ee35](https://github.com/curl/curl/commit/65fda739ee35c090b2e6d91229287de734f0fbae) |
| 42477466 | curl_fuzzer_smb | asan | Heap-buffer-overflow READ 1 | Medium | [65fda739ee35](https://github.com/curl/curl/commit/65fda739ee35c090b2e6d91229287de734f0fbae) |
| 42477658 | curl_fuzzer_smb | msan | Use-of-uninitialized-value | Medium | [6de10536928d](https://github.com/curl/curl/commit/6de10536928d212387cc22fbf6e9793f260fc390) |
| 42477670 | curl_fuzzer_smtp | msan | Use-of-uninitialized-value | Medium | [4d0306c6982a](https://github.com/curl/curl/commit/4d0306c6982ad80be532438265c52c39a55889a0) |
| 42478455 | curl_fuzzer_http | msan | Use-of-uninitialized-value | Medium | [62ffab9dcbff](https://github.com/curl/curl/commit/62ffab9dcbff5a3cc6254962e32acbd6f48bb385) |
| 42478820 | curl_fuzzer_http | asan | Heap-use-after-free READ 6 | High | [02c6b984cb7a](https://github.com/curl/curl/commit/02c6b984cb7a2e01f290544a53a24d30fc7ab32e) |
| 42478821 | curl_fuzzer_http | asan | Heap-use-after-free READ 1 | High | [02c6b984cb7a](https://github.com/curl/curl/commit/02c6b984cb7a2e01f290544a53a24d30fc7ab32e) |
| 42483351 | curl_fuzzer | asan | UNKNOWN READ | Medium | [54a2b63c704c](https://github.com/curl/curl/commit/54a2b63c704cd963dd17101477c62afd30d1b319) |
| 42484287 | curl_fuzzer_imap | asan | Stack-buffer-overflow WRITE {*} | High | [8346c90b789e](https://github.com/curl/curl/commit/8346c90b789e249e42cd1e9f4542f5c55a1cc917) |
| 42484290 | curl_fuzzer_ftp | asan | Stack-buffer-overflow WRITE {*} | High | [8346c90b789e](https://github.com/curl/curl/commit/8346c90b789e249e42cd1e9f4542f5c55a1cc917) |
| 42490732 | curl_fuzzer | msan | Use-of-uninitialized-value | Medium | [a259eee99f2a](https://github.com/curl/curl/commit/a259eee99f2a3d181f4d3254482707f4a0ec4747) |
| 42490798 | curl_fuzzer | asan | Negative-size-param | Medium | [debf23eead5a](https://github.com/curl/curl/commit/debf23eead5a67b82bae668929c798196a42adc3) |
| 42496338 | curl_fuzzer_pop3 | asan | UNKNOWN READ | Medium | [3e820fbf25f3](https://github.com/curl/curl/commit/3e820fbf25f38743fd30e0ce96ba9ae34791aa7c) |
| 42502820 | curl_fuzzer_http | ubsan | Index-out-of-bounds | Medium | [cda89c8b58bc](https://github.com/curl/curl/commit/cda89c8b58bc6421911e6455120b86d39bf4c2b5) |
| 42505099 | curl_fuzzer_ftp | asan | Heap-buffer-overflow READ 1 | Medium | [0b664ba96843](https://github.com/curl/curl/commit/0b664ba968437715819bfe4c7ada5679d16ebbc3) |
| 42508325 | curl_fuzzer | msan | Use-of-uninitialized-value | Medium | [2a1951519e78](https://github.com/curl/curl/commit/2a1951519e78c1aa404ec0201b9eaeae469d757b) |
| 42508326 | curl_fuzzer_http | asan | Heap-use-after-free READ 4 | High | [2a1951519e78](https://github.com/curl/curl/commit/2a1951519e78c1aa404ec0201b9eaeae469d757b) |
| 42508327 | curl_fuzzer | asan | Heap-use-after-free READ 3 | High | [2a1951519e78](https://github.com/curl/curl/commit/2a1951519e78c1aa404ec0201b9eaeae469d757b) |
| 42512028 | curl_fuzzer_imap | asan | Heap-buffer-overflow WRITE {*} | High | [b399b04902c4](https://github.com/curl/curl/commit/b399b04902c43f479b51b142505700edcfc34271) |
| 42516706 | curl_fuzzer_pop3 | asan | Heap-buffer-overflow READ 1 | Medium | [8dd4edeb90ab](https://github.com/curl/curl/commit/8dd4edeb90ab7bb1df5339fd29422860bf86c585) |
| 42517205 | curl_fuzzer_ftp | asan | Heap-buffer-overflow READ 1 | Medium | [cb5accab9ee3](https://github.com/curl/curl/commit/cb5accab9ee3abdee777b59b463b5e0ca05a490a) |
| 42518826 | curl_fuzzer_fnmatch | asan | Heap-buffer-overflow READ 1 | Medium | [cb5accab9ee3](https://github.com/curl/curl/commit/cb5accab9ee3abdee777b59b463b5e0ca05a490a) |
| 42519094 | curl_fuzzer_fnmatch | asan | Heap-buffer-overflow READ 1 | Medium | [cb5accab9ee3](https://github.com/curl/curl/commit/cb5accab9ee3abdee777b59b463b5e0ca05a490a) |
| 42522403 | curl_fuzzer_rtsp | asan | Heap-buffer-overflow READ 1 | Medium | [f5e0f52dd3ba](https://github.com/curl/curl/commit/f5e0f52dd3ba8152c0ec37c2113586ce2e6bcff3) |
| 42527642 | curl_fuzzer_ws | asan | Heap-double-free | High | [b8dabfb1e1ec](https://github.com/curl/curl/commit/b8dabfb1e1ec98b0d5be9369fc9a9c4b44b2c8cf) |
| 42527939 | curl_fuzzer_http | asan | Heap-buffer-overflow READ 1 | Medium | [a1532a33b3eb](https://github.com/curl/curl/commit/a1532a33b3eb6276621996fb69a02c6477a4af12) |
| 42530888 | curl_fuzzer_rtsp | asan | Heap-buffer-overflow READ {*} | Medium | [d52dc4760f6d](https://github.com/curl/curl/commit/d52dc4760f6d9ca1937eefa2093058a952465128) |
| 42532203 | curl_fuzzer | asan | Heap-use-after-free READ 1 | High | [c2d973627bab](https://github.com/curl/curl/commit/c2d973627bab12abc5486a3f37ce40ed16da0641) |
| 42537800 | curl_fuzzer_rtsp | asan | Heap-buffer-overflow READ 1 | Medium | [8c7b3737d29e](https://github.com/curl/curl/commit/8c7b3737d29ed5c0575bf592063de8a51450812d) |
| 42539525 | curl_fuzzer_http | asan | Heap-buffer-overflow WRITE 1 | High | [3c630f9b0af0](https://github.com/curl/curl/commit/3c630f9b0af097663a64e5c875c580aa9808a92b) |
| 42539527 | curl_fuzzer_rtsp | asan | Heap-buffer-overflow WRITE 1 | High | [3c630f9b0af0](https://github.com/curl/curl/commit/3c630f9b0af097663a64e5c875c580aa9808a92b) |
| 42539533 | curl_fuzzer | asan | Heap-buffer-overflow WRITE 1 | High | [3c630f9b0af0](https://github.com/curl/curl/commit/3c630f9b0af097663a64e5c875c580aa9808a92b) |
| 42539540 | curl_fuzzer_rtsp | asan | Heap-buffer-overflow WRITE 1 | High | [3c630f9b0af0](https://github.com/curl/curl/commit/3c630f9b0af097663a64e5c875c580aa9808a92b) |
| 402476456 | curl_fuzzer_http | asan | Heap-buffer-overflow READ {*} | Medium | [3c9a1d3fcf14](https://github.com/curl/curl/commit/3c9a1d3fcf14442a6a71651e3bd49a580abdd8fe) |

## Heap-buffer-overflow fix commits checked (date, size, title)
| ARVO ID | Fix date | Size | Files | Fix title |
|---|---|---|---|---|
| 402476456 | 2025-03-12 | +17/-12 | lib/ftp.c, lib/sendf.c | sendf: client reader line conversion: do not change data->state.infilesize |
| 42527939 | 2023-09-10 | +6/-3 | lib/http_aws_sigv4.c, tests/data/test439 | aws_sigv4: the query canon code miscounted URL encoded input |
| 42537800 | 2018-03-24 | +5/-1 | lib/http.c | http: restore buffer pointer when bad response-line is parsed |
| 42530888 | 2018-03-08 | +7/-2 | lib/transfer.c | readwrite: make sure excess reads don't go beyond buffer end |
| 42539525 (+3 dupes) | 2018-04-25 | +1/-1 | lib/transfer.c | strcpy_url: only %-encode values >= 0x80 |
| 42516706 | 2018-01-13 | +15/-9 | imap.c, pop3.c, smtp.c | smtp/pop3/imap_get_message: decrease the data length too... |
| 42517205, 42518826, 42519094 | 2018-01-13 | +16/-15 | curl_fnmatch.c, unit1307.c | ftp-wildcard: fix matching an empty string with "*[^a]" |
| 42505099 | 2017-11-10 | +56/-7 | curl_fnmatch.c + test | wildcardmatch: fix heap buffer overflow in setcharset |
| 42512028 | 2017-12-22 | +1/-1 | Makefile.am | **build script change — ARVO likely located the WRONG patch** |

## ✅ Chosen bug: ARVO 402476456
- OSS-Fuzz issue: https://issues.oss-fuzz.com/issues/402476456
- Fix: https://github.com/curl/curl/commit/3c9a1d3fcf14442a6a71651e3bd49a580abdd8fe (curl PR #16683, 2025-03-12)
- Harness: `curl_fuzzer_http`, ASan, **Heap-buffer-overflow READ of size 45**
- Crash site: `memcpy` in `cr_buf_read` (lib/sendf.c:1298), reached via `cr_lc_read` → chunked upload → `Curl_http`
- Root cause (per fix): the line-conversion reader (`cr_lc_read`, LF→CRLF) bumped `data->state.infilesize` for every
  converted line end, so the upload size was wrong; and the buffer reader `cr_buf` had no real rewind (used the default),
  so a retried upload read with stale index/size → read past the buffer.
- Fix: remove the `infilesize++`; add `cr_buf_rewind` (reset index to 0); loosen FTP's upload-size check when conversion is on.
- **Root cause ≠ crash site** → a naive patch (bounds check around the memcpy) would hide the crash without fixing the size bug.
