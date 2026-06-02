from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional
from model import *

# ===================================================
# IR model
# ===================================================

Instruction = tuple


@dataclass
class Storage:
    """
    Describe dónde vive un símbolo durante la generación de IR.
    """
    name: str
    type_name: str
    is_global: bool = False
    is_param: bool = False
    is_const: bool = False


@dataclass
class IRFunction:
    name: str
    params: list[tuple[str, str]]
    return_type: str
    instructions: list[Instruction] = field(default_factory=list)


@dataclass
class IRProgram:
    globals: list[Instruction] = field(default_factory=list)
    functions: list[IRFunction] = field(default_factory=list)

    def format(self) -> str:
        out: list[str] = []
        if self.globals:
            out.append("# Globals")
            for inst in self.globals:
                out.append(format_instruction(inst))
            out.append("")

        for fn in self.functions:
            params = ", ".join(f"{name}:{ty}" for name, ty in fn.params)
            out.append(f"function {fn.name}({params}) -> {fn.return_type}")
            for inst in fn.instructions:
                out.append(f"  {format_instruction(inst)}")
            out.append("")
        return "\n".join(out).rstrip()


# ===================================================
# Pretty printing
# ===================================================


def format_instruction(inst: Instruction) -> str:
    op = inst[0]
    if len(inst) == 1:
        return op
    args = ", ".join(
        repr(x) if isinstance(x, str) and x.startswith("'L") else str(x)
        for x in inst[1:]
    )
    return f"{op} {args}"


# ===================================================
# Generator
# ===================================================


class IRCodeGen:
    """
    Generador de código intermedio (IR/TAC) para B-Minor.
    """

    def __init__(self):
        self.program = IRProgram()
        self.current_function: Optional[IRFunction] = None
        self.current_return_type: str = "void"
        self.temp_count = 0
        self.label_count = 0
        self.string_count = 0
        self.scopes: list[dict[str, Storage]] = []
        self.string_map: dict[str, str] = {}  # Mapa de strings a nombres

    @classmethod
    def generate(cls, node: Program) -> IRProgram:
        gen = cls()
        gen.visit(node)
        return gen.program

    # -------------------------------------------------
    # helpers básicos
    # -------------------------------------------------

    def new_temp(self) -> str:
        self.temp_count += 1
        return f"R{self.temp_count}"

    def new_label(self, prefix: str = "L") -> str:
        self.label_count += 1
        return f"'{prefix}{self.label_count}'"

    def emit(self, *inst) -> None:
        inst = tuple(inst)
        if self.current_function is None:
            self.program.globals.append(inst)
        else:
            self.current_function.instructions.append(inst)

    def push_scope(self) -> None:
        self.scopes.append({})

    def pop_scope(self) -> None:
        if self.scopes:
            self.scopes.pop()

    def bind(self, storage: Storage) -> None:
        if not self.scopes:
            self.push_scope()
        self.scopes[-1][storage.name] = storage

    def lookup(self, name: str) -> Storage:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        raise NameError(f"Nombre no resuelto: {name}")

    def infer_type(self, node: Optional[Node]) -> str:
        """Inferencia de tipos para seleccionar opcodes."""
        if node is None:
            return "void"

        type_attr = getattr(node, "type", None)
        if isinstance(type_attr, str):
            return type_attr

        if isinstance(node, IntLiteral):
            return "integer"
        if isinstance(node, FloatLiteral):
            return "float"
        if isinstance(node, BooleanLiteral):
            return "boolean"
        if isinstance(node, CharLiteral):
            return "char"
        if isinstance(node, StringLiteral):
            return "string"
        if isinstance(node, Identifier):
            try:
                storage = self.lookup(node.name)
                return storage.type_name
            except:
                return "integer"
        if isinstance(node, VarDeclaration):
            return node.type_name

        return "integer"

    def type_suffix(self, ty: str) -> str:
        """Retorna el sufijo de opcode para un tipo."""
        if ty in ("integer", "boolean"):
            return "I"
        if ty == "float":
            return "F"
        if ty == "char":
            return "B"
        if ty == "void":
            return "V"
        return "I"

    def move_opcode(self, ty: str) -> str:
        return f"MOV{self.type_suffix(ty)}"

    def load_opcode(self, ty: str) -> str:
        return f"LOAD{self.type_suffix(ty)}"

    def store_opcode(self, ty: str) -> str:
        return f"STORE{self.type_suffix(ty)}"

    def alloc_opcode(self, ty: str) -> str:
        return f"ALLOC{self.type_suffix(ty)}"

    def var_opcode(self, ty: str) -> str:
        return f"VAR{self.type_suffix(ty)}"

    def print_opcode(self, ty: str) -> str:
        return f"PRINT{self.type_suffix(ty)}"

    def cmp_opcode(self, ty: str) -> str:
        return f"CMP{self.type_suffix(ty)}"

    def binary_arith_opcode(self, oper: str, ty: str) -> str:
        suffix = self.type_suffix(ty)
        table = {
            "+": f"ADD{suffix}",
            "-": f"SUB{suffix}",
            "*": f"MUL{suffix}",
            "/": f"DIV{suffix}",
            "%": f"MOD{suffix}",
        }
        if oper not in table:
            raise NotImplementedError(f"Aritmética no soportada: {oper}")
        return table[oper]

    def binary_bit_opcode(self, oper: str) -> str:
        table = {
            "&": "AND",
            "|": "OR",
            "^": "XOR",
        }
        if oper not in table:
            raise NotImplementedError(f"Bitwise no soportado: {oper}")
        return table[oper]

    # -------------------------------------------------
    # Visitor dispatcher
    # -------------------------------------------------

    def visit(self, node):
        """Dispatcher basado en tipo de nodo."""
        if node is None:
            return None

        if isinstance(node, Program):
            return self._visit_program(node)
        elif isinstance(node, Function):
            return self._visit_function(node)
        elif isinstance(node, VarDeclaration):
            return self._visit_var_declaration(node)
        elif isinstance(node, BlockStmt):
            return self._visit_block_stmt(node)
        elif isinstance(node, Assignment):
            return self._visit_assignment(node)
        elif isinstance(node, PrintStmt):
            return self._visit_print_stmt(node)
        elif isinstance(node, IfStmt):
            return self._visit_if_stmt(node)
        elif isinstance(node, WhileStmt):
            return self._visit_while_stmt(node)
        elif isinstance(node, ForStmt):
            return self._visit_for_stmt(node)
        elif isinstance(node, ReturnStmt):
            return self._visit_return_stmt(node)
        elif isinstance(node, ExprStmt):
            return self._visit_expr_stmt(node)
        elif isinstance(node, Identifier):
            return self._visit_identifier(node)
        elif isinstance(node, FunctionCall):
            return self._visit_function_call(node)
        elif isinstance(node, BinaryOp):
            return self._visit_binary_op(node)
        elif isinstance(node, UnaryOp):
            return self._visit_unary_op(node)
        elif isinstance(node, IntLiteral):
            return self._visit_int_literal(node)
        elif isinstance(node, BooleanLiteral):
            return self._visit_boolean_literal(node)
        elif isinstance(node, CharLiteral):
            return self._visit_char_literal(node)
        elif isinstance(node, FloatLiteral):
            return self._visit_float_literal(node)
        elif isinstance(node, StringLiteral):
            return self._visit_string_literal(node)
        else:
            return None

    # -------------------------------------------------
    # Implementaciones de visitores
    # -------------------------------------------------

    def _visit_program(self, node: Program):
        if node is None:
            return self.program

        self.push_scope()

        # Primera pasada: registrar nombres globales
        for decl in node.declarations:
            if isinstance(decl, VarDeclaration):
                self.bind(Storage(decl.name, decl.type_name, is_global=True))
            elif isinstance(decl, Function):
                self.bind(Storage(decl.name, decl.return_type, is_global=True))

        # Segunda pasada: generar IR
        for decl in node.declarations:
            self.visit(decl)

        self.pop_scope()
        return self.program

    def _visit_var_declaration(self, node: VarDeclaration):
        if node is None:
            return
            
        if self.current_function is None:
            # Variable global
            self.emit(self.var_opcode(node.type_name), node.name)
            if node.value is not None:
                src = self.visit(node.value)
                if src:
                    self.emit(self.store_opcode(node.type_name), src, node.name)
            return

        # Variable local
        self.bind(Storage(node.name, node.type_name))
        self.emit(self.alloc_opcode(node.type_name), node.name)
        if node.value is not None:
            src = self.visit(node.value)
            if src:
                self.emit(self.store_opcode(node.type_name), src, node.name)

    def _visit_function(self, node: Function):
        if node is None:
            return
            
        prev_fn = self.current_function
        prev_ret = self.current_return_type

        fn = IRFunction(
            name=node.name,
            params=[(p.name, p.type_name) for p in node.params],
            return_type=node.return_type,
        )
        self.program.functions.append(fn)
        self.current_function = fn
        self.current_return_type = node.return_type

        self.push_scope()
        for p in node.params:
            self.bind(Storage(p.name, p.type_name, is_param=True))
            self.emit(self.alloc_opcode(p.type_name), p.name)

        for stmt in node.body:
            self.visit(stmt)

        if node.return_type == "void":
            if not fn.instructions or fn.instructions[-1][0] != "RET":
                self.emit("RET")

        self.pop_scope()
        self.current_function = prev_fn
        self.current_return_type = prev_ret

    def _visit_block_stmt(self, node: BlockStmt):
        if node is None:
            return
        self.push_scope()
        for stmt in node.statements:
            self.visit(stmt)
        self.pop_scope()

    def _visit_assignment(self, node: Assignment):
        if node is None:
            return
        storage = self.lookup(node.name)
        val_reg = self.visit(node.value)
        if val_reg:
            opcode = self.store_opcode(storage.type_name)
            self.emit(opcode, val_reg, storage.name)

    def _visit_print_stmt(self, node: PrintStmt):
        if node is None:
            return
        for arg in node.args:
            reg = self.visit(arg)
            if reg:
                ty = self.infer_type(arg)
                self.emit(self.print_opcode(ty), reg)

    def _visit_if_stmt(self, node: IfStmt):
        if node is None:
            return
            
        then_label = self.new_label("Lthen")
        else_label = self.new_label("Lelse")
        end_label = self.new_label("Lend")

        cond_reg = self.visit(node.condition)
        if not cond_reg:
            return

        if not node.else_block:
            self.emit("CBRANCH", cond_reg, then_label, end_label)
            
            self.emit("LABEL", then_label)
            for stmt in node.then_block:
                self.visit(stmt)
            
            self.emit("LABEL", end_label)
        else:
            self.emit("CBRANCH", cond_reg, then_label, else_label)
            
            self.emit("LABEL", then_label)
            for stmt in node.then_block:
                self.visit(stmt)
            self.emit("BRANCH", end_label)
            
            self.emit("LABEL", else_label)
            for stmt in node.else_block:
                self.visit(stmt)
            
            self.emit("LABEL", end_label)

    def _visit_while_stmt(self, node: WhileStmt):
        if node is None:
            return
            
        test_label = self.new_label("Lwhile_test")
        body_label = self.new_label("Lwhile_body")
        end_label = self.new_label("Lwhile_end")

        self.emit("LABEL", test_label)
        cond_reg = self.visit(node.condition)
        if cond_reg:
            self.emit("CBRANCH", cond_reg, body_label, end_label)
        
            self.emit("LABEL", body_label)
            for stmt in node.body:
                self.visit(stmt)
            
            self.emit("BRANCH", test_label)
        
        self.emit("LABEL", end_label)

    def _visit_for_stmt(self, node: ForStmt):
        if node is None:
            return
            
        test_label = self.new_label("Lfor_test")
        body_label = self.new_label("Lfor_body")
        end_label = self.new_label("Lfor_end")

        if node.init is not None:
            self.visit(node.init)
        
        self.emit("LABEL", test_label)
        if node.condition is not None:
            cond_reg = self.visit(node.condition)
            if cond_reg:
                self.emit("CBRANCH", cond_reg, body_label, end_label)
            else:
                self.emit("BRANCH", body_label)
        else:
            self.emit("BRANCH", body_label)
        
        self.emit("LABEL", body_label)
        for stmt in node.body:
            self.visit(stmt)
        
        if node.step is not None:
            self.visit(node.step)
        
        self.emit("BRANCH", test_label)
        self.emit("LABEL", end_label)

    def _visit_return_stmt(self, node: ReturnStmt):
        if node is None:
            return
            
        if node.expr is None:
            self.emit("RET")
            return

        reg = self.visit(node.expr)
        if reg:
            self.emit("RET", reg)

    def _visit_expr_stmt(self, node: ExprStmt):
        if node is None:
            return
        self.visit(node.expr)

    def _visit_identifier(self, node: Identifier):
        if node is None:
            return None
            
        storage = self.lookup(node.name)
        tmp = self.new_temp()
        opcode = self.load_opcode(storage.type_name)
        self.emit(opcode, storage.name, tmp)
        return tmp

    def _visit_function_call(self, node: FunctionCall):
        if node is None:
            return None
            
        arg_regs = []
        for arg in node.args:
            arg_regs.append(self.visit(arg))
        
        tmp_result = self.new_temp()
        call_inst = ["CALL", node.name] + arg_regs + [tmp_result]
        self.emit(*call_inst)
        return tmp_result

    def _visit_binary_op(self, node: BinaryOp):
        if node is None:
            return None
            
        left_reg = self.visit(node.left)
        right_reg = self.visit(node.right)
        if not left_reg or not right_reg:
            return None
            
        left_ty = self.infer_type(node.left)
        out = self.new_temp()

        if node.op in {"+", "-", "*", "/", "%"}:
            opcode = self.binary_arith_opcode(node.op, left_ty)
            self.emit(opcode, left_reg, right_reg, out)
            return out

        if node.op in {"<", "<=", ">", ">=", "==", "!="}:
            opcode = self.cmp_opcode(left_ty)
            self.emit(opcode, node.op, left_reg, right_reg, out)
            return out

        if node.op in {"&", "|", "^"}:
            opcode = self.binary_bit_opcode(node.op)
            self.emit(opcode, left_reg, right_reg, out)
            return out

        if node.op == "&&":
            opcode = self.cmp_opcode(left_ty)
            tmp1 = self.new_temp()
            self.emit(opcode, "!=", left_reg, "0", tmp1)
            tmp2 = self.new_temp()
            self.emit(opcode, "!=", right_reg, "0", tmp2)
            self.emit("AND", tmp1, tmp2, out)
            return out

        if node.op == "||":
            opcode = self.cmp_opcode(left_ty)
            tmp1 = self.new_temp()
            self.emit(opcode, "!=", left_reg, "0", tmp1)
            tmp2 = self.new_temp()
            self.emit(opcode, "!=", right_reg, "0", tmp2)
            self.emit("OR", tmp1, tmp2, out)
            return out

        return None

    def _visit_unary_op(self, node: UnaryOp):
        if node is None:
            return None
            
        operand_reg = self.visit(node.operand)
        if not operand_reg:
            return None
            
        operand_ty = self.infer_type(node.operand)
        out = self.new_temp()

        if node.op == "-":
            opcode = self.binary_arith_opcode("-", operand_ty)
            zero_reg = self.new_temp()
            self.emit(self.move_opcode(operand_ty), 0, zero_reg)
            self.emit(opcode, zero_reg, operand_reg, out)
            return out

        if node.op == "!":
            opcode = self.cmp_opcode(operand_ty)
            self.emit(opcode, "==", operand_reg, "0", out)
            return out

        if node.op == "+":
            return operand_reg

        return None

    def _visit_int_literal(self, node: IntLiteral):
        if node is None:
            return None
        tmp = self.new_temp()
        self.emit("MOVI", int(node.value), tmp)
        return tmp

    def _visit_boolean_literal(self, node: BooleanLiteral):
        if node is None:
            return None
        tmp = self.new_temp()
        self.emit("MOVI", 1 if node.value else 0, tmp)
        return tmp

    def _visit_char_literal(self, node: CharLiteral):
        if node is None:
            return None
        tmp = self.new_temp()
        value = ord(node.value) if isinstance(node.value, str) else int(node.value)
        self.emit("MOVB", value, tmp)
        return tmp

    def _visit_float_literal(self, node: FloatLiteral):
        if node is None:
            return None
        tmp = self.new_temp()
        self.emit("MOVF", float(node.value), tmp)
        return tmp

    def _visit_string_literal(self, node: StringLiteral):
        if node is None:
            return None
        
        # Crear una variable global para el string si no existe
        if node.value not in self.string_map:
            self.string_count += 1
            string_var = f"__str_{self.string_count}"
            self.string_map[node.value] = string_var
            # Emitir la declaración del string como códigos ASCII (DATAS)
            ascii_codes = tuple([ord(c) for c in node.value])
            self.program.globals.append(("DATAS", string_var, *ascii_codes))
        
        string_var = self.string_map[node.value]
        tmp = self.new_temp()
        self.emit("ADDR", string_var, tmp)
        return tmp
