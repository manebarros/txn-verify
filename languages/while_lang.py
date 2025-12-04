"""While language AST definitions and parser."""

from dataclasses import dataclass
from typing import Union, Dict, Any
from abc import ABC, abstractmethod
from lark import Lark, Transformer
import io

# Abstract base classes
class AExp(ABC):
    """Arithmetic expressions."""
    pass

class BExp(ABC):
    """Boolean expressions."""
    pass

class Stmt(ABC):
    """Statements."""
    pass

# Arithmetic expressions
@dataclass
class Var(AExp):
    name: str
    
    def __str__(self):
        return self.name

@dataclass
class Num(AExp):
    value: int
    
    def __str__(self):
        return str(self.value)

@dataclass
class Add(AExp):
    left: AExp
    right: AExp
    
    def __str__(self):
        return f"({self.left} + {self.right})"

@dataclass
class Sub(AExp):
    left: AExp
    right: AExp
    
    def __str__(self):
        return f"({self.left} - {self.right})"

@dataclass
class Mul(AExp):
    left: AExp
    right: AExp
    
    def __str__(self):
        return f"({self.left} * {self.right})"

@dataclass
class Div(AExp):
    left: AExp
    right: AExp
    
    def __str__(self):
        return f"({self.left} / {self.right})"

# Boolean expressions
@dataclass
class BTrue(BExp):
    def __str__(self):
        return "true"

@dataclass
class BFalse(BExp):
    def __str__(self):
        return "false"

@dataclass
class Not(BExp):
    expr: BExp
    
    def __str__(self):
        return f"!{self.expr}"

@dataclass
class And(BExp):
    left: BExp
    right: BExp
    
    def __str__(self):
        return f"({self.left} && {self.right})"

@dataclass
class Or(BExp):
    left: BExp
    right: BExp
    
    def __str__(self):
        return f"({self.left} || {self.right})"

@dataclass
class Lt(BExp):
    left: AExp
    right: AExp
    
    def __str__(self):
        return f"({self.left} < {self.right})"

@dataclass
class Leq(BExp):
    left: AExp
    right: AExp
    
    def __str__(self):
        return f"({self.left} <= {self.right})"

@dataclass
class Eq(BExp):
    left: AExp
    right: AExp
    
    def __str__(self):
        return f"({self.left} = {self.right})"

@dataclass
class Gt(BExp):
    left: AExp
    right: AExp
    
    def __str__(self):
        return f"({self.left} > {self.right})"

@dataclass
class Geq(BExp):
    left: AExp
    right: AExp
    
    def __str__(self):
        return f"({self.left} >= {self.right})"

# Statements
@dataclass
class Skip(Stmt):
    def __str__(self):
        return "skip"

@dataclass
class Assign(Stmt):
    var: str
    expr: AExp
    
    def __str__(self):
        return f"{self.var} := {self.expr}"

@dataclass
class Seq(Stmt):
    first: Stmt
    second: Stmt
    
    def __str__(self):
        return f"{self.first}; {self.second}"

@dataclass
class If(Stmt):
    condition: BExp
    then_stmt: Stmt
    else_stmt: Stmt
    
    def __str__(self):
        return f"if {self.condition} then {self.then_stmt} else {self.else_stmt}"

@dataclass
class While(Stmt):
    condition: BExp
    body: Stmt
    
    def __str__(self):
        return f"while {self.condition} do {self.body}"

@dataclass
class Let(Stmt):
    var: str
    expr: AExp
    body: Stmt
    
    def __str__(self):
        return f"let {self.var} = {self.expr} in {self.body}"

@dataclass
class Print(Stmt):
    expr: AExp

    def __str__(self):
        return f"print {self.expr}"

@dataclass
class FunDef(Stmt):
    name: str
    params: list[str]
    body: Stmt

    def __str__(self):
        params_str = ", ".join(self.params)
        return f"fun {self.name}({params_str}) {{ {self.body} }}"

@dataclass
class Return(Stmt):
    expr: AExp

    def __str__(self):
        return f"return {self.expr}"

@dataclass
class FunCall(AExp):
    name: str
    args: list[AExp]

    def __str__(self):
        args_str = ", ".join(str(arg) for arg in self.args)
        return f"{self.name}({args_str})"

@dataclass
class Program:
    functions: list[FunDef]

    def __str__(self):
        return "\n\n".join(str(f) for f in self.functions)

# Grammar for parsing While programs
WHILE_GRAMMAR = r"""
    ?start: program | stmt

    program: fundef+

    fundef: "fun" CNAME "(" param_list? ")" "{" stmt "}"

    param_list: CNAME ("," CNAME)*

    ?stmt: "skip"                                           -> skip
         | CNAME ":=" aexp                                  -> assign
         | stmt ";" stmt                                    -> seq
         | "if" bexp "then" stmt "else" stmt                -> if_stmt
         | "while" bexp "do" stmt                           -> while_stmt
         | "let" CNAME "=" aexp "in" stmt                   -> let_stmt
         | "print" aexp                                     -> print_stmt
         | "return" aexp                                    -> return_stmt
         | "(" stmt ")"
         | "{" stmt "}"                                     -> block_stmt

    ?aexp: CNAME                                            -> var
         | NUMBER                                           -> num
         | CNAME "(" arg_list? ")"                          -> funcall
         | aexp "+" aexp                                    -> add
         | aexp "-" aexp                                    -> sub
         | aexp "*" aexp                                    -> mul
         | aexp "/" aexp                                    -> div
         | "(" aexp ")"

    arg_list: aexp ("," aexp)*

    ?bexp: "true"                                           -> btrue
         | "false"                                          -> bfalse
         | "!" bexp                                         -> not_exp
         | bexp "&&" bexp                                   -> and_exp
         | bexp "||" bexp                                   -> or_exp
         | aexp "<" aexp                                    -> lt
         | aexp "<=" aexp                                   -> leq
         | aexp "=" aexp                                    -> eq
         | aexp "==" aexp                                   -> eq
         | aexp ">" aexp                                    -> gt
         | aexp ">=" aexp                                   -> geq
         | "(" bexp ")"

    %import common.CNAME
    %import common.NUMBER
    %import common.WS
    %ignore WS
"""

class WhileTransformer(Transformer):
    """Transforms parse tree to AST."""
    
    # Arithmetic expressions
    def var(self, items):
        return Var(str(items[0]))
    
    def num(self, items):
        return Num(int(items[0]))
    
    def add(self, items):
        return Add(items[0], items[1])
    
    def sub(self, items):
        return Sub(items[0], items[1])
    
    def mul(self, items):
        return Mul(items[0], items[1])
    
    def div(self, items):
        return Div(items[0], items[1])
    
    # Boolean expressions
    def btrue(self, items):
        return BTrue()
    
    def bfalse(self, items):
        return BFalse()
    
    def not_exp(self, items):
        return Not(items[0])
    
    def and_exp(self, items):
        return And(items[0], items[1])
    
    def or_exp(self, items):
        return Or(items[0], items[1])
    
    def lt(self, items):
        return Lt(items[0], items[1])
    
    def leq(self, items):
        return Leq(items[0], items[1])
    
    def eq(self, items):
        return Eq(items[0], items[1])
    
    def gt(self, items):
        return Gt(items[0], items[1])
    
    def geq(self, items):
        return Geq(items[0], items[1])
    
    # Statements
    def skip(self, items):
        return Skip()
    
    def assign(self, items):
        return Assign(str(items[0]), items[1])
    
    def seq(self, items):
        return Seq(items[0], items[1])
    
    def if_stmt(self, items):
        return If(items[0], items[1], items[2])
    
    def while_stmt(self, items):
        return While(items[0], items[1])
    
    def let_stmt(self, items):
        return Let(str(items[0]), items[1], items[2])
    
    def print_stmt(self, items):
        return Print(items[0])
    
    def block_stmt(self, items):
        return items[0]  # Just return the inner statement

    def return_stmt(self, items):
        return Return(items[0])

    def funcall(self, items):
        name = str(items[0])
        args = items[1] if len(items) > 1 else []
        return FunCall(name, args)

    def fundef(self, items):
        name = str(items[0])
        params = items[1] if len(items) > 2 else []
        body = items[-1]  # Last item is always the body
        return FunDef(name, params, body)

    def param_list(self, items):
        return [str(item) for item in items]

    def arg_list(self, items):
        return list(items)

    def program(self, items):
        return Program(list(items))

# Parser instance
_parser = Lark(WHILE_GRAMMAR, parser='lalr', transformer=WhileTransformer())

def parse_while_program(text: str) -> Stmt:
    """Parse a While program from text."""
    return _parser.parse(text)

def parse_while_file(filename: str) -> Stmt:
    """Parse a While program from file."""
    with open(filename, 'r') as f:
        return parse_while_program(f.read())