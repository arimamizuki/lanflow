"""Create a local, unsigned self-host subset preview from a verified checkout.

Python and Git are packaging tools only. A recipient uses CMake and Clang.
"""
import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import platform
import subprocess
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXT = ".exe" if os.name == "nt" else ""
SEED = "846116bb21e2ea4ba1dcd76700fa331ebf1b292a56ef42e53f0d43efffeab21c"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT.parent)


def source(revision, *paths):
    data = git("archive", "--format=tar", revision+":lanflow", *paths)
    files = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as archive:
        for item in archive:
            if item.isdir():
                continue
            path = PurePosixPath(item.name)
            if not item.isfile() or path.is_absolute() or ".." in path.parts:
                raise ValueError(item.name)
            files[item.name] = archive.extractfile(item).read()
    return files


def verify(build, files):
    def read(name):
        return (build/name).read_bytes()

    if sha(files["bootstrap/seed.c"].replace(b"\r\n", b"\n")) != SEED:
        raise ValueError("unknown seed")
    if read("stage3"+EXT) != read("lanflow-front"+EXT):
        raise ValueError("front is not stage3")
    if not read("stage2.ll") == read("stage3.ll") == read("reproduced.ll"):
        raise ValueError("compiler has not reached a fixed point")
    if not read("stage1-driver.ll") == read("stage2-driver.ll") == read("stage3-driver.ll"):
        raise ValueError("driver has not reached a fixed point")
    probes = [
        ("lanflow_front.lf", "stage3.ll", "--emit-llvm"),
        ("driver.lf", "stage3-driver.ll", "--emit-llvm", "--locations"),
        ("stdlib/core.lf", "stdlib.ll", "--emit-stdlib"),
        ("stdlib/errors.lf", "errors.ll", "--emit-stdlib"),
        ("verify_ssa.lf", "verify-ssa.ll", "--emit-llvm"),
    ]
    results = {}
    with tempfile.TemporaryDirectory(prefix="lf-package-") as tmp:
        for name, data in files.items():
            target = Path(tmp)/name
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(data)
        for src, ir, *args in probes:
            cmd = [build/("lanflow-front"+EXT), Path(tmp)/"bootstrap"/src, *args]
            p = subprocess.run(cmd, cwd=tmp, capture_output=True, timeout=180)
            if p.returncode or p.stdout != read(ir):
                raise ValueError(f"IR mismatch for {src}: {p.stderr[:256]!r}")
            results[ir] = sha(p.stdout)
            subprocess.run([build/("verify-ssa"+EXT), build/ir], cwd=tmp, check=True, timeout=90)
    return results


def archive_files(path, files):
    with path.open("xb") as raw, gzip.GzipFile(filename="", mode="wb", mtime=0, fileobj=raw) as gz:
        with tarfile.open(fileobj=gz, mode="w", format=tarfile.PAX_FORMAT) as tar:
            for name, data in sorted(files.items()):
                item = tarfile.TarInfo(name)
                item.size = len(data)
                item.mode = 0o755 if name.startswith("bin/") and not name.endswith(".o") else 0o644
                tar.addfile(item, io.BytesIO(data))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build", required=True, type=Path)
    p.add_argument("--revision", required=True, help="full local Git commit of the compiler")
    p.add_argument("--output", required=True, type=Path, help="fresh directory")
    args = p.parse_args()
    build = args.build.resolve(strict=True)
    machine = platform.machine().lower()
    if machine not in ("x86_64","amd64") or platform.system() not in ("Linux","Windows"):
        p.error("only Windows and Linux x86-64 have been tested")
    rev = args.revision
    if len(rev)!=40 or any(c not in "0123456789abcdef" for c in rev):
        p.error("expected a full commit id")
    if git("rev-parse","--verify",rev+"^{commit}").decode().strip()!=rev:
        p.error("not a commit")
    kit = git("rev-parse","HEAD").decode().strip()
    if git("status","--porcelain","--","lanflow/bootstrap","lanflow/examples/log_summary"):
        p.error("package from a clean bootstrap and example tree")
    files = source(rev,"bootstrap")
    evidence = verify(build,files)
    # Keep the compiler sources and the walkthrough provenance separate.
    demo = source(kit,"examples/log_summary","bootstrap/check_workshop.cmake",
                  "bootstrap/verify_preview.cmake","docs/PREVIEW_INSTALL.md")
    files.update({k:v for k,v in demo.items() if k.startswith("examples/")})
    files["check_workshop.cmake"] = demo["bootstrap/check_workshop.cmake"]
    files["verify_preview.cmake"] = demo["bootstrap/verify_preview.cmake"]
    files["README.md"] = demo["docs/PREVIEW_INSTALL.md"]
    for name in ("lanflow-native"+EXT, "lanflow-front"+EXT, "verify-ssa"+EXT, "llvm_runtime.o"):
        files["bin/"+name]=(build/name).read_bytes()
    target = platform.system().lower()+"-x86_64"
    metadata = dict(compiler=rev,kit=kit,platform=target,kind="local unsigned selfhost subset",
                    release_approved=False,license="project redistribution terms unconfirmed",
                    seed_lf_sha256=SEED,ir=evidence,
                    tools={k:subprocess.check_output([k,"--version"],text=True).splitlines()[0]
                           for k in ("clang","cmake")})
    files["manifest.json"]=(json.dumps(metadata, indent=2, sort_keys=True)+"\n").encode()
    files["SHA256SUMS"]="".join(f"{sha(v)}  {k}\n" for k,v in sorted(files.items())).encode()
    out = args.output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    path = out/f"lanflow-{target}-{rev[:12]}-preview.tar.gz"
    archive_files(path,files)
    (out/"SHA256SUMS").write_bytes(f"{sha(path.read_bytes())}  {path.name}\n".encode())
    (out/"manifest.json").write_bytes(files["manifest.json"])
    print(path, sha(path.read_bytes()),len(files),"files")


if __name__ == "__main__":
    main()
