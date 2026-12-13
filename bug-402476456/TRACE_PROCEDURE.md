# Value-origin trace procedure (written BEFORE running it; does not use the known fix)

Goal: from an ASan out-of-bounds report, find where the out-of-bounds length/offset value comes from, using only
the crash report, the source, and a debugger. Output = observed facts (no "this is the bug" conclusions).

Inputs: ASan report, vulnerable source tree, fuzzer binary + PoV.

1. **Crash statement.** Take the first frame inside the project from the ASan stack (skip `__asan_*`).
   Read that source line. Collect the identifiers in it.
2. **Expand locals.** For each local variable in the crash statement, take its definition/assignments in the same
   function (regex on the function body) and add the struct fields / variables they read.
3. **Static write sites.** For each struct field collected (e.g. `->foo`), grep the source files in the stack trace +
   `lib/` for writes to that field (`->foo =`, `->foo +=`, `->foo -=`, `->foo++`, `foo--`, ...).
   Narrowing (added before running, because names like `->buf` are shared by many structs): keep only write sites
   inside functions that declare a variable of the same struct type as the crash statement's base pointer
   (here `struct cr_buf_ctx *`). For plain (non-struct-member) variables, grep the whole name.
4. **Dynamic check.** Run the PoV under GDB with a breakpoint on every write site from step 3 (and on the crash line).
   Record, in order: which write sites execute, the value written, and the caller (`bt 3`).
5. **Follow the value one level up.** For a write `field = <param>`, look at the caller's call expression (from the
   backtrace) to see which expression was passed; if it is a local, take its definition (as in step 2). Repeat
   steps 3–4 once for the new field/variable.
6. **Report.** Facts only: the crashing read's length and the allocation size from ASan; each write site that executed,
   how many times, and with what values; the call chain that passed the value. Include write sites that did NOT execute.

Stop after 2 levels (step 5 once). No knowledge of the fix commit is used; every candidate comes from grep + GDB.
