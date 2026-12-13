# curl vulnerabilities: what "latest" actually looks like (checked 2026-12-11)

Source: curl's official list https://curl.se/docs/vuln.json (258 CVEs total; 108 published 2024-01 .. 2026-12-09).

## CWE classes of the 108 curl CVEs since 2024
| Count | Class |
|---|---|
| 86 | not memory safety (credential/auth leaks, TLS/cert validation bypass, connection-reuse mix-ups, cookies/HSTS, loops) |
| **13** | **use-after-free (CWE-416)** — the dominant memory-safety class |
| 2 | buffer over-read (CWE-126) |
| 2 | out-of-bounds read (CWE-125) |
| 1 each | double free, int overflow -> buffer overflow (CVE-2025-0725), uncontrolled recursion, double close, free of non-heap |

→ ~22 of 108 (~20%) are memory-safety; of those, **UAF dominates (13)**; heap overflow/over-read is only ~5.

## ARVO curl heap-buffer-overflows are mostly old
Fix dates of the 9 checked ARVO curl heap-overflow fixes: 2017 ×1, 2018 ×5, 2023 ×2, 2025 ×1 (402476456).
ARVO 402476456 is an OSS-Fuzz finding, **not a CVE**.

## Possibly related recent CVEs (by title only — read before claiming)
- CVE-2026-111954 "upload reader failed redirect UAF" — same subsystem as 402476456 (upload client readers + redirect/resend)
- CVE-2026-87864 "IMAP APPEND plus CRLF conversion command injection" — CRLF conversion again
- CVE-2026-92392 "HTTP/2 upload Use-After-Free"

## Implication for scope
"Heap-buffer-overflow in curl" is a small, mostly historical class. "Heap memory-safety (UAF + overflow) in curl"
matches recent CVEs better, and UAF naturally fits "crash site ≠ root cause" (ASan reports use, free and alloc sites).
