# Explicit pipeline plans over runtime Bytes

The strict frontend command now has two eligible families. The fixed-count
R6 plan is unchanged. The byte-input family preserves the ordinary direct
LLVM entry point and input/output code but compiles **one proven synchronous
graph call** to a closed-domain byte-stream plan. Neither compilation mode is
selected by ordinary --emit-llvm. No per-input generated source is required.

Example from the source root (on Windows omit -pthread):

    <build>/lanflow-front bootstrap/experimental_byte_plan.lf --emit-pipeline-plan > app.ll
    clang -O3 -pthread app.ll <build>/llvm_runtime.o <build>/plan_runtime.o -o app
    ./app abc

The word stream is the unsigned input bytes, incremented, then multiplied by
three. For abc the source prints **891**. In a source checkout without a
packaged plan_runtime.o, compile bootstrap/experimental/plan_runtime.c in its
place. The same executable accepts a different length at each invocation.
Normal argv access, the CLI guard, optional file read, slice construction and
post-join print/return all still execute through normal LLVM lowering, including
their original errors. No filesystem or argv emulation takes place in the host.

## Scope of the proof

1. Checked main provides a fresh result cell and immutable input descriptor.
   The sole synchronous graph call passes that descriptor and **one exact
   Int32 binding** defined by bytes_len of it at every stage. The result is not
   observable until join; a different extent, earlier observer, mutable alias,
   additional invocation or unknown call disqualifies this proof.
2. As in R6, the whole graph must be an isolated linear chain, with positive
   bounded edges, one sender/receiver per edge. Bounds are now the respective
   exact parameters, not compile-time integers. The source runs 0..extent
   and reads bytes_at(the_same_bytes, induction_variable) exactly once.
   It sends that word directly or binds it as Int32 then computes a total
   scalar expression. Arithmetic on this byte is not arithmetic on its index.
3. recv-only/single-send relays and the accumulator sink have the same total
   word/ownership restrictions as R6; each takes the same extent. Only the
   sink publishes the single private result. Publication to the original cell
   occurs once on host success; no failed or partially run plan is replayed.
4. Each host invocation owns its frames and rings. The extra context fields
   after the four i32 words are a read-only byte pointer and Int32 length.
   Empty input does not dereference the pointer. Source loads exactly one i8,
   zero-extends it, and respects FIFO backpressure and close acknowledgement.
   By induction the index is always in [0,length); when the final send is
   committed no next read is issued. There is no array layout assumption,
   input copy, global input buffer, host callback to user code, or OOB read.

Unsupported examples include data[i+1], data[i*stride], arbitrary parsers,
narrowing a received byte into UInt8, shared observed state, mixed extents
and unknown helpers. The normal bytes_at operation returns -1 out of range;
it is **not** safe to replace a general read with an unchecked load. This is
also why disk-parsing W1–W4 (multiple parameters/results, parameterized helper
loops, stride-based parsing, repeated timed invocations) do not satisfy this
proof. No claims about their speed follow from this capability.

A driver may probe eligibility **before** starting an executable. Its internal
--probe-pipeline-plan flag emits the identical IR on success; for a valid but
unproved program it emits no IR and returns 3. Parse/type/loan errors and CLI
usage errors keep their regular statuses and must not trigger fallback.

Run bootstrap/check_byte_plan.py --compiler <build>/lanflow-front for emitted-
code and linked-program checks, including zero and high-bit bytes, slicing,
filesystem/argv error behavior, proof negatives and a sentinel-preserving OOB
default-path example. Report application performance only from the separate
acceptance measurements.
