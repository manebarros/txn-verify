from analysis.cfg import build_cfgs, string_of_cfg
from isolde.templates import build_templates
from languages.three_txn_addr import parse_three_addr_file, string_of_program

program = parse_three_addr_file("tests/inputs/bank.w3a")
print(string_of_program(program))
cfgs = build_cfgs(program)
for txn in cfgs:
    # print(txn, cfgs[txn][0])
    # print(string_of_cfg(cfgs[txn][1]))
    print("templates:")
    txn_templates = build_templates(txn, *cfgs[txn])
    for template in txn_templates:
        print(template)
