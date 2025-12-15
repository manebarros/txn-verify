from itertools import product
from typing import List

from z3 import And, AtMost, Bool, Implies, Int, Not, Or, Solver, is_true, unsat

from isolde.better_templates import Template
from isolde.data import History, Transaction
from isolde.synthesize import MaybeInt, Scope


class SynthVars:
    def __init__(self, writes, reads, vis, templates, inputs):
        self.writes = writes
        self.reads = reads
        self.vis = vis
        self.templates = templates
        self.inputs = inputs

    @classmethod
    def from_spec(cls, scope: Scope, templates: List[Template]):
        # Read and Write variables
        reads = {}
        writes = {}
        for t, o in product(range(scope.transactions), scope.objects):
            writes[(t, o)] = MaybeInt(f"writes_t{t}_{o}")
            reads[(t, o)] = MaybeInt(f"reads_t{t}_{o}")

        # Vis
        vis = {}
        for ti in range(scope.transactions):
            for tj in range(ti + 1, scope.transactions):
                vis[(ti, tj)] = Bool(f"vis_t{ti}_t{tj}")

        # Template variables
        template_vars = {}
        for t in range(scope.transactions):
            for i, tmp in enumerate(templates):
                for j, _ in enumerate(tmp.paths):
                    template_vars[(t, i, j)] = Bool(f"t{t} instantiates {tmp.name}:{j}")

        # Parameter variables
        inputs = {}
        for txn in scope.txn_range():
            for tmp_idx, tmp in enumerate(templates):
                inputs[(txn, tmp_idx)] = {
                    input: Int(f"{tmp.name}_{input} (t{txn})") for input in tmp.inputs
                }
        return cls(writes, reads, vis, template_vars, inputs)

    def with_fixed_vis(self, vis):
        return SynthVars(self.writes, self.reads, vis, self.templates, self.inputs)

    def print_history(self, scope, templates, model):
        for t in scope.txn_range():
            fun_idx, fun, path_idx = [
                (fun_idx, fun, path_idx)
                for fun_idx, fun in enumerate(templates)
                for path_idx, path in enumerate(fun.paths)
                if model[self.templates[(t, fun_idx, path_idx)]]
            ][0]
            arguments = [
                model[self.inputs[(t, fun_idx)][input]] for input in fun.inputs
            ]
            print(
                f"t{t} ({fun.name}({', '.join([str(arg) for arg in arguments])})):\n\t",
                end="",
            )
            for o in scope.objects:
                maybe_val = self.reads[(t, o)]
                if model[maybe_val.is_present]:
                    print(f"r({o}, {model[maybe_val.val]})", end=" ")
            for o in scope.objects:
                maybe_val = self.writes[(t, o)]
                if model[maybe_val.is_present]:
                    print(f"w({o}, {model[maybe_val.val]})", end=" ")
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


def NoEmptyTransactions(scope: Scope, synth_vars: SynthVars):
    trans = range(scope.transactions)
    writes, reads = synth_vars.writes, synth_vars.reads
    return And(
        [
            Or(
                [
                    Or([writes[t, o].present(), reads[t, o].present()])
                    for o in scope.objects
                ]
            )
            for t in trans
        ]
    )


def TemplateSemantics(scope: Scope, synth_vars: SynthVars, functions: List[Template]):
    axioms = []

    for t in scope.txn_range():
        t_path_vars = []
        read_sym_vars = {
            o: maybe_int.val
            for (txn, o), maybe_int in synth_vars.reads.items()
            if txn == t
        }
        for f, fun in enumerate(functions):
            input_sym_vars = synth_vars.inputs[(t, f)]
            sym_vars = {**read_sym_vars, **input_sym_vars}
            for p, path in enumerate(fun.paths):
                takes_path = synth_vars.templates[(t, f, p)]
                t_path_vars.append(takes_path)

                takes_path_constraints = []
                for key in scope.objects:
                    if key in path.reads:
                        takes_path_constraints.append(
                            synth_vars.reads[(t, key)].present()
                        )
                    else:
                        takes_path_constraints.append(
                            synth_vars.reads[(t, key)].empty()
                        )

                    # writes
                    if key in path.writes:
                        takes_path_constraints.append(
                            synth_vars.writes[(t, key)].present()
                        )
                        takes_path_constraints.append(
                            synth_vars.writes[(t, key)].equals(
                                path.writes[key](sym_vars)
                            )
                        )
                    else:
                        takes_path_constraints.append(
                            synth_vars.writes[(t, key)].empty()
                        )
                for constraint in path.constraints:
                    takes_path_constraints.append(constraint(sym_vars))

                axioms.append(Implies(takes_path, And(*takes_path_constraints)))

        axioms.append(AtMost(*t_path_vars, 1))
        axioms.append(Or(*t_path_vars))
    return And(axioms)


def ExternalConsistency(scope: Scope, synth_vars: SynthVars, ar=None):
    if ar == None:
        ar = list(range(scope.transactions))

    ar_idx = {}
    for idx, txn in enumerate(ar):
        ar_idx[txn] = idx

    reads = synth_vars.reads
    writes = synth_vars.writes
    vis = synth_vars.vis
    axioms = []
    for t, o in product(range(scope.transactions), scope.objects):
        axioms.append(
            Implies(
                reads[(t, o)].present(),
                Or(
                    And(
                        reads[(t, o)].equals(0),
                        And(
                            [
                                Implies(vis[(u, t)], writes[(u, o)].empty())
                                for u in ar[0 : ar_idx[t]]
                            ]
                        ),
                    ),
                    Or(
                        [
                            And(
                                vis[(u, t)],
                                writes[(u, o)].present(),
                                reads[(t, o)].value() == writes[(u, o)].value(),
                                And(
                                    [
                                        Or(Not(vis[(w, t)]), writes[(w, o)].empty())
                                        for w in ar[ar_idx[u] + 1 : ar_idx[t]]
                                    ]
                                ),
                            )
                            for u in ar[0 : ar_idx[t]]
                        ]
                    ),
                ),
            )
        )

    return And(axioms)


def total_vis(scope: Scope, synth_vars: SynthVars, ar=None):
    if ar == None:
        ar = list(range(scope.transactions))

    ar_idx = {}
    for idx, txn in enumerate(ar):
        ar_idx[txn] = idx

    axioms = []
    for ti in ar:
        for tj in ar[ar_idx[ti] + 1 :]:
            axioms.append(synth_vars.vis[(ti, tj)])
    return And(axioms)


def trans_vis(scope: Scope, synth_vars: SynthVars, ar=None):
    if ar == None:
        ar = list(range(scope.transactions))

    ar_idx = {}
    for idx, txn in enumerate(ar):
        ar_idx[txn] = idx

    axioms = []
    for ti in ar:
        for tj in ar[ar_idx[ti] + 1 :]:
            for tk in ar[ar_idx[tj] + 1 :]:
                axioms.append(
                    Implies(
                        And(synth_vars.vis[(ti, tj)], synth_vars.vis[(tj, tk)]),
                        synth_vars.vis[(ti, tk)],
                    )
                )
    return And(axioms)


def prefix(scope: Scope, synth_vars: SynthVars, ar=None):
    if ar == None:
        ar = list(range(scope.transactions))

    ar_idx = {}
    for idx, txn in enumerate(ar):
        ar_idx[txn] = idx

    axioms = []
    for ti in ar:
        for tj in ar[ar_idx[ti] + 1 :]:
            for tk in ar[ar_idx[tj] + 1 :]:
                axioms.append(
                    Implies(
                        synth_vars.vis[(tj, tk)],
                        synth_vars.vis[(ti, tk)],
                    )
                )
    return And(axioms)


def no_conflict(scope: Scope, synth_vars: SynthVars, ar=None):
    if ar == None:
        ar = list(range(scope.transactions))

    ar_idx = {}
    for idx, txn in enumerate(ar):
        ar_idx[txn] = idx

    axioms = []
    for ti in ar:
        for tj in ar[ar_idx[ti] + 1 :]:
            axioms.append(
                Implies(
                    Or(
                        *[
                            And(
                                synth_vars.writes[(ti, x)].present(),
                                synth_vars.writes[(tj, x)].present(),
                            )
                            for x in scope.objects
                        ]
                    ),
                    synth_vars.vis[(ti, tj)],
                )
            )
    return And(axioms)


levels = {
    "ra": [ExternalConsistency],
    "cc": [ExternalConsistency, trans_vis],
    "psi": [ExternalConsistency, trans_vis, no_conflict],
    "pc": [ExternalConsistency, prefix],
    "si": [ExternalConsistency, prefix, no_conflict],
    "ser": [ExternalConsistency, total_vis],
}


def get_level(name):
    return lambda scope, synth_vars, ar=None: And(
        *[axiom(scope, synth_vars, ar) for axiom in levels[name.lower()]]
    )


def synthesize(scope, templates, *constraints):
    synth_vars = SynthVars.from_spec(scope, templates)
    s = Solver()
    s.add(TemplateSemantics(scope, synth_vars, templates))
    s.add(NoEmptyTransactions(scope, synth_vars))
    for constraint in constraints:
        s.add(constraint(scope, synth_vars))

    if s.check() == unsat:
        return None
    return synth_vars.history(scope, s.model()), s.model()
