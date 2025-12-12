import isolde.synthesize as synth
from analysis.cfg import build_cfgs, string_of_cfg
from isolde import templates
from isolde.cegis import synthesize
from isolde.check import serializability
from isolde.synthesize import ExternalConsistency, Scope, get_level
from isolde.templates import build_templates, deposit1, withdrawal1, withdrawal2
from languages.three_txn_addr import parse_three_addr_file, string_of_program

program = parse_three_addr_file("tests/inputs/bank.w3a")
print(string_of_program(program))
cfgs = build_cfgs(program)
all_templates = []
for txn in cfgs:
    txn_templates = build_templates(txn, *cfgs[txn])
    all_templates.extend(txn_templates)

print(
    synthesize(
        Scope(2, [0]),
        all_templates,
        get_level("PSI"),
        (get_level("Ser"), serializability),
    )[0]
)
