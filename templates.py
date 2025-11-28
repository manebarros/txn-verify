from abc import ABC, abstractmethod

from z3 import And


class Template:
    def __init__(self, inputs, reads, writes, constraints) -> None:
        self.inputs = inputs
        self.reads = reads
        self.writes = writes
        self.constraints = constraints

    def formula(self, txn_id, reads, writes):
        axioms = []
        vars = {input: f"{input}_{txn_id}" for input in self.inputs}
        for key in reads:
            if key in self.reads:
                axioms.append(reads[key].present())
                vars[self.reads[key]] = reads[key]
            else:
                axioms.append(reads[key].empty())
        decoded_writes = self.writes(vars)
        for key in writes:
            if key in decoded_writes:
                axioms.append(writes[key].present())
                axioms.append(writes[key].value() == decoded_writes[key])
            else:
                axioms.append(writes[key].empty())
        for constraint in self.constraints(vars):
            axioms.append(constraint)
        return And(axioms)


inputs = ["amount"]
reads = {"acc": "t"}
writes = lambda vars: {"acc": vars["t"] - vars["amount"]}
constraints = lambda vars: [vars["t"] >= vars["amount"]]

withdrawal1 = Template(inputs, reads, writes, constraints)

inputs = ["amount"]
reads = {"acc": "t"}
writes = lambda vars: {}
constraints = lambda vars: [vars["t"] < vars["amount"]]

withdrawal2 = Template(inputs, reads, writes, constraints)

# deposit
inputs = ["amount"]
reads = {"acc": "t"}
writes = lambda vars: {"acc": vars["t"] + vars["amount"]}
constraints = lambda vars: []

deposit1 = Template(inputs, reads, writes, constraints)
