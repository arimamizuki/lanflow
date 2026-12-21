from dataclasses import dataclass, field
from typing import Any

from .token import Span


@dataclass
class Node:
    span: Span


@dataclass
class Program(Node):
    functions: list["FunctionDecl"]
    records: list["RecordDecl"] = field(default_factory=list)
    enums: list["EnumDecl"] = field(default_factory=list)
    module_name: str | None = None
    imports: list["ImportDecl"] = field(default_factory=list)
    type_aliases: list["TypeAliasDecl"] = field(default_factory=list)
    interfaces: list["InterfaceDecl"] = field(default_factory=list)
    impls: list["ImplDecl"] = field(default_factory=list)
    stages: list["StageDecl"] = field(default_factory=list)
    pipelines: list["PipelineDecl"] = field(default_factory=list)
    externs: list["ExternDecl"] = field(default_factory=list)
    py_imports: list["PyImportDecl"] = field(default_factory=list)


@dataclass
class ExternDecl(Node):
    """Foreign function signature, written as ``extern "C" fn name(params) -> T``."""
    name: str
    params: list["Parameter"]
    return_type: "TypeName"
    abi: str = "C"
    effects: list[str] = field(default_factory=lambda: ["ffi"])
    type_params: list[str] = field(default_factory=list)
    constraints: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class ImportDecl(Node):
    module: str
    alias: str | None = None

@dataclass
class PyImportDecl(Node):
    module: str
    alias: str


@dataclass
class TypeAliasDecl(Node):
    name: str
    target: "TypeName"


@dataclass
class InterfaceMethod(Node):
    name: str
    params: list["Parameter"]
    return_type: "TypeName"
    is_async: bool = False


@dataclass
class InterfaceDecl(Node):
    name: str
    methods: list[InterfaceMethod]


@dataclass
class ImplDecl(Node):
    interface_name: str | None
    target_type: "TypeName"
    methods: list["FunctionDecl"]


@dataclass
class StageDecl(Node):
    name: str
    params: list["Parameter"]
    capacity: int
    effects: list[str]
    body: "Block"
    effects_declared: bool = False


@dataclass
class PipelineDecl(Node):
    name: str
    edges: list[tuple[str, str, bool]]


@dataclass
class RecordField(Node):
    name: str
    type_name: "TypeName"


@dataclass
class RecordDecl(Node):
    name: str
    fields: list[RecordField]
    type_params: list[str] = field(default_factory=list)


@dataclass
class EnumVariant(Node):
    name: str
    payload_types: list["TypeName"] = field(default_factory=list)


@dataclass
class EnumDecl(Node):
    name: str
    variants: list[EnumVariant]
    type_params: list[str] = field(default_factory=list)


@dataclass
class TypeName(Node):
    name: str
    args: list["TypeName"] = field(default_factory=list)


@dataclass
class Parameter(Node):
    name: str
    type_name: TypeName | None


@dataclass
class FunctionDecl(Node):
    name: str
    params: list[Parameter]
    return_type: TypeName
    body: "Block"
    type_params: list[str] = field(default_factory=list)
    effects: list[str] = field(default_factory=list)
    constraints: list[tuple[str, str]] = field(default_factory=list)
    is_async: bool = False
    effects_declared: bool = False


@dataclass
class Block(Node):
    statements: list["Stmt"]


class Stmt(Node):
    pass


@dataclass
class LetStmt(Stmt):
    name: str
    type_name: TypeName | None
    initializer: "Expr"
    mutable: bool


@dataclass
class AssignStmt(Stmt):
    name: str
    value: "Expr"


@dataclass
class DerefAssignStmt(Stmt):
    target: "Expr"
    value: "Expr"


@dataclass
class FieldAssignStmt(Stmt):
    target: "FieldExpr"
    value: "Expr"


@dataclass
class IndexAssignStmt(Stmt):
    target: "IndexExpr"
    value: "Expr"


@dataclass
class MatchStmt(Stmt):
    subject: "Expr"
    arms: list[tuple[str, str, "Block"]]
    arm_bindings: list[list[str]] = field(default_factory=list)


@dataclass
class SelectCase(Node):
    binding: str | None
    operation: "Expr"
    body: "Block"


@dataclass
class SelectStmt(Stmt):
    cases: list[SelectCase]
    default_block: "Block | None"


@dataclass
class TryCatchStmt(Stmt):
    try_block: "Block"
    error_name: str
    catch_block: "Block"


@dataclass
class DeferStmt(Stmt):
    body: "Block"


@dataclass
class ExprStmt(Stmt):
    expression: "Expr"


@dataclass
class ReturnStmt(Stmt):
    value: "Expr | None"


@dataclass
class IfStmt(Stmt):
    condition: "Expr"
    then_block: Block
    else_block: Block | None


@dataclass
class WhileStmt(Stmt):
    condition: "Expr"
    body: Block


@dataclass
class DoWhileStmt(Stmt):
    body: Block
    condition: "Expr"


@dataclass
class ForStmt(Stmt):
    name: str
    iterable: "Expr"
    body: Block
    parallel_owned: tuple[str, ...] = ()


@dataclass
class SpawnStmt(Stmt):
    body: Block


@dataclass
class BreakStmt(Stmt):
    pass


@dataclass
class ContinueStmt(Stmt):
    pass


class Expr(Node):
    inferred_type: Any = None


@dataclass
class IntLiteral(Expr):
    value: int


@dataclass
class FloatLiteral(Expr):
    value: float


@dataclass
class StringLiteral(Expr):
    value: str


@dataclass
class CharLiteral(Expr):
    value: str


@dataclass
class BoolLiteral(Expr):
    value: bool


@dataclass
class NameExpr(Expr):
    name: str


@dataclass
class ArrayLiteral(Expr):
    elements: list[Expr]


@dataclass
class TupleLiteral(Expr):
    elements: list[Expr]


@dataclass
class MapLiteral(Expr):
    entries: list[tuple[Expr, Expr]]


@dataclass
class RangeExpr(Expr):
    start: Expr
    end: Expr


@dataclass
class UnaryExpr(Expr):
    operator: str
    operand: Expr


@dataclass
class BinaryExpr(Expr):
    left: Expr
    operator: str
    right: Expr


@dataclass
class CallExpr(Expr):
    callee: Expr
    arguments: list[Expr]


@dataclass
class IndexExpr(Expr):
    collection: Expr
    index: Expr


@dataclass
class RecordLiteral(Expr):
    record_name: str
    fields: list[tuple[str, Expr]]


@dataclass
class FieldExpr(Expr):
    target: Expr
    field_name: str


@dataclass
class BorrowExpr(Expr):
    operand: Expr
    mutable: bool = False


@dataclass
class DerefExpr(Expr):
    operand: Expr


@dataclass
class LambdaExpr(Expr):
    params: list[Parameter]
    return_type: TypeName | None
    body: Block
    resolved_param_types: list[TypeName] | None = None


@dataclass
class CastExpr(Expr):
    operand: Expr
    target_type: TypeName
    checked: bool = False


@dataclass
class AsyncExpr(Expr):
    body: Block


@dataclass
class AwaitExpr(Expr):
    operand: Expr


@dataclass
class TryExpr(Expr):
    """Result propagation expression, written as ``expr?``."""
    operand: Expr


@dataclass
class ComptimeExpr(Expr):
    """Compile-time evaluated expression, written as ``comptime expr``."""
    operand: Expr


@dataclass
class IfExpr(Expr):
    condition: Expr
    then_expr: Expr
    else_expr: Expr


@dataclass
class MatchExpr(Expr):
    subject: Expr
    arms: list[tuple[str, str, Expr]]
    arm_bindings: list[list[str]] = field(default_factory=list)


def block_falls_through(block: Block) -> bool:
    """Can control reach the next statement outside this block?

    Break and continue have their own edges to the enclosing loop. Nested
    loops handle their own exits and do not terminate this block.
    """
    for stmt in block.statements:
        if isinstance(stmt, (ReturnStmt, BreakStmt, ContinueStmt)):
            return False
        if isinstance(stmt, IfStmt) and stmt.else_block:
            if not (block_falls_through(stmt.then_block) or block_falls_through(stmt.else_block)):
                return False
        if isinstance(stmt, TryCatchStmt):
            if not (block_falls_through(stmt.try_block) or block_falls_through(stmt.catch_block)):
                return False
        if isinstance(stmt, MatchStmt) and stmt.arms:
            if not any(block_falls_through(body) for _, _, body in stmt.arms):
                return False
        if isinstance(stmt, SelectStmt) and stmt.cases:
            if any(block_falls_through(case.body) for case in stmt.cases):
                continue
            if not stmt.default_block or not block_falls_through(stmt.default_block):
                return False
    return True
