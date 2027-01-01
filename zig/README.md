# SAM Zig queue guard

The Zig layer validates queue reservations for the merge/scheduling control
plane. It checks corrupt accounting separately from ordinary capacity pressure
and computes remaining capacity without unchecked arithmetic. The SAM
application, adapters and policy engine remain the authority for scheduling.

Compiler: Zig 0.17.1 (stable). Run `zig fmt --check build.zig src/root.zig`,
`zig build test` and `zig build`. Use the C ABI in
`include/ivhs_sam_zig.h`; no shared queue memory is retained by Zig.
