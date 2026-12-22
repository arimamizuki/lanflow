# Native direct LLVM: optional link-time optimization

Normally `lanflow-native` sends the app IR to Clang at the user's requested
optimization level and links a precompiled, host-specific `llvm_runtime.o`.
The app optimizer cannot inspect the bodies in that object. Full LTO makes
the runtime and linked LanFlow standard library visible to the link optimizer.
It adds no target-specific ISA requirement, floating-point flags or new LLVM
attributes. This is a capability, not a claim of improved benchmark results.

From `lanflow/`, on a host with a matching Clang and LTO-capable linker:

```sh
cmake -DCC=clang -DLL_CLANG=clang -DDIRECT_LLVM=ON -DLTO_RUNTIME=ON -DOUT=build/selfhost -P bootstrap/selfhost.cmake
build/selfhost/lanflow-native bootstrap/direct_snapshot.lf run --opt 3 --lto
python bootstrap/check_native_lto.py --build build/selfhost --clang clang
```

Use `.exe` on Windows if needed. The normal compiler/verifier and checks stay
in place. `-DLTO_RUNTIME=ON` produces two additional files alongside the
object: `llvm_runtime.bc` and `runtime-lto-toolchain.txt`. Keep them together
when copying the tool directory (the minimal preview package does not include
them). No bitcode is needed for ordinary builds. The native driver accepts
`--lto` only for build/run/test at levels 2/3, including `--release`. Without
it even an O3 build uses the old object-based path. `--lto` does not override
an explicit O0/O1; `--release` retains its existing meaning of selecting O3.

LTO checks the selected Clang's exact `-dumpmachine` and `-dumpversion`
against the runtime producer. The unqualified app IR still receives the host
triple/layout from Clang; the runtime bitcode already contains both. This is
not a cross-compiler feature. The driver requests `-flto=full` using Clang's
configured linker. GNU linkers need a working matching LLVM plugin; LLVM-MinGW
uses its LTO-enabled linker. Missing sidecars, incompatible tools, or link
errors fail visibly, rather than silently using a different optimization mode.
Omit `--lto` to use the default object path. The switch excludes a custom
`--runtime` and the build cache (the cache does not fingerprint the external
LTO linker/plugin). External C sources can participate in LTO; external native
objects still link but their internals cannot be optimized by LTO.
