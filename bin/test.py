from isolde import examples
from isolde.axioms import get_level
from isolde.better_synthesize import Scope
from isolde.cegis import synthesize
from isolde.check import serializability

scope = Scope(2, {"x", "y", "z"})

txns = [examples.deposit, examples.transfer]

sol = synthesize(
    scope,
    txns,
    get_level("RA"),
    (get_level("Ser"), serializability),
)

if sol == None:
    print("unsat")
else:
    vars, model = sol
    vars.print_execution(scope, txns, model)
