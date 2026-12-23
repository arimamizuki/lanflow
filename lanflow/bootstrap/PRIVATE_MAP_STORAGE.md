# Direct runtime: owned output slots and certified private map storage

`lf_map_read_into(const BV *map, const BV *key, BV *out)` implements the same
lookup as `lf_at` but snapshots the returned BV into a caller-owned writable,
aligned slot. It never retains any of the three addresses. `out` may alias
either input (the read is completed before the write), but must not point
inside the hash table; no supported LanFlow API exposes such a pointer. Keys,
map aliases, and value payloads keep their original lifetimes. A missing key
still terminates with the original diagnostic. Legacy boxed callers work
unchanged. Only a lowering that proves its scratch slot does not escape may
reuse that slot.

`lf_private_map()` is an **opt-in internal ABI**, not a new general garbage
collector or a default annotation for an unknown map. A lowering must prove
this descriptor never permits concurrent unsynchronized mutation or observation
while growing. A simple sufficient certificate is a fresh local map which never
escapes through a return, aggregate, channel, closure, call or FFI, and all of
whose accesses are enumerated. Do not infer privacy merely from its type, a
single observed thread, or the absence of a direct closure capture. Without
proof keep `lf_map()`. The standalone C bootstrap and the BV/BD layout are
unchanged; no public language type exposes hash slots.

Uncertified maps use the old invocation arena unchanged. For a certified map,
capacities below 2048 slots also use the arena. At and above 2048 slots a
separate zeroed backing allocation is built, existing entries rehashed, and
the new dictionary published. Only a previous independent allocation recorded
by this exact map's owner is freed. Its previous arena entries are never
individually freed. Rehash copies BVs, not their transitive payloads. Indexed
loans save the map and key rather than an address into a table; shallow copies
remain valid. Different threads can construct different private maps. Invocation
cleanup at the original quiescent boundary frees remaining independent
tables, then the original arena. Ownership registry nodes persist until this
cleanup; creating unbounded many private maps without ending an invocation
is **not** bounded-memory and not a claim of this optimization.

To run the contract test: compile bootstrap/check_private_map_runtime.c with
Clang at O0 and O3 (plus -pthread on Linux, -lws2_32 on Windows). Run once
normally, and once with `missing` (expected exit 70). Test-only counters
record cumulative requested BV bytes in the ordinary arena and cumulative
allocations/retirements/current/peak allocation capacity of large tables of
one private map. They measure neither total process live bytes nor RSS. No
counter is compiled into the production hot lookup path.



Runtime inventory contract: the ordinary compiler-to-host map lookup is the
exported `void(ptr, ptr, ptr) @lf_map_read_into` (LLVM return/argument types);
the audit checks matching declaration and definition and an observed caller in
the built kit's IR. The distinct runtime-only C constructor `lf_private_map`
must be exported with definition `ptr()`, without a declaration or call in
the default compiler IR suite. This single symbol is not a blanket waiver for
undeclared exports. A future default compiler adoption must explicitly update
the inventory and justify its ownership proof.
