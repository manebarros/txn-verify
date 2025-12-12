from analysis.cfg import build_cfgs, string_of_cfg
from isolde import templates
from isolde.cegis import synthesize
from isolde.check import serializability
from isolde.synthesize import ExternalConsistency, Scope, synth_ser
from isolde.templates import build_templates, deposit1, withdrawal1, withdrawal2
from languages.three_txn_addr import parse_three_addr_file, string_of_program

# program = parse_three_addr_file("tests/inputs/bank.w3a")
# print(string_of_program(program))
# cfgs = build_cfgs(program)
# for txn in cfgs:
#    # print(txn, cfgs[txn][0])
#    # print(string_of_cfg(cfgs[txn][1]))
#    print("templates:")
#    txn_templates = build_templates(txn, *cfgs[txn])
#    for template in txn_templates:
#        print(template)


print(
    synthesize(
        Scope(2, [0]),
        [deposit1, withdrawal1, withdrawal2],
        ExternalConsistency,
        (synth_ser, serializability),
    )[0]
)
