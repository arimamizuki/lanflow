from .ast import (
    ArrayLiteral, AssignStmt, BinaryExpr, Block, BoolLiteral, BreakStmt, CallExpr,
    CharLiteral, FieldAssignStmt, FieldExpr, FloatLiteral, IndexExpr, SelectCase, SelectStmt,
    BorrowExpr, DerefExpr, DerefAssignStmt,
    ContinueStmt, DoWhileStmt, EnumDecl, EnumVariant, Expr, ExprStmt, ForStmt, FunctionDecl,
    AsyncExpr, AwaitExpr, CastExpr, DeferStmt, IfExpr, IfStmt, ImplDecl, ImportDecl, IndexAssignStmt, IndexExpr, IntLiteral, InterfaceDecl, InterfaceMethod, LambdaExpr, LetStmt, MatchExpr, MatchStmt, NameExpr, Parameter, PipelineDecl, Program, RecordDecl, RecordField, RecordLiteral, StageDecl,
    MapLiteral, RangeExpr, ReturnStmt, SpawnStmt, StringLiteral, TryCatchStmt, TryExpr, TupleLiteral, TypeAliasDecl, TypeName, UnaryExpr, WhileStmt,
    ComptimeExpr, ExternDecl, PyImportDecl,
)
from .errors import LanFlowError
from .token import Span, Token, TokenKind


class Parser:
    _builtin_name_tokens = {
        TokenKind.CHANNEL,
        TokenKind.SEND,
        TokenKind.RECV,
        TokenKind.SELECT,
    }

    _precedence = {
        TokenKind.OR: 1,
        TokenKind.AND: 2,
        TokenKind.EQ: 3,
        TokenKind.NE: 3,
        TokenKind.LT: 4,
        TokenKind.LE: 4,
        TokenKind.GT: 4,
        TokenKind.GE: 4,
        TokenKind.RANGE: 4,
        TokenKind.BITOR: 5,
        TokenKind.XOR: 6,
        TokenKind.AMP: 7,
        TokenKind.SHL: 8,
        TokenKind.SHR: 8,
        TokenKind.PLUS: 9,
        TokenKind.MINUS: 9,
        TokenKind.STAR: 10,
        TokenKind.SLASH: 10,
        TokenKind.PERCENT: 10,
    }

    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.index = 0

    def parse(self) -> Program:
        functions: list[FunctionDecl] = []
        records: list[RecordDecl] = []
        enums: list[EnumDecl] = []
        type_aliases: list[TypeAliasDecl] = []
        interfaces: list[InterfaceDecl] = []
        impls: list[ImplDecl] = []
        stages: list[StageDecl] = []
        pipelines: list[PipelineDecl] = []
        externs: list[ExternDecl] = []
        module_name: str | None = None
        imports: list[ImportDecl] = []
        py_imports: list[PyImportDecl] = []
        self._terminators()
        while not self._at(TokenKind.EOF):
            if self._at(TokenKind.MODULE):
                keyword = self._advance()
                module_name = self._qualified_name()
            elif self._at(TokenKind.IMPORT):
                imports.append(self._import())
            elif self._at(TokenKind.PY_IMPORT):
                py_imports.append(self._py_import())
            elif self._at(TokenKind.TYPE):
                type_aliases.append(self._type_alias())
            elif self._at(TokenKind.INTERFACE):
                interfaces.append(self._interface())
            elif self._at(TokenKind.IMPL):
                impls.append(self._impl())
            elif self._at(TokenKind.STAGE):
                stages.append(self._stage())
            elif self._at(TokenKind.PIPELINE):
                pipelines.append(self._pipeline())
            elif self._at(TokenKind.RECORD):
                records.append(self._record())
            elif self._at(TokenKind.ENUM):
                enums.append(self._enum())
            elif self._at(TokenKind.EXTERN):
                externs.append(self._extern())
            else:
                functions.append(self._function())
            self._terminators()
        return Program(Span(1, 1), functions, records, enums, module_name, imports, type_aliases, interfaces, impls, stages, pipelines, externs, py_imports)

    def _py_import(self) -> PyImportDecl:
        keyword = self._expect(TokenKind.PY_IMPORT, "expected py_import")
        if self._at(TokenKind.STRING):
            module = self._advance().lexeme
        else:
            module = self._qualified_name()
        alias = module.split(".")[-1]
        if self._match(TokenKind.AS):
            alias = self._expect(TokenKind.IDENT, "expected alias after as").lexeme
        if not alias.isidentifier():
            raise LanFlowError(f"invalid Python import alias {alias!r}", keyword.span)
        return PyImportDecl(keyword.span, module, alias)

    def _extern(self) -> ExternDecl:
        keyword = self._expect(TokenKind.EXTERN, "expected extern")
        abi_token = self._expect(TokenKind.STRING, 'expected ABI string after extern, e.g. extern "C"')
        if abi_token.lexeme != "C":
            raise LanFlowError(f'unsupported extern ABI "{abi_token.lexeme}", only "C" is supported', abi_token.span)
        self._expect(TokenKind.FN, "expected fn after extern \"C\"")
        name = self._expect(TokenKind.IDENT, "expected extern function name")
        params = self._parameters()
        self._expect(TokenKind.ARROW, "expected -> return type")
        return_type = self._type_name()
        return ExternDecl(keyword.span, name.lexeme, params, return_type, abi_token.lexeme)

    def _type_alias(self) -> TypeAliasDecl:
        keyword = self._expect(TokenKind.TYPE, "expected type")
        name = self._expect(TokenKind.IDENT, "expected type alias name")
        self._expect(TokenKind.ASSIGN, "expected = in type alias")
        return TypeAliasDecl(keyword.span, name.lexeme, self._type_name())

    def _interface(self) -> InterfaceDecl:
        keyword = self._expect(TokenKind.INTERFACE, "expected interface")
        name = self._expect(TokenKind.IDENT, "expected interface name")
        self._expect(TokenKind.LBRACE, "expected { after interface name")
        methods: list[InterfaceMethod] = []
        self._terminators()
        while not self._at(TokenKind.RBRACE) and not self._at(TokenKind.EOF):
            method = self._method_signature()
            methods.append(method)
            self._terminators()
        self._expect(TokenKind.RBRACE, "expected } after interface")
        return InterfaceDecl(keyword.span, name.lexeme, methods)

    def _method_signature(self) -> InterfaceMethod:
        is_async = self._match(TokenKind.ASYNC)
        keyword = self._expect(TokenKind.FN, "expected fn in interface")
        name = self._expect(TokenKind.IDENT, "expected method name")
        params = self._parameters()
        self._expect(TokenKind.ARROW, "expected -> in method signature")
        return InterfaceMethod(keyword.span, name.lexeme, params, self._type_name(), is_async)

    def _parameters(self) -> list[Parameter]:
        self._expect(TokenKind.LPAREN, "expected (")
        params: list[Parameter] = []
        if not self._at(TokenKind.RPAREN):
            while True:
                param = self._expect(TokenKind.IDENT, "expected parameter name")
                self._expect(TokenKind.COLON, "expected : after parameter")
                params.append(Parameter(param.span, param.lexeme, self._type_name()))
                if not self._match(TokenKind.COMMA):
                    break
        self._expect(TokenKind.RPAREN, "expected )")
        return params

    def _impl(self) -> ImplDecl:
        keyword = self._expect(TokenKind.IMPL, "expected impl")
        first = self._expect(TokenKind.IDENT, "expected interface or target type")
        interface_name = None
        if self._match(TokenKind.FOR):
            interface_name = first.lexeme
            target_type = self._type_name()
        else:
            target_type = TypeName(first.span, first.lexeme)
        self._expect(TokenKind.LBRACE, "expected { after impl header")
        methods: list[FunctionDecl] = []
        self._terminators()
        while not self._at(TokenKind.RBRACE) and not self._at(TokenKind.EOF):
            methods.append(self._function())
            self._terminators()
        self._expect(TokenKind.RBRACE, "expected } after impl")
        return ImplDecl(keyword.span, interface_name, target_type, methods)

    def _stage(self) -> StageDecl:
        keyword = self._expect(TokenKind.STAGE, "expected stage")
        name = self._expect(TokenKind.IDENT, "expected stage name")
        params = self._parameters()
        self._expect(TokenKind.CAPACITY, "expected capacity in stage")
        capacity = self._expect(TokenKind.INT, "expected integer capacity")
        effects_declared = self._match(TokenKind.EFFECTS)
        effects = self._effect_names() if effects_declared else []
        body = self._block()
        return StageDecl(keyword.span, name.lexeme, params, int(capacity.lexeme), effects, body, effects_declared)

    def _effect_names(self) -> list[str]:
        self._expect(TokenKind.LBRACE, "expected { after effects")
        names: list[str] = []
        if not self._at(TokenKind.RBRACE):
            while True:
                names.append(self._expect(TokenKind.IDENT, "expected effect name").lexeme)
                if not self._match(TokenKind.COMMA):
                    break
        self._expect(TokenKind.RBRACE, "expected } after effects")
        return names

    def _pipeline(self) -> PipelineDecl:
        keyword = self._expect(TokenKind.PIPELINE, "expected pipeline")
        name = self._expect(TokenKind.IDENT, "expected pipeline name")
        self._expect(TokenKind.LBRACE, "expected { after pipeline name")
        edges: list[tuple[str, str, bool]] = []
        self._terminators()
        while not self._at(TokenKind.RBRACE) and not self._at(TokenKind.EOF):
            feedback = self._match(TokenKind.FEEDBACK)
            source = self._expect(TokenKind.IDENT, "expected source stage")
            self._expect(TokenKind.ARROW, "expected -> in pipeline edge")
            target = self._expect(TokenKind.IDENT, "expected target stage")
            edges.append((source.lexeme, target.lexeme, feedback))
            self._terminators()
        self._expect(TokenKind.RBRACE, "expected } after pipeline")
        return PipelineDecl(keyword.span, name.lexeme, edges)

    def _qualified_name(self) -> str:
        name = self._expect(TokenKind.IDENT, "expected module name").lexeme
        while self._match(TokenKind.DOT):
            name += "." + self._expect(TokenKind.IDENT, "expected name after .").lexeme
        return name

    def _import(self) -> ImportDecl:
        keyword = self._expect(TokenKind.IMPORT, "expected import")
        module = self._qualified_name()
        alias = None
        if self._match(TokenKind.AS):
            alias = self._expect(TokenKind.IDENT, "expected import alias").lexeme
        return ImportDecl(keyword.span, module, alias)

    def _record(self) -> RecordDecl:
        keyword = self._expect(TokenKind.RECORD, "expected record")
        name = self._expect(TokenKind.IDENT, "expected record name")
        type_params: list[str] = []
        if self._match_lexeme("<"):
            while True:
                type_params.append(self._expect(TokenKind.IDENT, "expected generic parameter").lexeme)
                if not self._match(TokenKind.COMMA): break
            self._expect_lexeme(">", "expected > after generic parameters")
        self._expect(TokenKind.LBRACE, "expected { after record name")
        fields: list[RecordField] = []
        self._terminators()
        while not self._at(TokenKind.RBRACE) and not self._at(TokenKind.EOF):
            field = self._expect(TokenKind.IDENT, "expected field name")
            self._expect(TokenKind.COLON, "expected : after field name")
            fields.append(RecordField(field.span, field.lexeme, self._type_name()))
            self._match(TokenKind.COMMA)
            self._terminators()
        self._expect(TokenKind.RBRACE, "expected } after record fields")
        if not fields:
            raise LanFlowError("record must define at least one field", name.span)
        return RecordDecl(keyword.span, name.lexeme, fields, type_params)

    def _enum(self) -> EnumDecl:
        keyword = self._expect(TokenKind.ENUM, "expected enum")
        name = self._expect(TokenKind.IDENT, "expected enum name")
        type_params: list[str] = []
        if self._match_lexeme("<"):
            while True:
                type_params.append(self._expect(TokenKind.IDENT, "expected generic parameter").lexeme)
                if not self._match(TokenKind.COMMA): break
            self._expect_lexeme(">", "expected > after generic parameters")
        self._expect(TokenKind.LBRACE, "expected { after enum name")
        variants: list[EnumVariant] = []
        self._terminators()
        while not self._at(TokenKind.RBRACE) and not self._at(TokenKind.EOF):
            variant = self._expect(TokenKind.IDENT, "expected enum variant")
            payload = []
            if self._match(TokenKind.LPAREN):
                if not self._at(TokenKind.RPAREN):
                    payload.append(self._type_name())
                    while self._match(TokenKind.COMMA): payload.append(self._type_name())
                self._expect(TokenKind.RPAREN, "expected ) after enum payload")
            variants.append(EnumVariant(variant.span, variant.lexeme, payload))
            self._match(TokenKind.COMMA)
            self._terminators()
        self._expect(TokenKind.RBRACE, "expected } after enum variants")
        if not variants:
            raise LanFlowError("enum must define at least one variant", name.span)
        return EnumDecl(keyword.span, name.lexeme, variants, type_params)

    def _function(self) -> FunctionDecl:
        is_async = self._match(TokenKind.ASYNC)
        keyword = self._expect(TokenKind.FN, "expected fn")
        name = self._expect(TokenKind.IDENT, "expected function name")
        type_params: list[str] = []
        if self._match_lexeme("<"):
            while True:
                type_params.append(self._expect(TokenKind.IDENT, "expected generic parameter").lexeme)
                if not self._match(TokenKind.COMMA):
                    break
            self._expect_lexeme(">", "expected > after generic parameters")
        params = self._parameters()
        self._expect(TokenKind.ARROW, "expected -> return type")
        return_type = self._type_name()
        effects_declared = self._match(TokenKind.EFFECTS)
        effects = self._effect_names() if effects_declared else []
        constraints: list[tuple[str, str]] = []
        if self._match(TokenKind.WHERE):
            while True:
                parameter = self._expect(TokenKind.IDENT, "expected generic parameter in where clause")
                self._expect(TokenKind.COLON, "expected : in where clause")
                interface = self._expect(TokenKind.IDENT, "expected interface name in where clause")
                constraints.append((parameter.lexeme, interface.lexeme))
                while self._match(TokenKind.PLUS):
                    interface = self._expect(TokenKind.IDENT, "expected interface name after +")
                    constraints.append((parameter.lexeme, interface.lexeme))
                if not self._match(TokenKind.COMMA):
                    break
        body = self._block()
        return FunctionDecl(keyword.span, name.lexeme, params, return_type, body, type_params, effects, constraints, is_async, effects_declared)

    def _type_name(self) -> TypeName:
        if self._match(TokenKind.AMP):
            amp = self.previous
            name = "MutRef" if self._match(TokenKind.MUT) else "Ref"
            return TypeName(amp.span, name, [self._type_name()])
        token = self._expect(TokenKind.IDENT, "expected type name")
        args: list[TypeName] = []
        if self._match_lexeme("<"):
            args.append(self._type_name())
            while self._match(TokenKind.COMMA):
                args.append(self._type_name())
            self._expect_type_close()
        return TypeName(token.span, token.lexeme, args)

    def _expect_type_close(self) -> Token:
        if self._match(TokenKind.GT):
            return self.previous
        if self._at(TokenKind.SHR):
            token = self._advance()
            self.tokens.insert(self.index, Token(TokenKind.GT, ">", token.span))
            return token
        raise LanFlowError("expected >", self._peek().span)

    def _block(self) -> Block:
        start = self._expect(TokenKind.LBRACE, "expected {")
        statements: list = []
        self._terminators()
        while not self._at(TokenKind.RBRACE) and not self._at(TokenKind.EOF):
            statements.append(self._statement())
            self._terminators()
        self._expect(TokenKind.RBRACE, "expected }")
        return Block(start.span, statements)

    def _statement(self):
        if self._at(TokenKind.IDENT) and self.tokens[self.index].lexeme == "parallel":
            look = [t.kind for t in self.tokens[self.index+1:self.index+5]]
            explicit = look == [TokenKind.LPAREN, TokenKind.INT, TokenKind.RPAREN, TokenKind.FOR]
            if explicit or look[:1] == [TokenKind.FOR]:
                from .parallel import lower_parallel
                prefix = f"__lf_parallel_{self.index}_"
                while any(t.lexeme.startswith(prefix) for t in self.tokens):
                    prefix += "_"
                self._advance()
                workers = 8
                if explicit:
                    self._advance()
                    workers = self._prefix().value
                    self._expect(TokenKind.RPAREN, "expected )")
                loop = self._statement()
                result = lower_parallel(loop, workers, prefix)
                result.parallel_syntax = (loop, workers if explicit else None)
                return result
        if self._match(TokenKind.LET, TokenKind.VAR, TokenKind.CONST):
            keyword = self.previous
            name = self._expect(TokenKind.IDENT, "expected variable name")
            type_name = None
            if self._match(TokenKind.COLON):
                type_name = self._type_name()
            self._expect(TokenKind.ASSIGN, "expected =")
            return LetStmt(keyword.span, name.lexeme, type_name, self._expression(), keyword.kind == TokenKind.VAR)
        if self._match(TokenKind.RETURN):
            token = self.previous
            if self._at_any(TokenKind.NEWLINE, TokenKind.SEMICOLON, TokenKind.RBRACE):
                return ReturnStmt(token.span, None)
            return ReturnStmt(token.span, self._expression())
        if self._match(TokenKind.IF):
            token = self.previous
            condition = self._expression()
            then_block = self._block()
            else_block = None
            self._terminators()
            if self._match(TokenKind.ELIF):
                branches = []
                while True:
                    nested_token = self.previous
                    nested_condition = self._expression()
                    nested_then = self._block()
                    branches.append((nested_token.span, nested_condition, nested_then))
                    self._terminators()
                    if not self._match(TokenKind.ELIF):
                        break
                nested_else = self._block() if self._match(TokenKind.ELSE) else None
                for nested_span, nested_condition, nested_then in reversed(branches):
                    nested_else = Block(nested_span, [IfStmt(nested_span, nested_condition, nested_then, nested_else)])
                else_block = nested_else
            elif self._match(TokenKind.ELSE):
                if self._at(TokenKind.IF):
                    nested = self._statement()
                    else_block = Block(nested.span, [nested])
                else:
                    else_block = self._block()
            return IfStmt(token.span, condition, then_block, else_block)
        if self._match(TokenKind.WHILE):
            token = self.previous
            return WhileStmt(token.span, self._expression(), self._block())
        if self._match(TokenKind.DO):
            token = self.previous
            body = self._block()
            self._terminators()
            self._expect(TokenKind.WHILE, "expected while after do block")
            return DoWhileStmt(token.span, body, self._expression())
        if self._match(TokenKind.MATCH):
            token = self.previous
            subject = self._expression()
            self._expect(TokenKind.LBRACE, "expected { after match subject")
            arms: list[tuple[str, str, Block]] = []
            bindings: list[list[str]] = []
            self._terminators()
            while not self._at(TokenKind.RBRACE) and not self._at(TokenKind.EOF):
                enum_name = self._expect(TokenKind.IDENT, "expected enum name in match arm")
                if enum_name.lexeme == "_":
                    variant = enum_name
                else:
                    self._expect(TokenKind.DOT, "expected . in match pattern")
                    variant = self._expect(TokenKind.IDENT, "expected enum variant in match arm")
                names = []
                if self._match(TokenKind.LPAREN):
                    if not self._at(TokenKind.RPAREN):
                        names.append(self._expect(TokenKind.IDENT, "expected binding").lexeme)
                        while self._match(TokenKind.COMMA): names.append(self._expect(TokenKind.IDENT, "expected binding").lexeme)
                    self._expect(TokenKind.RPAREN, "expected ) in match pattern")
                self._expect(TokenKind.FAT_ARROW, "expected => in match arm")
                arms.append((enum_name.lexeme, variant.lexeme, self._block()))
                bindings.append(names)
                self._terminators()
            self._expect(TokenKind.RBRACE, "expected } after match arms")
            return MatchStmt(token.span, subject, arms, bindings)
        if self._match(TokenKind.SELECT):
            token = self.previous
            self._expect(TokenKind.LBRACE, "expected { after select")
            cases: list[SelectCase] = []
            default_block = None
            self._terminators()
            while not self._at(TokenKind.RBRACE) and not self._at(TokenKind.EOF):
                if self._match(TokenKind.CASE):
                    case_token = self.previous
                    binding = None
                    if self._at(TokenKind.IDENT) and self._peek(1).kind == TokenKind.ASSIGN:
                        binding = self._advance().lexeme
                        self._advance()
                    operation = self._expression()
                    self._expect(TokenKind.FAT_ARROW, "expected => after select case")
                    cases.append(SelectCase(case_token.span, binding, operation, self._block()))
                elif self._match(TokenKind.DEFAULT):
                    if default_block is not None:
                        raise LanFlowError("duplicate default select branch", self.previous.span)
                    self._expect(TokenKind.FAT_ARROW, "expected => after select default")
                    default_block = self._block()
                else:
                    raise LanFlowError("expected case or default in select", self._peek().span)
                self._terminators()
            self._expect(TokenKind.RBRACE, "expected } after select")
            if not cases and default_block is None:
                raise LanFlowError("select must contain a case or default branch", token.span)
            return SelectStmt(token.span, cases, default_block)
        if self._match(TokenKind.TRY):
            token = self.previous
            try_block = self._block()
            self._terminators()
            self._expect(TokenKind.CATCH, "expected catch after try block")
            error_name = self._expect(TokenKind.IDENT, "expected catch binding name")
            catch_block = self._block()
            return TryCatchStmt(token.span, try_block, error_name.lexeme, catch_block)
        if self._match(TokenKind.DEFER):
            return DeferStmt(self.previous.span, self._block())
        if self._match(TokenKind.FOR):
            token = self.previous
            name = self._expect(TokenKind.IDENT, "expected loop variable")
            self._expect(TokenKind.IN, "expected in")
            return ForStmt(token.span, name.lexeme, self._expression(), self._block())
        if self._match(TokenKind.SPAWN):
            return SpawnStmt(self.previous.span, self._block())
        if self._match(TokenKind.BREAK):
            return BreakStmt(self.previous.span)
        if self._match(TokenKind.CONTINUE):
            return ContinueStmt(self.previous.span)
        if (self._at(TokenKind.IDENT) and self._peek(1).kind == TokenKind.DOT
                and self._peek(2).kind == TokenKind.IDENT
                and self._peek(3).kind == TokenKind.ASSIGN):
            target_name = self._advance()
            self._advance()
            field = self._advance()
            self._advance()
            target = FieldExpr(target_name.span, NameExpr(target_name.span, target_name.lexeme), field.lexeme)
            return FieldAssignStmt(target_name.span, target, self._expression())
        compound = {
            TokenKind.PLUS_ASSIGN: "+",
            TokenKind.MINUS_ASSIGN: "-",
            TokenKind.STAR_ASSIGN: "*",
            TokenKind.SLASH_ASSIGN: "/",
            TokenKind.PERCENT_ASSIGN: "%",
        }
        if self._at(TokenKind.IDENT) and self._peek(1).kind in (TokenKind.ASSIGN, *compound):
            name = self._advance()
            operator = self._advance().kind
            value = self._expression()
            if operator in compound:
                value = BinaryExpr(name.span, NameExpr(name.span, name.lexeme), compound[operator], value)
            return AssignStmt(name.span, name.lexeme, value)
        expression = self._expression()
        if isinstance(expression, DerefExpr) and self._match(TokenKind.ASSIGN):
            return DerefAssignStmt(expression.span, expression.operand, self._expression())
        if isinstance(expression, FieldExpr) and self._match(TokenKind.ASSIGN):
            return FieldAssignStmt(expression.span, expression, self._expression())
        if isinstance(expression, IndexExpr) and self._match(TokenKind.ASSIGN):
            return IndexAssignStmt(expression.span, expression, self._expression())
        return ExprStmt(expression.span, expression)

    def _expression(self, minimum: int = 0) -> Expr:
        left = self._prefix()
        while True:
            token = self._peek()
            precedence = self._precedence.get(token.kind, -1)
            if precedence < minimum:
                break
            self._advance()
            right = self._expression(precedence + 1)
            left = RangeExpr(token.span, left, right) if token.kind == TokenKind.RANGE else BinaryExpr(token.span, left, token.lexeme, right)
        return left

    def _prefix(self) -> Expr:
        token = self._advance()
        if token.kind == TokenKind.INT:
            value = int(token.lexeme, 16) if token.lexeme.lower().startswith("0x") else int(token.lexeme)
            return self._postfix(IntLiteral(token.span, value))
        if token.kind == TokenKind.FLOAT:
            return self._postfix(FloatLiteral(token.span, float(token.lexeme)))
        if token.kind == TokenKind.STRING:
            return self._postfix(StringLiteral(token.span, token.lexeme))
        if token.kind == TokenKind.CHAR:
            return self._postfix(CharLiteral(token.span, token.lexeme))
        if token.kind == TokenKind.TRUE:
            return self._postfix(BoolLiteral(token.span, True))
        if token.kind == TokenKind.FALSE:
            return self._postfix(BoolLiteral(token.span, False))
        if token.kind == TokenKind.FN:
            return self._postfix(self._lambda(token))
        if token.kind == TokenKind.ASYNC:
            return self._postfix(AsyncExpr(token.span, self._block()))
        if token.kind == TokenKind.AWAIT:
            return self._postfix(AwaitExpr(token.span, self._expression(11)))
        if token.kind == TokenKind.COMPTIME:
            return ComptimeExpr(token.span, self._expression(11))
        if token.kind == TokenKind.AMP:
            mutable = self._match(TokenKind.MUT)
            return self._postfix(BorrowExpr(token.span, self._expression(11), mutable))
        if token.kind == TokenKind.STAR:
            return self._postfix(DerefExpr(token.span, self._expression(11)))
        if token.kind == TokenKind.IF:
            condition = self._expression()
            then_expr = self._expression_block()
            self._terminators()
            self._expect(TokenKind.ELSE, "expected else in if expression")
            else_expr = self._expression_block()
            return self._postfix(IfExpr(token.span, condition, then_expr, else_expr))
        if token.kind == TokenKind.MATCH:
            subject = self._expression()
            self._expect(TokenKind.LBRACE, "expected { after match expression subject")
            arms: list[tuple[str, str, Expr]] = []
            bindings: list[list[str]] = []
            self._terminators()
            while not self._at(TokenKind.RBRACE) and not self._at(TokenKind.EOF):
                enum_name = self._expect(TokenKind.IDENT, "expected enum name in match expression")
                if enum_name.lexeme == "_":
                    variant = enum_name
                else:
                    self._expect(TokenKind.DOT, "expected . in match expression")
                    variant = self._expect(TokenKind.IDENT, "expected enum variant in match expression")
                names = []
                if self._match(TokenKind.LPAREN):
                    if not self._at(TokenKind.RPAREN):
                        names.append(self._expect(TokenKind.IDENT, "expected binding").lexeme)
                        while self._match(TokenKind.COMMA): names.append(self._expect(TokenKind.IDENT, "expected binding").lexeme)
                    self._expect(TokenKind.RPAREN, "expected ) in match pattern")
                self._expect(TokenKind.FAT_ARROW, "expected => in match expression")
                arms.append((enum_name.lexeme, variant.lexeme, self._expression()))
                bindings.append(names)
                self._terminators()
            self._expect(TokenKind.RBRACE, "expected } after match expression")
            return self._postfix(MatchExpr(token.span, subject, arms, bindings))
        if token.kind == TokenKind.IDENT or token.kind in self._builtin_name_tokens:
            return self._postfix(NameExpr(token.span, token.lexeme))
        if token.kind in (TokenKind.MINUS, TokenKind.BANG):
            return self._postfix(UnaryExpr(token.span, token.lexeme, self._expression(11)))
        if token.kind == TokenKind.LPAREN:
            if self._match(TokenKind.RPAREN):
                return self._postfix(TupleLiteral(token.span, []))
            expr = self._expression()
            if self._match(TokenKind.COMMA):
                elements = [expr]
                while not self._at(TokenKind.RPAREN):
                    elements.append(self._expression())
                    if not self._match(TokenKind.COMMA):
                        break
                self._expect(TokenKind.RPAREN, "expected ) after tuple literal")
                return self._postfix(TupleLiteral(token.span, elements))
            self._expect(TokenKind.RPAREN, "expected )")
            return self._postfix(expr)
        if token.kind == TokenKind.LBRACKET:
            elements: list[Expr] = []
            if not self._at(TokenKind.RBRACKET):
                while True:
                    elements.append(self._expression())
                    if not self._match(TokenKind.COMMA):
                        break
            self._expect(TokenKind.RBRACKET, "expected ]")
            return self._postfix(ArrayLiteral(token.span, elements))
        raise LanFlowError("expected expression", token.span)

    def _lambda(self, keyword: Token) -> LambdaExpr:
        self._expect(TokenKind.LPAREN, "expected ( after fn in lambda")
        params: list[Parameter] = []
        if not self._at(TokenKind.RPAREN):
            while True:
                param = self._expect(TokenKind.IDENT, "expected lambda parameter name")
                type_name = self._type_name() if self._match(TokenKind.COLON) else None
                params.append(Parameter(param.span, param.lexeme, type_name))
                if not self._match(TokenKind.COMMA):
                    break
        self._expect(TokenKind.RPAREN, "expected ) after lambda parameters")
        return_type = self._type_name() if self._match(TokenKind.ARROW) else None
        return LambdaExpr(keyword.span, params, return_type, self._block())

    def _postfix(self, expression: Expr) -> Expr:
        while True:
            if self._match(TokenKind.LPAREN):
                args: list[Expr] = []
                if not self._at(TokenKind.RPAREN):
                    while True:
                        args.append(self._expression())
                        if not self._match(TokenKind.COMMA):
                            break
                self._expect(TokenKind.RPAREN, "expected )")
                expression = CallExpr(expression.span, expression, args)
            elif self._match(TokenKind.LBRACKET):
                index = self._expression()
                self._expect(TokenKind.RBRACKET, "expected ]")
                expression = IndexExpr(expression.span, expression, index)
            elif self._match(TokenKind.DOT):
                field = self._expect(TokenKind.IDENT, "expected field name after .")
                expression = FieldExpr(expression.span, expression, field.lexeme)
            elif (isinstance(expression, NameExpr) and self._at(TokenKind.LBRACE)
                  and expression.name == "Map"):
                expression = self._map_literal(expression)
            elif (isinstance(expression, NameExpr) and self._at(TokenKind.LBRACE)
                  and self._record_fields_ahead()):
                expression = self._record_literal(expression)
            elif self._match(TokenKind.AS):
                expression = CastExpr(expression.span, expression, self._type_name())
            elif self._match(TokenKind.QUESTION):
                expression = TryExpr(expression.span, expression)
            else:
                break
        return expression

    def _map_literal(self, name: NameExpr) -> MapLiteral:
        self._expect(TokenKind.LBRACE, "expected { after Map")
        entries: list[tuple[Expr, Expr]] = []
        self._terminators()
        while not self._at(TokenKind.RBRACE) and not self._at(TokenKind.EOF):
            key = self._expression()
            self._expect(TokenKind.COLON, "expected : after map key")
            value = self._expression()
            entries.append((key, value))
            self._match(TokenKind.COMMA)
            self._terminators()
        self._expect(TokenKind.RBRACE, "expected } after map literal")
        return MapLiteral(name.span, entries)

    def _record_fields_ahead(self) -> bool:
        offset = 1
        while self._peek(offset).kind in (TokenKind.NEWLINE, TokenKind.SEMICOLON):
            offset += 1
        return (self._peek(offset).kind == TokenKind.IDENT
                and self._peek(offset + 1).kind == TokenKind.COLON)

    def _record_literal(self, name: NameExpr) -> RecordLiteral:
        self._expect(TokenKind.LBRACE, "expected { after record name")
        fields: list[tuple[str, Expr]] = []
        self._terminators()
        while not self._at(TokenKind.RBRACE) and not self._at(TokenKind.EOF):
            field = self._expect(TokenKind.IDENT, "expected field name")
            self._expect(TokenKind.COLON, "expected : after field name")
            fields.append((field.lexeme, self._expression()))
            self._match(TokenKind.COMMA)
            self._terminators()
        self._expect(TokenKind.RBRACE, "expected } after record literal")
        return RecordLiteral(name.span, name.name, fields)

    def _expression_block(self) -> Expr:
        self._expect(TokenKind.LBRACE, "expected { in expression branch")
        self._terminators()
        expression = self._expression()
        self._terminators()
        self._expect(TokenKind.RBRACE, "expected } in expression branch")
        return expression

    def _terminators(self) -> None:
        while self._match(TokenKind.NEWLINE, TokenKind.SEMICOLON):
            pass

    def _at_any(self, *kinds: TokenKind) -> bool:
        return self._peek().kind in kinds

    def _at(self, kind: TokenKind) -> bool:
        return self._peek().kind == kind

    def _peek(self, offset: int = 0) -> Token:
        index = min(self.index + offset, len(self.tokens) - 1)
        return self.tokens[index]

    @property
    def previous(self) -> Token:
        return self.tokens[self.index - 1]

    def _advance(self) -> Token:
        token = self._peek()
        if token.kind != TokenKind.EOF:
            self.index += 1
        return token

    def _match(self, *kinds: TokenKind) -> bool:
        if self._peek().kind in kinds:
            self._advance()
            return True
        return False

    def _match_lexeme(self, lexeme: str) -> bool:
        if self._peek().lexeme == lexeme:
            self._advance()
            return True
        return False

    def _expect(self, kind: TokenKind, message: str) -> Token:
        if not self._at(kind):
            raise LanFlowError(message, self._peek().span)
        return self._advance()

    def _expect_lexeme(self, lexeme: str, message: str) -> Token:
        if self._peek().lexeme != lexeme:
            raise LanFlowError(message, self._peek().span)
        return self._advance()
