from itertools import product
from typing import List

from z3 import And, AtMost, Bool, Implies, Int, Not, Or, Solver, is_true, unsat

from isolde.data import History, Transaction
from isolde.templates import Template


class Scope:
    transactions: int
    objects: List[int]  # will be strings in the future

    def __init__(self, transactions, objects):
        self.transactions = transactions
        self.objects = objects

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
            for i, _ in enumerate(templates):
                template_vars[(t, i)] = Bool(f"t{t} uses template {i}")

        # Parameter variables
        inputs = {}
        for txn in scope.txn_range():
            for tmp_idx, tmp in enumerate(templates):
                inputs[(txn, tmp_idx)] = {
                    input: Int(f"{input}_{txn}") for input in tmp.inputs
                }
        return cls(writes, reads, vis, template_vars, inputs)

    def with_fixed_vis(self, vis):
        return SynthVars(self.writes, self.reads, vis, self.templates, self.inputs)

    def print_history(self, scope, templates, model):
        for t in scope.txn_range():
            i, template = [
                (i, template)
                for i, template in enumerate(templates)
                if model[self.templates[(t, i)]]
            ][0]
            arguments = [model[self.inputs[(t, i)][input]] for input in template.inputs]
            print(
                f"t{t} ({template.name[0]}({', '.join([str(arg) for arg in arguments])})):\n\t",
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


class LabeledHistory:
    def __init__(self, history, labels):
        self.history = history
        self.labels = labels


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


def TemplateSemantics(scope: Scope, synth_vars: SynthVars, templates: List[Template]):
    axioms = []

    for t in scope.txn_range():
        axioms.append(
            AtMost(*[synth_vars.templates[(t, i)] for i, _ in enumerate(templates)], 1)
        )
        axioms.append(
            Or(*[synth_vars.templates[(t, i)] for i, _ in enumerate(templates)])
        )
        for i, template in enumerate(templates):
            formula = template.formula(
                t,
                scope.objects,
                synth_vars.reads,
                synth_vars.writes,
                synth_vars.inputs[(t, i)],
            )
            axioms.append(Implies(synth_vars.templates[(t, i)], formula))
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
    s.add(ExternalConsistency(scope, synth_vars))
    for constraint in constraints:
        s.add(constraint(scope, synth_vars))

    if s.check() == unsat:
        return None
    return synth_vars.history(scope, s.model()), s.model()
