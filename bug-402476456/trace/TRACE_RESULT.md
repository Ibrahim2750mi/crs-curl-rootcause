# Value-origin trace result (procedure: ../TRACE_PROCEDURE.md) — 2026-12-11
Method: trace points (fprintf + __sanitizer_print_stack_trace) at every static write site, in a throwaway container
build (GDB 9 could not read the DWARF5 binary). Raw logs: level1.out, level2.out. Instrumenters: instrument.py, instrument2.py.
Level 1 (fields of crash stmt): 6 write sites; set_buf ran 2x on the same 44-byte buffer with blen 43 then 45; resume_from never ran.
Level 2 (postsize = data->state.infilesize): 14 write sites; executed: transfer.c:588 (-1), transfer.c:590 (43),
sendf.c:1036 infilesize++ in cr_lc_read (44, 45). The other 11 did not execute.
The fix commit was not consulted; candidate sites came only from grep + runtime trace.
