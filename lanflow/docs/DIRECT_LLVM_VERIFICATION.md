# Direct LLVM correctness gates and final comparison contract

The self-hosted direct backend generates SSA/LLVM IR from LanFlow source.
Its target is the language's observable semantics and the native ABI. The
Python-hosted C11 SSA and AST emitters are independent comparison points, not
code templates or intermediate stages required by the LLVM backend.

## Development gate (Linux/WSL, LLVM 20)

From the repository's `lanflow/` directory:

```sh
cmake -DCC=/usr/bin/gcc -DLL_CLANG=/usr/bin/clang-20 -DDIRECT_LLVM=ON \
  -DOUT="$PWD/build/direct" -P bootstrap/selfhost.cmake
python3 bootstrap/check_llvm_pass_pipeline.py --build build/direct \
  --clang clang-20 --opt opt-20 --json /tmp/lf-pass-gate.json
```

The gate compiles three existing, trusted fixtures: signed/unsigned and floating
point scalars, non-escaping vs escaping record snapshots and mutation, and
channel rendezvous/select/cancellation. For each one it:

1. Uses the built self-hosted `lanflow-front <fixture> --emit-llvm` and the
   repository's `verify-ssa`. No C11 fallback is accepted.
2. Runs upstream LLVM's verifier on the raw IR, then the stock target-aware
   `default<O3>` optimizer with `-verify-each`. The LLVM major versions of
   Clang and opt must match.
3. Runs three executable variants: production Clang `-O0`, production Clang
   `-O3`, and independently optimized IR fed to Clang at `-O0`. Each links
   the **same** direct runtime, with FP contraction disabled. Exit status and
   normalized stdout must match an explicit expected result, not just each other.
4. Optionally writes tool versions, target, binary/fixture/IR hashes and per-mode
   outcomes as JSON. IR hashes identify that run; they are not stable golden
   hashes across LLVM versions. Executable linking or launch failures are failures.

The opt lane is a diagnostic, not a recommended second release optimization pass
and not a prediction of actual Clang assembly or speed. Running it does not
certify a release or show that a particular transformation is profitable. These
small fixtures are a smoke test, not exhaustive alias/overflow/concurrency tests.
A failed fixture can be isolated with `--case direct_snapshot` (or the other
fixture's filename stem). Run feature-specific correctness/negative tests for
each new lowering, and the existing direct/selfhost regression suite when
integrating. Invalid accesses, closing/error propagation and concurrent
observers are part of the language contract; a fast path must retain a valid
fallback whenever its preconditions cannot be established.

## Final comparison (not run during individual development stages)

- Freeze one revision, CPU/OS, target, FP rules, allocator/runtime build,
  compiler commands and input hashes. Report direct-LanFlow, C11 SSA, C++ and
  Rust separately; retain unoptimized/older direct or AST controls only when
  labelled. Do not combine Windows and WSL timing rows.
- For the user's original pipeline fixture, keep the existing input generator
  and seed, message count, work per message, capacity, stage topology,
  concurrency and serial reference. Its C11 SSA reference requests
  `emit_c11_ssa_source(..., optimize=2, fuse_stages=False)`. Document any fusion
  used by a candidate; report both equivalent observable semantics and
  controlled topology where meaningful. Match channel semantics or state the
  difference. Compare sums in every run; do not mix end-to-end and in-kernel time.
- On the phase-61 ray fixture use the same scene, BVH mode, samples, precision,
  image size, and worker count. Check complete PPM output against the reference
  before using its timings. Distinguish single and eight workers as well as small
  and HD inputs. Do not project a small single-thread gain to 1080p.
- Record warm-ups, run order, repetitions, distributions (not just best of N),
  wall time, peak RSS where available and any timeout/failure. Keep fresh and
  historical measurements separate. Only infer causality from a controlled
  within-backend change, not from a language-versus-language ratio.
