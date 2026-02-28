from dataclasses import dataclass
from typing import Callable, List

from z3 import ArithRef, BoolRef


@dataclass(frozen=True)
class Const:
    obj: str


@dataclass(frozen=True)
class Var:
    name: str


Target = Const | Var


@dataclass(frozen=True)
class TxnArg:
    name: str


@dataclass(frozen=True)
class DbConstRead:
    obj: str


@dataclass(frozen=True)
class DbVarRead:
    var: str


SymVar = TxnArg | DbConstRead | DbVarRead


@dataclass(frozen=True)
class KeyParam:
    name: str


@dataclass(frozen=True)
class ValParam:
    name: str


Parameter = KeyParam | ValParam


Fun = Callable

Z3IntExpr = ArithRef
Z3IntVar = ArithRef
Z3BoolExpr = BoolRef

SymVarDec = Fun[[SymVar], Z3IntVar]

SymIntExpr = Fun[[SymVarDec], Z3IntExpr]
SymBoolExpr = Fun[[SymVarDec], Z3BoolExpr]


@dataclass
class Write:
    target: Target
    value: SymIntExpr


@dataclass
class Read:
    target: Target


Operation = Write | Read


@dataclass
class Path:
    operations: List[Operation]
    constraints: List[SymBoolExpr]

    def unknown_accesses(self) -> List[str]:
        return [op.target.name for op in self.operations if isinstance(op.target, Var)]


@dataclass
class SymTxn:
    name: str
    parameters: List[Parameter]
    paths: List[Path]

    def __init__(self, name: str, parameters: List[Parameter], *paths: Path):
        self.name = name
        self.parameters = parameters
        self.paths = list(paths)
