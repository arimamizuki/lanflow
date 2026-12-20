"""Static contract reports built from the compiler's resolved calls and borrow facts."""

from dataclasses import asdict, dataclass, field
from pathlib import Path

from .ast import Program, StageDecl
from .compiler import load_file, parse_source
from .errors import LanFlowError, diagnostic_to_dict, render_diagnostic
from .typesys import TypeChecker


@dataclass
class AuditReport:
    file: str
    strict_effects: bool
    contracts: list[dict] = field(default_factory=list)
    py_imports: list[dict] = field(default_factory=list)
    externs: list[dict] = field(default_factory=list)
    memory: dict = field(default_factory=lambda: {
        "total_borrows": 0, "per_function": {}, "violation_count": 0, "memory_safe": False,
    })
    pipelines: list[dict] = field(default_factory=list)
    diagnostics: list[dict] = field(default_factory=list)

    @property
    def verdict(self) -> str:
        if self.diagnostics:
            return "FAIL"
        if self.py_imports or self.externs or any(c["status"] == "IMPLICIT" for c in self.contracts):
            return "WARN"
        return "PASS"

    def to_dict(self) -> dict:
        return {**asdict(self), "verdict": self.verdict, "error_count": len(self.diagnostics)}

    def render_text(self) -> str:
        lines = [f"LanFlow contract audit | {self.file}",
                 f"Strict effects: {self.strict_effects}", "", "Contracts"]
        rows = [("Line", "Kind", "Name", "Declared", "Inferred", "Status")]
        for c in self.contracts:
            declared = c["declared_effects"]
            rows.append((str(c["line"]), c["kind"], c["name"],
                         "-" if declared is None else "{" + ", ".join(declared) + "}",
                         ", ".join(c["inferred_effects"]) or "-", c["status"]))
        widths = [max(map(len, col)) for col in zip(*rows)]
        lines.extend("  ".join(v.ljust(w) for v, w in zip(row, widths)).rstrip() for row in rows)
        lines.append(f"\nFFI boundaries: {len(self.py_imports) + len(self.externs)}")
        for item in self.py_imports:
            lines.append("  {line}: py_import {module} as {alias}".format(**item))
        for item in self.externs:
            lines.append("  {line}: extern {abi} {name}".format(**item))
        lines.append("\nOwnership: {total_borrows} borrows, {violation_count} violations, "
                     "memory_safe={memory_safe}".format(**self.memory))
        lines.extend(f"  {name}: {count}" for name, count in self.memory["per_function"].items())
        lines.append(f"\nPipelines: {len(self.pipelines)}")
        for p in self.pipelines:
            lines.append("  {name}: {edge_count} edges, feedback={feedback_edges}, "
                         "capacity={min_capacity}..{max_capacity}, bounded={all_bounded}".format(**p))
            lines.append("    stages: " + ", ".join(p["stages"]))
        lines.extend("\n" + render_diagnostic(d) for d in self.diagnostics)
        lines.append(f"\nVerdict: {self.verdict} ({len(self.diagnostics)} errors)")
        return "\n".join(lines)


def _analyze(program: Program, report: AuditReport, source: str,
             origins: dict[int, tuple[str, str]] | None = None) -> AuditReport:
    checker = TypeChecker(program, strict_effects=report.strict_effects)
    errors = checker.collect_errors()
    for error in errors:
        filename, text = (origins or {}).get(id(error.span), (report.file, source))
        report.diagnostics.append(diagnostic_to_dict(error, text, filename))
    for name, node in checker.declarations:
        if isinstance(node, StageDecl):
            kind = "stage"
        elif "." in name:
            kind = "method"
        else:
            kind = "async fn" if node.is_async else "fn"
        declared = node.effects if node.effects_declared or node.effects else None
        inferred = sorted(checker.inferred_effects[id(node)])
        if id(node) in checker.effect_violations:
            status = "VIOLATION"
        elif not inferred:
            status = "PURE"
        elif declared is None and not report.strict_effects:
            status = "IMPLICIT"
        else:
            status = "OK"
        report.contracts.append(dict(name=name, kind=kind, line=node.span.line,
                                     declared_effects=declared, inferred_effects=inferred, status=status))
    report.py_imports = [dict(module=d.module, alias=d.alias, line=d.span.line) for d in program.py_imports]
    report.externs = [dict(name=d.name, abi=d.abi, line=d.span.line) for d in program.externs]
    facts = checker.borrow_facts
    counts = {name: len(records) for name, records in facts.function_borrows.items()}
    report.memory = dict(total_borrows=sum(counts.values()), per_function=counts,
                         violation_count=len(facts.violations),
                         memory_safe=not any(e.category in {"borrow", "escape", "ownership"} for e in errors))
    for pipeline in program.pipelines:
        names = list(dict.fromkeys(n for a, b, _ in pipeline.edges for n in (a, b)))
        sizes = [checker.stages[n].capacity for n in names if n in checker.stages]
        feedback = sum(flag for _, _, flag in pipeline.edges)
        report.pipelines.append(dict(
            name=pipeline.name, stages=names, edge_count=len(pipeline.edges),
            feedback_edges=feedback, has_feedback=bool(feedback),
            min_capacity=min(sizes, default=None), max_capacity=max(sizes, default=None),
            all_bounded=bool(sizes) and len(sizes) == len(names) and min(sizes) > 0,
        ))
    return report


def audit_source(source: str, *, strict_effects: bool = False, filename: str = "<input>") -> AuditReport:
    report = AuditReport(filename, strict_effects)
    try:
        program = parse_source(source)
    except LanFlowError as error:
        report.diagnostics.append(diagnostic_to_dict(error, source, filename))
        return report
    return _analyze(program, report, source)


def audit_file(path: str | Path, *, strict_effects: bool = False) -> AuditReport:
    report = AuditReport(str(path), strict_effects)
    origins: dict[int, tuple[str, str]] = {}
    try:
        program = load_file(path, origins=origins)
    except LanFlowError as error:
        filename = error.file or str(path)
        source = Path(filename).read_text(encoding="utf-8") if error.span else None
        report.diagnostics.append(diagnostic_to_dict(error, source, filename))
        return report
    return _analyze(program, report, "", origins)
