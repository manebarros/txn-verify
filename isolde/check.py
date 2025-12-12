import itertools
from operator import itemgetter
from typing import List, Tuple

from z3 import (
    And,
    Bool,
    BoolVal,
    Distinct,
    Implies,
    Int,
    Not,
    Or,
    Solver,
    is_true,
    unsat,
)

from isolde.data import causality_violation, example_histories


def check(history, *constraints):
    check_vars = CheckVariables(history.txn_num())
    formula = check_vars.formula(history, constraints)
    s = Solver()
    s.add(formula)
    if s.check() == unsat:
        return False
    return check_vars, s.model()


class CheckVariables:
    def __init__(self, txn: int):
        self.ar = [Int(f"ar_score_t{i}") for i in range(txn)]
        self.vis = {
            (i, j): Bool(f"vis(t{i}, t{j})")
            for i in range(txn)
            for j in range(txn)
            if i != j
        }

    def formula(self, history, constraints):
        axioms = [base_constraints(self)]
        for constraint in constraints:
            axioms.append(constraint(history, self))
        return And(*axioms)

    def get_ar(self, model) -> List[int]:
        return list(
            sorted(
                range(len(self.ar)),
                key=lambda txn_id: model[self.ar[txn_id]].as_long(),
            )
        )

    def get_vis(self, model, ar):
        vis = {}
        for idx, ti in enumerate(ar):
            for tj in ar[idx + 1 :]:
                vis[(ti, tj)] = BoolVal(is_true(model[self.vis[(ti, tj)]]))
        return vis


def base_constraints(check_vars):
    ar_is_total_order = Distinct(*(check_vars.ar))
    vis_contained_in_ar = And(
        *[
            Implies(vis_i_j, check_vars.ar[i] < check_vars.ar[j])
            for (i, j), vis_i_j in check_vars.vis.items()
        ]
    )
    return And(ar_is_total_order, vis_contained_in_ar)


def external_consistency(history, check_vars):
    axioms = []
    for i, txn in enumerate(history.transactions):
        for obj in history.objects():
            if obj in txn.reads:
                f = Or(
                    *[
                        And(
                            check_vars.vis[(j, i)],
                            And(
                                *[
                                    Implies(
                                        And(
                                            check_vars.ar[k] > check_vars.ar[j],
                                            check_vars.ar[k] < check_vars.ar[i],
                                        ),
                                        Not(check_vars.vis[(k, i)]),
                                    )
                                    for k, yet_another_txn in enumerate(
                                        history.transactions
                                    )
                                    if k not in [i, j] and obj in yet_another_txn.writes
                                ]
                            ),
                        )
                        for j, other_txn in enumerate(history.transactions)
                        if i != j
                        and obj in other_txn.writes
                        and txn.reads[obj] == other_txn.writes[obj]
                    ]
                )

                if txn.reads[obj] == 0:
                    reads_from_initial = And(
                        *[
                            Not(check_vars.vis[(j, i)])
                            for j, other_txn in enumerate(history.transactions)
                            if i != j and obj in other_txn.writes
                        ]
                    )
                    f = Or(f, reads_from_initial)
                axioms.append(f)
    return And(axioms)


def trans_vis(history, check_vars):
    return And(
        *[
            Implies(
                And(check_vars.vis[(t1, t2)], check_vars.vis[(t2, t3)]),
                check_vars.vis[(t1, t3)],
            )
            for t1, t2, t3 in itertools.product(
                history.txn_ids(), history.txn_ids(), history.txn_ids()
            )
            if t1 != t2 and t2 != t3 and t1 != t3
        ]
    )


def prefix(h, check_vars):
    return And(
        *[
            Implies(
                And(check_vars.ar[t1] < check_vars.ar[t2], check_vars.vis[(t2, t3)]),
                check_vars.vis[(t1, t3)],
            )
            for t1, t2, t3 in itertools.product(h.txn_ids(), h.txn_ids(), h.txn_ids())
            if t1 != t2 and t2 != t3 and t1 != t3
        ]
    )


def no_conflict(h, check_vars):
    return And(
        *[
            Or(check_vars.vis[(t1, t2)], check_vars.vis[(t2, t1)])
            for t1 in h.txn_ids()
            for t2 in h.txn_ids()[t1 + 1 :]
            for x in h.objects()
            if x in h.transactions[t1].writes and x in h.transactions[t2].writes
        ]
    )


def total_vis(h, check_vars):
    return And(
        *[
            Or(check_vars.vis[(t1, t2)], check_vars.vis[(t2, t1)])
            for t1 in h.txn_ids()
            for t2 in h.txn_ids()[t1 + 1 :]
        ]
    )


def serializability(h, check_vars):
    return And(external_consistency(h, check_vars), total_vis(h, check_vars))


def print_solution(history, check_vars, model):
    ar = check_vars.get_ar(model)
    for txn_id in ar:
        print(f"T{txn_id} : {history.transactions[txn_id]}")
    print("\nVis:")
    for idx, ti in enumerate(ar):
        for tj in ar[idx + 1 :]:
            var = check_vars.vis[(ti, tj)]
            if model[var] != None and model[var]:
                print(f"t{ti} -> t{tj}")


levels = {
    "RA": [external_consistency],
    "CC": [external_consistency, trans_vis],
    "PSI": [external_consistency, trans_vis, no_conflict],
    "PC": [external_consistency, prefix],
    "SI": [external_consistency, prefix, no_conflict],
    "Ser": [external_consistency, total_vis],
}

if __name__ == "__main__":
    for name, history in example_histories:
        print(f"{name} is allowed under ", end="")
        levels_lst = []
        for level_name, constraints in levels.items():
            if check(history, *constraints) != False:
                levels_lst.append(level_name)
        print(", ".join(levels_lst))
