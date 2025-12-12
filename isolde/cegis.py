from z3 import Not, Solver, unsat

from isolde.check import check, print_solution
from isolde.synthesize import NoEmptyTransactions, SynthVars, TemplateSemantics


def synthesize(scope, templates, pos, neg):
    synth_vars = SynthVars.from_spec(scope, templates)
    s = Solver()
    s.add(TemplateSemantics(scope, synth_vars, templates))
    s.add(NoEmptyTransactions(scope, synth_vars))
    s.add(pos(scope, synth_vars))
    s.add(Not(neg[0](scope, synth_vars)))

    if s.check() == unsat:
        return None

    cand_history = synth_vars.history(scope, s.model())
    print(cand_history)
    check_result = check(cand_history, neg[1])
    while check_result != False:
        check_vars, cex_model = check_result
        print("cex:")
        print_solution(cand_history, check_vars, cex_model)
        cex_ar = check_vars.get_ar(cex_model)
        cex_vis = check_vars.get_vis(cex_model, cex_ar)
        print(cex_vis)
        s.add(Not(neg[0](scope, synth_vars.with_fixed_vis(cex_vis), cex_ar)))
        if s.check() == unsat:
            return None
        cand_history = synth_vars.history(scope, s.model())
        print("candidate:")
        print(cand_history)
        check_result = check(cand_history, neg[1])

    return synth_vars.history(scope, s.model()), s.model()
