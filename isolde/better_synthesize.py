from dataclasses import dataclass
from itertools import product
from typing import Dict, List, Set, Tuple

from z3 import And, AtMost, Bool, BoolRef, Implies, Int, Not, Or, Solver, is_true, unsat

from isolde.data import History, Transaction
from isolde.symtxn import (
    Const,
    DbConstRead,
    DbVarRead,
    Fun,
    KeyParam,
    Path,
    Read,
    SymTxn,
    SymVar,
    SymVarDec,
    TxnArg,
    ValParam,
    Write,
    Z3BoolExpr,
    Z3IntExpr,
    Z3IntVar,
)


class Scope:
    """Determines the bound of the solving problem."""

    transactions: int
    objects: Set[str]

    def __init__(self, transactions, objects):
        self.transactions = transactions
        self.objects = set(objects)

    def txn_range(self):
        return range(self.transactions)

    def txn_list(self):
        return list(self.txn_range())


class MaybeInt:
    def __init__(self, id) -> None:
        self.is_present = Bool(f"{id}_is_present")
        self.val = Int(f"{id}_value")

    def present(self):
        return self.is_present

    def empty(self):
        return Not(self.is_present)

    def value(self):
        return self.val

    def equals(self, expression):
        return self.val == expression


Tid = int
Key = str
SymTxnId = int


@dataclass
class SynthVars:
    writes: Dict[Tuple[Tid, Key], MaybeInt]
    reads: Dict[Tuple[Tid, Key], MaybeInt]
    vis: Dict[Tuple[Tid, Tid], BoolRef]
    txn_behavior: Dict[Tuple[Tid, SymTxnId, int], BoolRef]
    key_args: Dict[Tuple[Tid, SymTxnId, str], Dict[str, BoolRef]]
    val_args: Dict[Tuple[Tid, SymTxnId, str], Z3IntVar]

    @classmethod
    def from_spec(cls, scope: Scope, sym_txns: List[SymTxn]):
        # Read and Write variables
        reads = {}
        writes = {}
        for t, o in product(scope.txn_range(), scope.objects):
            writes[(t, o)] = MaybeInt(f"writes_t{t}_{o}")
            reads[(t, o)] = MaybeInt(f"reads_t{t}_{o}")

        # Vis
        vis = {}
        for ti in range(scope.transactions):
            for tj in range(ti + 1, scope.transactions):
                vis[(ti, tj)] = Bool(f"vis_t{ti}_t{tj}")

        # Template variables
        behavior_vars = {}
        for t in scope.txn_range():
            for i, sym_txn in enumerate(sym_txns):
                for j, _ in enumerate(sym_txn.paths):
                    behavior_vars[(t, i, j)] = Bool(
                        f"t{t} instantiates {sym_txn.name}:{j}"
                    )

        # Parameter variables
        key_args = {}
        val_args = {}
        for txn in scope.txn_range():
            for sym_txn_id, sym_txn in enumerate(sym_txns):
                for param in sym_txn.parameters:
                    if isinstance(param, KeyParam):
                        key_args[(txn, sym_txn_id, param.name)] = {
                            obj: Bool(
                                f"t{txn} calls {sym_txn.name} with {param.name}={obj}"
                            )
                            for obj in scope.objects
                        }
                    else:
                        val_args[(txn, sym_txn_id, param.name)] = Int(
                            f"value for `{param.name}` in call to {sym_txn.name} by t{txn}"
                        )
        return cls(writes, reads, vis, behavior_vars, key_args, val_args)

    def with_fixed_vis(self, vis):
        return SynthVars(
            self.writes,
            self.reads,
            vis,
            self.txn_behavior,
            self.key_args,
            self.val_args,
        )

    def print_history(self, scope, sym_txns, model):
        for t in scope.txn_range():
            sym_txn_idx, sym_txn, path_idx = [
                (fun_idx, fun, path_idx)
                for fun_idx, fun in enumerate(sym_txns)
                for path_idx, path in enumerate(fun.paths)
                if model[self.txn_behavior[(t, fun_idx, path_idx)]]
            ][0]

            arguments = []
            for param in sym_txn.parameters:
                if isinstance(param, KeyParam):
                    arguments.append(
                        f'"{
                        [
                            obj
                            for obj in scope.objects
                            if model[self.key_args[(t, sym_txn_idx, param.name)][obj]]
                        ][0]
                    }"'
                    )
                else:
                    arguments.append(model[self.val_args[(t, sym_txn_idx, param.name)]])

            print(
                f"t{t} ({sym_txn.name}({', '.join([str(arg) for arg in arguments])})):\n\t",
                end="",
            )
            for o in scope.objects:
                maybe_val = self.reads[(t, o)]
                if model[maybe_val.is_present]:
                    print(f'r("{o}", {model[maybe_val.val]})', end=" ")
            for o in scope.objects:
                maybe_val = self.writes[(t, o)]
                if model[maybe_val.is_present]:
                    print(f'w("{o}", {model[maybe_val.val]})', end=" ")
            print()

    def print_execution(self, scope, templates, model):
        self.print_history(scope, templates, model)
        print("\nVis:")
        trans = scope.txn_list()
        for ti in trans:
            for tj in trans[ti + 1 :]:
                var = self.vis[(ti, tj)]
                if model[var] != None and is_true(model[var]):
                    print(f"t{ti} -> t{tj}")

    def history(self, scope, model):
        transactions = []
        for t in scope.txn_range():
            reads = {}
            writes = {}
            for o in scope.objects:
                maybe_val = self.reads[(t, o)]
                if model[maybe_val.is_present]:
                    reads[o] = model[maybe_val.val]
            for o in scope.objects:
                maybe_val = self.writes[(t, o)]
                if model[maybe_val.is_present]:
                    writes[o] = model[maybe_val.val]
            transactions.append(Transaction(reads, writes))
        return History(transactions)


Z3VarRef = TxnArg | DbConstRead

Z3VarRefDec = Fun[[Z3VarRef], Z3IntVar]


@dataclass
class SimplePath:
    reads: Set[str]
    writes: Dict[str, Fun[[Z3VarRefDec], Z3IntExpr]]
    constraints: List[Fun[[Z3VarRefDec], Z3BoolExpr]]


def produce_sym_var_decoder(
    f: Fun[[Z3VarRef], Z3IntVar], mapping: Dict[str, str]
) -> SymVarDec:

    def decoder(sym_var: SymVar) -> Z3IntVar:
        z3_var_ref = (
            DbConstRead(mapping[sym_var.var])
            if isinstance(sym_var, DbVarRead)
            else sym_var
        )
        return f(z3_var_ref)

    return decoder


def instantiate(path: Path, map: Dict[str, str]) -> SimplePath:

    assert (
        map or not path.unknown_accesses()
    ), "`map` should only be empty if there are no unknown_accesses"

    reads = set()
    writes = {}
    constraints = []
    for op in path.operations:
        target = op.target.obj if isinstance(op.target, Const) else map[op.target.name]
        if isinstance(op, Read) and op.target not in writes:
            reads.add(target)
        elif isinstance(op, Write):
            writes[target] = lambda f, int_expr=op.value: int_expr(
                produce_sym_var_decoder(f, map)
            )
    for constraint in path.constraints:
        constraints.append(lambda f, c=constraint: c(produce_sym_var_decoder(f, map)))

    return SimplePath(reads, writes, constraints)


def NoEmptyTransactions(scope: Scope, synth_vars: SynthVars):
    trans = range(scope.transactions)
    writes, reads = synth_vars.writes, synth_vars.reads
    return And(
        [
            Or(
                [
                    Or([writes[(t, o)].present(), reads[(t, o)].present()])
                    for o in scope.objects
                ]
            )
            for t in trans
        ]
    )


def arg_mappings(parameters: List[str], objects: Set[str]) -> List[Dict[str, str]]:
    assert parameters, "`parameters` should be non-empty"
    objs = list(objects)
    return [
        dict(zip(parameters, assignment))
        for assignment in product(objs, repeat=len(parameters))
    ]


def SymTxnSemantics(scope: Scope, synth_vars: SynthVars, sym_txns: List[SymTxn]):
    constraints = []
    for t in scope.txn_range():
        # at most one behavior
        constraints.append(
            AtMost(
                *[b for (tid, _, _), b in synth_vars.txn_behavior.items() if tid == t],
                1,
            )
        )
        constraints.append(
            Or(*[b for (tid, _, _), b in synth_vars.txn_behavior.items() if tid == t])
        )

        for sym_txn_id, sym_txn in enumerate(sym_txns):
            # Parameter semantics:
            # Each parameter holds exactly one value.
            for param in sym_txn.parameters:
                if isinstance(param, KeyParam):
                    arg = synth_vars.key_args[(t, sym_txn_id, param.name)]
                    constraints.append(
                        Implies(
                            instantiatesSymTxn(
                                t, sym_txn_id, scope, synth_vars, sym_txns
                            ),
                            And(
                                AtMost(*[b for b in arg.values()], 1),
                                Or(*[b for b in arg.values()]),
                            ),
                        )
                    )

            def decoder(ref: Z3VarRef) -> Z3IntVar:
                return (
                    synth_vars.val_args[(t, sym_txn_id, ref.name)]
                    if isinstance(ref, TxnArg)
                    else synth_vars.reads[(t, ref.obj)].val
                )

            # path semantics
            for path_id, path in enumerate(sym_txn.paths):
                takes_path = synth_vars.txn_behavior[(t, sym_txn_id, path_id)]
                relevant_vars = path.unknown_accesses()
                if relevant_vars:
                    mappings = arg_mappings(relevant_vars, scope.objects)
                    for mapping in mappings:
                        spath = instantiate(path, mapping)
                        constraints.append(
                            Implies(
                                And(
                                    takes_path,
                                    has_arg_mapping(t, sym_txn_id, synth_vars, mapping),
                                ),
                                takes_path_constraints(
                                    t, scope, synth_vars, spath, decoder
                                ),
                            )
                        )
                else:
                    spath = instantiate(path, {})
                    constraints.append(
                        Implies(
                            takes_path,
                            takes_path_constraints(
                                t, scope, synth_vars, spath, decoder
                            ),
                        )
                    )

    return And(*constraints)


def has_arg_mapping(tid, sym_txn_id, synth_vars, mapping):
    return And(
        *[
            synth_vars.key_args[tid, sym_txn_id, var][value]
            for var, value in mapping.items()
        ]
    )


def instantiatesSymTxn(tid, sym_txn_id, scope, synth_vars, sym_txns):
    return Or(
        *[
            z3_var
            for (t, stid, _), z3_var in synth_vars.txn_behavior.items()
            if tid == t and stid == sym_txn_id
        ]
    )


def takes_path_constraints(
    t: Tid, scope: Scope, synth_vars: SynthVars, spath: SimplePath, decoder: Z3VarRefDec
):

    constraints = []
    for key in scope.objects:
        if key in spath.reads:
            constraints.append(synth_vars.reads[(t, key)].present())
        else:
            constraints.append(synth_vars.reads[(t, key)].empty())

        if key in spath.writes:
            constraints.append(synth_vars.writes[(t, key)].present())
            constraints.append(
                synth_vars.writes[(t, key)].equals(spath.writes[key](decoder))
            )
        else:
            constraints.append(synth_vars.writes[(t, key)].empty())
    for constraint in spath.constraints:
        constraints.append(constraint(decoder))
    return And(*constraints)


def synthesize(scope, sym_txns, *constraints):
    synth_vars = SynthVars.from_spec(scope, sym_txns)
    s = Solver()
    s.add(SymTxnSemantics(scope, synth_vars, sym_txns))
    s.add(NoEmptyTransactions(scope, synth_vars))
    for constraint in constraints:
        s.add(constraint(scope, synth_vars))

    if s.check() == unsat:
        return None
    return synth_vars.history(scope, s.model()), s.model()
