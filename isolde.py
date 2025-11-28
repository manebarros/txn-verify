import itertools

from z3 import *

Scope = (4, 2, 2)
Trans = list(range(0, Scope[0]))
Objs = "abcdefghijklmnopqrstuvwxyz"[: Scope[1]]

MaybeInt = Datatype("MaybeInt")
MaybeInt.declare("Nothing")
MaybeInt.declare("Just", ("value", IntSort()))
MaybeInt = MaybeInt.create()

Nothing = MaybeInt.Nothing
Just = MaybeInt.Just


def NoEmptyTransactions(writes, reads):
    return And(
        [
            Or([Or([writes[t, o] != Nothing, reads[t, o] != Nothing]) for o in Objs])
            for t in Trans
        ]
    )


def ExternalConsistency(writes, reads, vis):
    axioms = []
    for t, o in itertools.product(Trans, Objs):
        axioms.append(
            Implies(
                reads[(t, o)] != Nothing,
                Or(
                    And(
                        reads[(t, o)] == Just(0),
                        And(
                            [
                                Implies(vis[(u, t)], writes[(u, o)] == Nothing)
                                for u in Trans[0:t]
                            ]
                        ),
                    ),
                    Or(
                        [
                            And(
                                vis[(u, t)],
                                reads[(t, o)] == writes[(u, o)],
                                And(
                                    [
                                        Or(Not(vis[(w, t)]), writes[(w, o)] == Nothing)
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
            maybe_val = candidate[reads[(t, o)]]
            if maybe_val != None and maybe_val.decl().name() != "Nothing":
                print(f"r({o}, {maybe_val.arg(0)})", end=" ")
        for o in Objs:
            maybe_val = candidate[writes[(t, o)]]
            if maybe_val != None and maybe_val.decl().name() != "Nothing":
                print(f"w({o}, {maybe_val.arg(0)})", end=" ")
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
        writes[(t, o)] = Const(f"writes_t{t}_{o}", MaybeInt)
    reads = {}
    for t, o in itertools.product(Trans, Objs):
        reads[(t, o)] = Const(f"reads_t{t}_{o}", MaybeInt)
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


synthesize(Trivial)
