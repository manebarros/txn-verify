import itertools

from z3 import *

from templates import Template, deposit1, withdrawal1, withdrawal2

Scope = (4, 2, 2)
Trans = list(range(0, Scope[0]))
# Objs = "abcdefghijklmnopqrstuvwxyz"[: Scope[1]]
Objs = ["acc", "amount"]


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


def NoEmptyTransactions(writes, reads):
    return And(
        [
            Or([Or([writes[t, o].present(), reads[t, o].present()]) for o in Objs])
            for t in Trans
        ]
    )


def TemplateSemantics(writes, reads, template_vars, templates):
    axioms = []

    for t in Trans:
        axioms.append(
            AtMost(*[template_vars[(t, i)] for i, _ in enumerate(templates)], 1)
        )
        axioms.append(Or([template_vars[(t, i)] for i, _ in enumerate(templates)]))
        for i, template in enumerate(templates):
            axioms.append(
                Implies(template_vars[(t, i)], template.formula(t, Objs, reads, writes))
            )
    return And(axioms)


def ExternalConsistency(writes, reads, vis):
    axioms = []
    for t, o in itertools.product(Trans, Objs):
        axioms.append(
            Implies(
                reads[(t, o)].present(),
                Or(
                    And(
                        reads[(t, o)].equals(0),
                        And(
                            [
                                Implies(vis[(u, t)], writes[(u, o)].empty())
                                for u in Trans[0:t]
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
                                        for w in Trans[u + 1 : t]
                                    ]
                                ),
                            )
                            for u in Trans[0:t]
                        ]
                    ),
                ),
            )
        )

    return And(axioms)


def print_history(candidate, writes, reads):
    for t in Trans:
        print(f"t{t} : ", end="")
        for o in Objs:
            maybe_val = reads[(t, o)]
            if candidate[maybe_val.is_present]:
                print(f"r({o}, {candidate[maybe_val.val]})", end=" ")
        for o in Objs:
            maybe_val = writes[(t, o)]
            if candidate[maybe_val.is_present]:
                print(f"w({o}, {candidate[maybe_val.val]})", end=" ")
        print()


def print_execution(model, writes, reads, vis):
    print_history(model, writes, reads)
    print("\nVis:")
    for ti in Trans:
        for tj in Trans[ti + 1 :]:
            var = vis[(ti, tj)]
            if model[var] != None and is_true(model[var]):
                print(f"t{ti} -> t{tj}")


def synthesize(spec):
    writes = {}
    for t, o in itertools.product(Trans, Objs):
        writes[(t, o)] = MaybeInt(f"writes_t{t}_{o}")
    reads = {}
    for t, o in itertools.product(Trans, Objs):
        reads[(t, o)] = MaybeInt(f"reads_t{t}_{o}")
    vis = {}
    for ti in Trans:
        for tj in Trans[ti + 1 :]:
            vis[(ti, tj)] = Bool(f"vis_t{ti}_t{tj}")
    s = Solver()
    s.add(NoEmptyTransactions(writes, reads))
    s.add(ExternalConsistency(writes, reads, vis))
    s.add(Ser(writes, reads, vis))
    if s.check() == unsat:
        print("Not possible to synthesize history")
        exit()
    history = s.model()
    print_execution(history, writes, reads, vis)


def synthesize(spec, templates):
    template_vars = {}
    for t in Trans:
        for i, _ in enumerate(templates):
            template_vars[(t, i)] = Bool(f"t{t} uses template {i}")
    writes = {}
    for t, o in itertools.product(Trans, Objs):
        writes[(t, o)] = MaybeInt(f"writes_t{t}_{o}")
    reads = {}
    for t, o in itertools.product(Trans, Objs):
        reads[(t, o)] = MaybeInt(f"reads_t{t}_{o}")
    vis = {}
    for ti in Trans:
        for tj in Trans[ti + 1 :]:
            vis[(ti, tj)] = Bool(f"vis_t{ti}_t{tj}")
    s = Solver()
    s.add(TemplateSemantics(writes, reads, template_vars, templates))
    s.add(NoEmptyTransactions(writes, reads))
    s.add(ExternalConsistency(writes, reads, vis))
    s.add(Ser(writes, reads, vis))
    if s.check() == unsat:
        print("Not possible to synthesize history")
        exit()
    history = s.model()
    print_execution(history, writes, reads, vis)


def Trivial(writes, reads, vis):
    return BoolVal(True)


def Impossible(writes, reads, ar, vis):
    return BoolVal(False)


def NoConflict(writes, reads, ar, vis):
    return And(
        [
            Implies(
                And(project(writes, t1, x), project(writes, t2, x)),
                Or(vis[(t1, t2)], vis[(t2, t1)]),
            )
            for t1, t2, x in itertools.product(Trans, Trans, Objs)
            if t1 != t2
        ]
    )


def TransVis(writes, reads, ar, vis):
    return And(
        [
            Implies(And(vis[(t1, t2)], vis[(t2, t3)]), vis[(t1, t3)])
            for t1, t2, t3 in itertools.product(Trans, Trans, Trans)
        ]
    )


def Prefix(writes, reads, ar, vis):
    return And(
        [
            Implies(And(ar[(t1, t2)], vis[(t2, t3)]), vis[(t1, t3)])
            for t1, t2, t3 in itertools.product(Trans, Trans, Trans)
        ]
    )


def Ser(writes, reads, vis):
    axioms = []
    for ti in Trans:
        for tj in Trans[ti + 1 :]:
            axioms.append(vis[(ti, tj)])
    return And(axioms)


def PSI(writes, reads, ar, vis):
    return And(TransVis(writes, reads, ar, vis), NoConflict(writes, reads, ar, vis))


def SI(writes, reads, ar, vis):
    return And(Prefix(writes, reads, ar, vis), NoConflict(writes, reads, ar, vis))


synthesize(Trivial, [withdrawal1, withdrawal2, deposit1])
