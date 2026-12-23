# Borrowing dynamic byte input for an explicitly selected pipeline

A synchronous private byte plan may borrow the data pointer and length from a
LanFlow Bytes value. This is not an Array<Int32> adapter, a NUL-terminated
C string, or permission to share an arbitrary mutable input. The accepted
main constructs the input using ordinary checked builtins (for example
program_args, read_file/unwrap, bytes_from_text, and bytes_slice) and keeps
the immutable binding alive across the call. There are no other functions,
foreign callbacks, captured workers, or externally accessible references in
this accepted owner. All aliases admitted by the initializer grammar are
read-only and constructed before invocation. Runtime storage lives at least
until invocation cleanup; the synchronous runner must return only after
all stages finish. A slice can point inside a larger allocation, and its
known length can be zero; it must not be recomputed with strlen.

Exactly one graph invocation passes raw, one copy of the same immutable
Int32 length binding per stage, and one private Atomic<Int32> result cell.
The length must come from bytes_len of the *same* Bytes binding. The cell
starts at zero, cannot be aliased or observed early, and is read after join
by a return or print followed by return 0. The ordinary compiler emits
the accepted owner, including argument checks, platform-specific Unicode
handling, file failures and prints. Stage eligibility, channel semantics,
capacity, and legality of callbacks are separate obligations: accepting
this main alone is not activation of the private plan.

The previously frozen Windows W1–W4 graph is a different case. It reads a
file into text/bytes, parses ten digits at stride eleven for each of n rows,
uses separately supplied counts and mixing rounds, repeats the invocation
between clock reads, and reports two atomic outputs. This restricted proof
does not admit that program. Do not report the experimental byte pipeline
as an end-to-end speedup of those workloads.

`bootstrap/check_input_owner.py` compares the real experimental frontend's
explicit plan with the ordinary native driver's output at O0/O3. It covers
a real file, nonzero slice offset, empty input, missing file, rejected NUL
text, CLI Unicode, early usage return, and post-join prints/exit status.
An ownership or ABI test does not by itself establish a performance gain.
