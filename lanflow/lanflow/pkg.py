from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

try:
    import tomllib  # type: ignore[attr-defined]
except ModuleNotFoundError:  # pragma: no cover - Python 3.11+ provides tomllib
    tomllib = None

from .errors import LanFlowError


@dataclass(frozen=True)
class DependencySpec:
    """Declared dependency entry inside ``lanflow.toml``."""

    name: str
    version: str = "*"
    path: str | None = None


@dataclass
class PackageManifest:
    """Parsed metadata from a ``lanflow.toml`` package manifest."""

    name: str
    version: str
    entry: str
    root: Path
    edition: str = "2026"
    dependencies: list[DependencySpec] = field(default_factory=list)

    @property
    def entry_path(self) -> Path:
        return (self.root / self.entry).resolve()

    @classmethod
    def from_file(cls, manifest_path: str | Path) -> "PackageManifest":
        path = Path(manifest_path).resolve()
        if not path.is_file():
            raise LanFlowError(f"manifest not found: {path}")
        raw_text = path.read_text(encoding="utf-8")
        data = _parse_toml(raw_text, path)
        pkg = data.get("package")
        if not isinstance(pkg, dict) or not isinstance(pkg.get("name"), str) or not pkg["name"].strip():
            raise LanFlowError(f"{path}: [package].name is required")
        name = pkg["name"].strip()
        version = str(pkg.get("version", "0.1.0")).strip() or "0.1.0"
        entry = str(pkg.get("entry", "src/main.lf")).strip() or "src/main.lf"
        edition = str(pkg.get("edition", "2026")).strip() or "2026"

        deps: list[DependencySpec] = []
        raw_deps = data.get("dependencies", {})
        if not isinstance(raw_deps, dict):
            raise LanFlowError(f"{path}: [dependencies] must be a table")
        for dep_name, spec in raw_deps.items():
            if isinstance(spec, str):
                deps.append(DependencySpec(dep_name, version=spec))
            elif isinstance(spec, dict):
                deps.append(
                    DependencySpec(
                        dep_name,
                        version=str(spec.get("version", "*")),
                        path=str(spec["path"]) if "path" in spec else None,
                    )
                )
            else:
                raise LanFlowError(f"{path}: invalid dependency specification for {dep_name}")
        return cls(name=name, version=version, entry=entry, root=path.parent, edition=edition, dependencies=deps)


def _parse_toml(text: str, source_path: Path) -> dict:
    if tomllib is not None:
        try:
            return tomllib.loads(text)
        except Exception as exc:
            raise LanFlowError(f"{source_path}: invalid TOML manifest: {exc}") from exc
    raise LanFlowError("Python tomllib is required to parse lanflow.toml")


def _hash_package_tree(root: Path) -> str:
    digest = hashlib.sha256()
    files = sorted(p for p in root.rglob("*.lf") if p.is_file())
    manifest = root / "lanflow.toml"
    if manifest.is_file():
        files = [manifest, *files]
    for f in files:
        rel = f.relative_to(root).as_posix()
        digest.update(rel.encode("utf-8"))
        digest.update(b"\x00")
        digest.update(f.read_bytes())
        digest.update(b"\x00")
    return digest.hexdigest()


def _version_matches(actual: str, constraint: str) -> bool:
    c = constraint.strip()
    if not c or c == "*":
        return True
    if c.startswith("^"):
        req = _parse_semver(c[1:])
        act = _parse_semver(actual)
        if req is None or act is None:
            return actual == c[1:]
        return act[0] == req[0] and act >= req
    if c.startswith(">="):
        req = _parse_semver(c[2:])
        act = _parse_semver(actual)
        return req is not None and act is not None and act >= req
    return actual == c


def _parse_semver(ver: str) -> tuple[int, int, int] | None:
    m = re.fullmatch(r"\s*(\d+)\.(\d+)\.(\d+)\s*", ver)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


@dataclass(frozen=True)
class ResolvedPackage:
    """Resolved package node with content fingerprint and direct dependencies."""

    manifest: PackageManifest
    sha256: str
    dependencies: tuple[str, ...]


class PackageGraph:
    """Dependency graph resolver, cycle detector, and deterministic lockfile generator."""

    def __init__(self, root_name: str, nodes: dict[str, ResolvedPackage]):
        self.root_name = root_name
        self.nodes = nodes

    @classmethod
    def from_dir(cls, project_dir: str | Path, search_dirs: list[str | Path] | None = None) -> "PackageGraph":
        root_dir = Path(project_dir).resolve()
        root_manifest = PackageManifest.from_file(root_dir / "lanflow.toml")
        extra_roots = [Path(p).resolve() for p in (search_dirs or [])]
        nodes: dict[str, ResolvedPackage] = {}
        visiting: list[str] = []

        def resolve(manifest: PackageManifest) -> None:
            pkg_name = manifest.name
            if pkg_name in visiting:
                cycle = " -> ".join([*visiting[visiting.index(pkg_name):], pkg_name])
                raise LanFlowError(f"cyclic package dependency: {cycle}")
            if pkg_name in nodes:
                return
            visiting.append(pkg_name)
            dep_names: list[str] = []
            try:
                for dep in manifest.dependencies:
                    dep_manifest = _locate_dependency(manifest.root, dep, extra_roots)
                    if not _version_matches(dep_manifest.version, dep.version):
                        raise LanFlowError(
                            f"dependency {dep.name} requires version {dep.version}, found {dep_manifest.version}"
                        )
                    dep_names.append(dep_manifest.name)
                    resolve(dep_manifest)
            finally:
                visiting.pop()
            nodes[pkg_name] = ResolvedPackage(
                manifest=manifest,
                sha256=_hash_package_tree(manifest.root),
                dependencies=tuple(dep_names),
            )

        resolve(root_manifest)
        return cls(root_manifest.name, nodes)

    def build_order(self) -> list[ResolvedPackage]:
        """Return packages in topological dependency-first build order."""
        order: list[ResolvedPackage] = []
        visited: set[str] = set()

        def visit(name: str) -> None:
            if name in visited:
                return
            visited.add(name)
            node = self.nodes[name]
            for dep in node.dependencies:
                visit(dep)
            order.append(node)

        visit(self.root_name)
        return order

    def module_search_paths(self) -> list[Path]:
        """Collect source/entry directories from all resolved packages."""
        seen: list[Path] = []
        for pkg in self.build_order():
            for candidate in (pkg.manifest.entry_path.parent, pkg.manifest.root):
                if candidate not in seen and candidate.is_dir():
                    seen.append(candidate)
        return seen

    def to_lock_dict(self) -> dict:
        return {
            "lock_version": 1,
            "root": self.root_name,
            "packages": [
                {
                    "name": pkg.manifest.name,
                    "version": pkg.manifest.version,
                    "entry": pkg.manifest.entry,
                    "path": pkg.manifest.root.as_posix(),
                    "sha256": pkg.sha256,
                    "dependencies": list(pkg.dependencies),
                }
                for pkg in self.build_order()
            ],
        }

    def write_lockfile(self, lock_path: str | Path | None = None) -> Path:
        root_pkg = self.nodes[self.root_name]
        out = Path(lock_path) if lock_path is not None else (root_pkg.manifest.root / "lanflow.lock")
        out.write_text(json.dumps(self.to_lock_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return out

    def verify_lockfile(self, lock_path: str | Path | None = None) -> bool:
        root_pkg = self.nodes[self.root_name]
        target = Path(lock_path) if lock_path is not None else (root_pkg.manifest.root / "lanflow.lock")
        if not target.is_file():
            return False
        data = json.loads(target.read_text(encoding="utf-8"))
        recorded = {item["name"]: item for item in data.get("packages", [])}
        for pkg in self.build_order():
            rec = recorded.get(pkg.manifest.name)
            if not rec or rec.get("sha256") != pkg.sha256 or rec.get("version") != pkg.manifest.version:
                return False
        return True


def _locate_dependency(parent_root: Path, dep: DependencySpec, extra_roots: list[Path]) -> PackageManifest:
    candidates: list[Path] = []
    if dep.path:
        candidates.append((parent_root / dep.path).resolve())
    else:
        for base in [parent_root / "packages", parent_root.parent, *extra_roots]:
            candidates.append((base / dep.name).resolve())
    for cand in candidates:
        mfile = cand / "lanflow.toml"
        if mfile.is_file():
            return PackageManifest.from_file(mfile)
    raise LanFlowError(f"cannot resolve dependency '{dep.name}' from {parent_root}")


def init_package(target_dir: str | Path, name: str | None = None) -> Path:
    """Scaffold a starter LanFlow package containing ``lanflow.toml`` and ``src/main.lf``."""
    root = Path(target_dir).resolve()
    pkg_name = name or root.name or "app"
    (root / "src").mkdir(parents=True, exist_ok=True)
    manifest = root / "lanflow.toml"
    if not manifest.exists():
        manifest.write_text(
            f'[package]\nname = "{pkg_name}"\nversion = "0.1.0"\nentry = "src/main.lf"\n\n[dependencies]\n',
            encoding="utf-8",
        )
    main_lf = root / "src" / "main.lf"
    if not main_lf.exists():
        main_lf.write_text(
            f"module {pkg_name}\n\nfn main() -> Int32 {{\n    return 0\n}}\n",
            encoding="utf-8",
        )
    return root
