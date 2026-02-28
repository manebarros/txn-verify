from typing import List

from isolde.symtxn import (
    DbVarRead,
    KeyParam,
    Path,
    Read,
    SymBoolExpr,
    SymTxn,
    TxnArg,
    ValParam,
    Var,
    Write,
)

## Withdrawal
# reads = {Var("acc")}
# writes = {Var("acc"): (lambda vars: vars[DbVal(Var("acc"))] - vars[TxnArg("amount")])}
# constraints = [
#    lambda vars: (vars[DbVal(Var("acc"))] >= vars[TxnArg("amount")]),
#    lambda vars: (vars[TxnArg("amount")] > 0),
# ]
# withdrawal1 = Path(reads, writes, constraints)
#
# reads = {Var("acc")}
# writes = {}
# constraints = [
#    lambda vars: (vars[DbVal(Var("acc"))] < vars[TxnArg("amount")]),
#    lambda vars: (vars[TxnArg("amount")] > 0),
# ]
# withdrawal2 = Path(reads, writes, constraints)
#
# withdrawal = SymTxn(
#    "withdrawal",
#    [KeyParam("acc"), ValParam("amount")],
#    [withdrawal1, withdrawal2],
# )

# Deposit
operations = [
    Read(Var("acc")),
    Write(Var("acc"), lambda vars: vars(DbVarRead("acc")) + vars(TxnArg("amount"))),
]
constraints = [lambda vars: vars(TxnArg("amount")) > 0]
deposit = SymTxn(
    "deposit", [KeyParam("acc"), ValParam("amount")], Path(operations, constraints)
)


# ----- Transfer -----

constraints: List[SymBoolExpr] = [
    lambda vars: vars(DbVarRead("acc1")) < vars(TxnArg("amount")),
    lambda vars: vars(TxnArg("amount")) > 0,
]
transfer1 = Path([Read(Var("acc1"))], constraints)

operations = [
    Read(Var("acc1")),
    Read(Var("acc2")),
    Write(Var("acc1"), lambda vars: vars(DbVarRead("acc1")) - vars(TxnArg("amount"))),
    Write(Var("acc2"), lambda vars: vars(DbVarRead("acc2")) + vars(TxnArg("amount"))),
]
constraints: List[SymBoolExpr] = [
    lambda vars: vars(DbVarRead("acc1")) >= vars(TxnArg("amount")),
    lambda vars: vars(TxnArg("amount")) > 0,
]
transfer2 = Path(operations, constraints)

transfer = SymTxn(
    "transfer",
    [KeyParam("acc1"), KeyParam("acc2"), ValParam("amount")],
    transfer1,
    transfer2,
)
