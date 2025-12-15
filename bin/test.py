from analysis.cfg import build_cfgs, string_of_cfg
from isolde.better_synthesize import ExternalConsistency, Scope, get_level
from isolde.better_templates import Path, Template
from isolde.cegis import synthesize
from isolde.check import serializability
from languages.three_txn_addr import parse_three_addr_file, string_of_program

# program = parse_three_addr_file("tests/inputs/bank.w3a")
# print(string_of_program(program))
# cfgs = build_cfgs(program)
# all_templates = []
# for txn in cfgs:
#    txn_templates = build_templates(txn, *cfgs[txn])
#    all_templates.extend(txn_templates)

# withdrawal1
reads = [0]
writes = {0: lambda vars: (vars[0] - vars["amount"])}
constraints = [
    lambda vars: (vars[0] >= vars["amount"]),
    lambda vars: (vars["amount"] > 0),
]
withdrawal1 = Path(reads, writes, constraints)

# withdrawal2
reads = [0]
writes = {}
constraints = [
    lambda vars: (vars[0] < vars["amount"]),
    lambda vars: (vars["amount"] > 0),
]
withdrawal2 = Path(reads, writes, constraints)

withdrawal = Template("withdrawal", ["amount"], [withdrawal1, withdrawal2])

reads = [0]
writes = {0: lambda vars: vars[0] + vars["amount"]}
constraints = [lambda vars: vars["amount"] > 0]
deposit = Template("deposit", ["amount"], [Path(reads, writes, constraints)])

# transfer1
reads = [0]
writes = {}
constraints = [
    lambda vars: (vars[0] < vars["amount"]),
    lambda vars: (vars["amount"] > 0),
]
transfer1 = Path(reads, writes, constraints)

# transfer2
reads = [0, 1]
writes = {
    0: lambda vars: (vars[0] - vars["amount"]),
    1: lambda vars: (vars[1] + vars["amount"]),
}
constraints = [
    lambda vars: (vars[0] >= vars["amount"]),
    lambda vars: (vars["amount"] > 0),
]
transfer2 = Path(reads, writes, constraints)
transfer = Template("transfer", ["amount"], [transfer1, transfer2])

functions = [withdrawal, deposit, transfer]

scope = Scope(3, [0, 1])
sol = synthesize(
    scope,
    functions,
    get_level("RA"),
    (get_level("Ser"), serializability),
)

if sol == None:
    print("unsat")
else:
    vars, model = sol
    vars.print_execution(scope, functions, model)
