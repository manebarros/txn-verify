from dataclasses import dataclass
from itertools import product
from typing import Dict, List, Set, Tuple

from z3 import And, AtMost, Bool, BoolRef, Implies, Int, Not, Or, Solver, is_true, unsat

from isolde.better_synthesize import Scope, SynthVars
from isolde.data import History, Transaction
from isolde.symtxn import Const, KeyParam, SymTxn, ValParam, Var, Z3IntVar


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
