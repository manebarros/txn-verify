"""Three-address code representation."""

import re
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple, Union

from lark import Lark, Transformer


class Op(Enum):
    """Arithmetic operators."""

    ADD = "+"
    SUB = "-"
    MUL = "*"
    DIV = "/"


class Opr(Enum):
    """Comparison operators."""

    LT = "<"
    EQ = "="


@dataclass
class Instruction:
    """Base class for all instructions."""

    line_number: int  # Line number where this instruction appears


@dataclass
class ConstAssign(Instruction):
    """x := n"""

    var: str
    value: int

    def __str__(self):
        return f"{self.var} := {self.value}"


@dataclass
class VarAssign(Instruction):
    """x := y"""

    var: str
    source: str

    def __str__(self):
        return f"{self.var} := {self.source}"


@dataclass
class OpAssign(Instruction):
    """x := y op z"""

    var: str
    left: str
    right: str
    op: Op

    def __str__(self):
        return f"{self.var} := {self.left} {self.op.value} {self.right}"


@dataclass
class ReadAssign(Instruction):
    """x := read k"""

    var: str
    obj: int

    def __str__(self):
        return f"{self.var} := read {self.obj}"


@dataclass
class Write(Instruction):
    """write k x"""

    obj: int
    var: str

    def __str__(self):
        return f"write {self.obj} {self.var}"


@dataclass
class Goto(Instruction):
    """goto n"""

    target: int

    def __str__(self):
        return f"goto {self.target}"


@dataclass
class IfGoto(Instruction):
    """if x op 0 goto n"""

    var: str
    op: Opr
    target: int

    def __str__(self):
        return f"if {self.var} {self.op.value} 0 goto {self.target}"


@dataclass
class Print(Instruction):
    """print x"""

    var: str

    def __str__(self):
        return f"print {self.var}"


@dataclass
class Halt(Instruction):
    """halt"""

    def __str__(self):
        return "halt"


@dataclass
class TxnDeclaration(Instruction):
    """txn f(x): - Function declaration"""

    name: str  # Transaction name
    parameter: str  # Parameter name (None for main)

    def __str__(self):
        return f"txn {self.name}({self.parameter}):"


@dataclass
class Assert(Instruction):
    """assert x op 0 - Assertion that must hold"""

    var: str
    op: Opr

    def __str__(self):
        return f"assert {self.var} {self.op.value} 0"


# Type aliases
LineNo = int
Listing = Dict[int, Instruction]
Program = Dict[str, Listing]  # txn names -> txn instructions


def string_of_listing(listing: Listing) -> str:
    """Convert listing to string representation."""
    lines = []
    for lineno in sorted(listing.keys()):
        instr = listing[lineno]
        lines.append(f"{lineno}: {instr}")
    return "\n".join(lines)


def string_of_program(program: Program) -> str:
    """Convert program to string representation."""
    if not program:
        return "Empty program"

    lines = []
    # Then print other functions
    for func_name, listing in sorted(program.items()):
        lines.append(f"Transaction: {func_name}")
        lines.append(string_of_listing(listing))

    return "\n\n".join(lines)


THREE_TXN_ADDR_GRAMMAR = r"""
    start: program
    // A program is a sequence of instructions and transaction declarations
    program: instruction+
    // Single instruction (including transaction declarations)
    instruction: NUMBER ":" regular_instruction
               | NUMBER ":" txn_decl
    // Transaction declaration as an instruction
    txn_decl: "txn" CNAME "(" CNAME ")" ":"         -> one_arg_function_decl
    // Regular instructions (all except function declarations)
    ?regular_instruction: const_assign
                        | var_assign
                        | op_assign
                        | rd_assign
                        | write_stmt
                        | goto_stmt
                        | if_goto
                        | print_stmt
                        | assert_stmt
                        | halt_stmt
    // Assignments
    const_assign: CNAME ":=" SIGNED_NUMBER
    var_assign: CNAME ":=" CNAME
    op_assign: CNAME ":=" operand OP operand
    rd_assign: CNAME ":=" "read" NUMBER
    // Write
    write_stmt: "write" NUMBER CNAME
    // Control flow
    goto_stmt: "goto" NUMBER
    if_goto: "if" CNAME OPR "0" "goto" NUMBER
    // Print/halt
    print_stmt: "print" CNAME
    halt_stmt: "halt"
    // Assert
    assert_stmt: "assert" CNAME OPR "0"
    // Operands and operators
    ?operand: CNAME | SIGNED_NUMBER
    OP: "+" | "-" | "*" | "/"
    OPR: "<" | "="
    %import common.CNAME
    %import common.NUMBER
    %import common.SIGNED_NUMBER
    %import common.WS
    %ignore WS
"""

from lark import Token, Transformer


class ThreeAddrTransformer(Transformer):
    """Transforms parse tree to Instruction objects with line numbers."""

    def start(self, items):
        # Top level - returns the program
        return items[0]  # items[0] is the program

    def program(self, items):
        # Returns list of function declarations or instructions
        return items

    def instruction(self, items):
        lineno = int(items[0])
        instr = items[1]
        instr.line_number = lineno  # Set the line number on the instruction
        return (lineno, instr)

    # Function declarations
    def one_arg_function(self, items):
        lineno = int(items[0])
        txn_name = str(items[1])
        param = str(items[2])
        txn_body = items[3]  # function_body contains instructions + ending
        return ("transaction", txn_name, param, lineno, txn_body)

    def txn_body(self, items):
        # items contains instructions + final return/halt
        return items  # Return all items as list

    def function_ending(self, items):
        return items[0]  # Returns the numbered_return or numbered_halt

    def numbered_halt(self, items):
        lineno = int(items[0])
        halt_instr = items[1]
        return (lineno, halt_instr)

    def halt_stmt(self, _):
        return Halt(0)

    # Assignments
    def const_assign(self, items):
        return ConstAssign(0, str(items[0]), int(items[1]))

    def var_assign(self, items):
        return VarAssign(0, str(items[0]), str(items[1]))

    def op_assign(self, items):
        var = str(items[0])
        left = str(items[1])
        op_str = str(items[2])
        right = str(items[3])
        op_map = {"+": Op.ADD, "-": Op.SUB, "*": Op.MUL, "/": Op.DIV}
        return OpAssign(0, var, left, right, op_map[op_str])

    def rd_assign(self, items):
        return ReadAssign(0, str(items[0]), int(items[1]))

    def write_stmt(self, items):
        return Write(0, int(items[0]), str(items[1]))

    # Control flow
    def goto_stmt(self, items):
        return Goto(0, int(items[0]))

    def if_goto(self, items):
        var = str(items[0])
        op_str = str(items[1])
        target = int(items[2])
        op = Opr.LT if op_str == "<" else Opr.EQ
        return IfGoto(0, var, op, target)

    def print_stmt(self, items):
        return Print(0, str(items[0]))

    def assert_stmt(self, items):
        var = str(items[0])
        op_str = str(items[1])
        op = Opr.LT if op_str == "<" else Opr.EQ
        return Assert(0, var, op)

    # Function declarations as instructions
    def one_arg_function_decl(self, items):
        func_name = str(items[0])
        param = str(items[1])
        return TxnDeclaration(0, func_name, param)


# Parser instance
_three_addr_parser = Lark(
    THREE_TXN_ADDR_GRAMMAR, parser="lalr", transformer=ThreeAddrTransformer()
)


def parse_three_addr_line(line: str) -> Tuple[int, Instruction]:
    """Parse a single line of 3-address code."""
    line = line.strip()
    if not line or line.startswith("#"):
        raise ValueError("Empty or comment line")

    # Extract line number
    match = re.match(r"^(\d+):\s*(.+)$", line)
    if not match:
        raise ValueError(f"Invalid line format: {line}")

    lineno = int(match.group(1))
    instr_text = match.group(2).strip()

    # Parse instruction using Lark
    instr = _three_addr_parser.parse(instr_text)
    return lineno, instr


def parse_instruction(text: str) -> Instruction:
    """Parse an instruction from text using Lark grammar."""
    return _three_addr_parser.parse(text.strip())


def parse_three_addr_program(text: str) -> Program:
    """
    Parse a complete 3-address code program (with line numbers) into
    a dict mapping function names to Listings.
    """
    parser = _three_addr_parser  # your Lark parser instance
    tree = parser.parse(text)
    parsed_items = ThreeAddrTransformer().transform(tree)
    return build_program(parsed_items)


def parse_three_addr_file(filename: str) -> Program:
    """Parse a 3-address code program from file."""
    with open(filename, "r") as f:
        return parse_three_addr_program(f.read())


def build_program(parsed_items) -> Program:
    """
    Turn a list of parsed lines and function declarations
    into a dict: {function_name: Listing}
    """
    program: Program = {}
    current_listing: Listing = {}
    current_func = "main"

    for item in parsed_items:
        if isinstance(item, tuple) and len(item) == 2:
            lineno, instr = item

            # Check if this is a function declaration
            if isinstance(instr, TxnDeclaration):
                # Save previous function's listing if not empty
                if current_listing:
                    program[current_func] = current_listing
                    current_listing = {}

                # Start new function
                current_func = instr.name
                current_listing[lineno] = instr
            else:
                # Regular instruction - add to current function
                current_listing[lineno] = instr
        else:
            # Handle old structured function format (for backward compatibility)
            if isinstance(item, tuple) and item[0] == "transaction":
                if current_listing:
                    program[current_func] = current_listing
                    current_listing = {}
                _, func_name, param, decl_lineno, instr_list = item
                listing: Listing = {}
                listing[decl_lineno] = TxnDeclaration(decl_lineno, func_name, param)
                for instr_item in instr_list:
                    if isinstance(instr_item, tuple):
                        lineno, instr = instr_item
                        listing[lineno] = instr
                    else:
                        raise ValueError(f"Unexpected instruction format: {instr_item}")
                program[func_name] = listing
                current_func = func_name

    # Save the last function's listing
    if current_listing:
        program[current_func] = current_listing

    return program
