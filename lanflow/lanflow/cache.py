from __future__ import annotations

import hashlib
import json
import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from .lexer import Lexer
from .parser import Parser


@dataclass(frozen=True)
class CacheStats:
    """Lookup metrics and storage totals for an ``IncrementalCache``."""

    hits: int
    misses: int
    entries: int
    total_bytes: int


def _collect_source_fingerprint(entry_file: Path) -> str:
    """Hash ``entry_file`` plus all recursively discovered local/package ``import`` files."""
    from .compiler import _discover_package_paths, _resolve_import_path

    digest = hashlib.sha256()
    visited: set[Path] = set()
    search_paths = _discover_package_paths(entry_file.resolve())

    def walk(path: Path) -> None:
        resolved = path.resolve()
        if resolved in visited:
            return
        visited.add(resolved)
        digest.update(resolved.name.encode("utf-8"))
        digest.update(b"\x00")
        if not resolved.is_file():
            digest.update(b"<missing>")
            return
        text = resolved.read_text(encoding="utf-8")
        digest.update(text.encode("utf-8"))
        digest.update(b"\x00")
        try:
            prog = Parser(Lexer(text).tokenize()).parse()
        except Exception:
            return
        for imp in prog.imports:
            mod_name = getattr(imp, "module", str(imp))
            cand = _resolve_import_path(resolved, mod_name, search_paths)
            if cand.is_file():
                walk(cand)

    walk(entry_file)
    return digest.hexdigest()


class IncrementalCache:
    """Content-addressed disk cache for C11/LLVM/IR artifacts and native binaries."""

    VERSION = "phase43-semantics-v2-" + os.name

    def __init__(self, cache_dir: str | Path | None = None):
        self.root = Path(cache_dir).resolve() if cache_dir is not None else (Path.cwd() / ".lanflow-cache")
        self.root.mkdir(parents=True, exist_ok=True)
        self.index_path = self.root / "index.json"
        self.hits = 0
        self.misses = 0

    def _load_index(self) -> dict[str, dict]:
        if not self.index_path.is_file():
            return {}
        try:
            return json.loads(self.index_path.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def _save_index(self, data: dict[str, dict]) -> None:
        tmp = self.index_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.index_path)

    def make_key(
        self,
        *,
        source: str | None = None,
        entry_file: str | Path | None = None,
        backend: str = "c11",
        opt_level: int = 2,
        target: str = "native",
        extra_files: list[str | Path] | None = None,
        link_libs: list[str] | None = None,
        debug_info: bool = False,
        source_name: str | None = None,
    ) -> str:
        """Compute deterministic SHA-256 build key across inputs and flags."""
        digest = hashlib.sha256()
        digest.update(self.VERSION.encode("utf-8"))
        digest.update(f"|{backend}|O{opt_level}|{target}|".encode("utf-8"))
        digest.update(json.dumps(
            {"link_libs": link_libs or [], "debug_info": debug_info, "source_name": source_name},
            ensure_ascii=False, sort_keys=True,
        ).encode("utf-8"))
        if entry_file is not None:
            digest.update(_collect_source_fingerprint(Path(entry_file)).encode("utf-8"))
        elif source is not None:
            digest.update(hashlib.sha256(source.encode("utf-8")).hexdigest().encode("utf-8"))
        for extra in extra_files or []:
            ep = Path(extra)
            digest.update(ep.name.encode("utf-8"))
            if ep.is_file():
                digest.update(ep.read_bytes())
        return digest.hexdigest()

    def get_text(self, key: str, suffix: str) -> str | None:
        item = self.root / f"{key}{suffix}"
        if item.is_file():
            self.hits += 1
            return item.read_text(encoding="utf-8")
        self.misses += 1
        return None

    def put_text(self, key: str, suffix: str, content: str) -> Path:
        item = self.root / f"{key}{suffix}"
        item.write_text(content, encoding="utf-8")
        index = self._load_index()
        index[f"{key}{suffix}"] = {"bytes": item.stat().st_size}
        self._save_index(index)
        return item

    def get_binary(self, key: str, output_path: str | Path, suffix: str = ".exe") -> Path | None:
        cached = self.root / f"{key}{suffix}"
        if not cached.is_file():
            self.misses += 1
            return None
        dest = Path(output_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(cached, dest)
        self.hits += 1
        return dest

    def put_binary(self, key: str, built_path: str | Path, suffix: str = ".exe") -> Path:
        src = Path(built_path)
        cached = self.root / f"{key}{suffix}"
        shutil.copy2(src, cached)
        index = self._load_index()
        index[f"{key}{suffix}"] = {"bytes": cached.stat().st_size}
        self._save_index(index)
        return cached

    def clear(self) -> int:
        removed = 0
        for p in list(self.root.iterdir()):
            if p.is_file():
                p.unlink()
                removed += 1
        return removed

    def stats(self) -> CacheStats:
        files = [p for p in self.root.iterdir() if p.is_file() and p != self.index_path]
        return CacheStats(
            hits=self.hits,
            misses=self.misses,
            entries=len(files),
            total_bytes=sum(p.stat().st_size for p in files),
        )
