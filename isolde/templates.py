from abc import ABC, abstractmethod

from z3 import And, Int


class Template:
    def __init__(self, name, inputs, reads, writes, constraints) -> None:
        self.name = name
        self.inputs = inputs
        self.reads = reads
        self.writes = writes
        self.constraints = constraints

    def formula(self, txn_id, keys, reads, writes):
        axioms = []
        vars = {input: Int(f"{input}_{txn_id}") for input in self.inputs}
        for key in keys:
            if key in self.reads:
                axioms.append(reads[(txn_id, key)].present())
                vars[self.reads[key]] = reads[(txn_id, key)].val
            else:
                axioms.append(reads[(txn_id, key)].empty())
        decoded_writes = self.writes(vars)
        for key in keys:
            if key in decoded_writes:
                axioms.append(writes[(txn_id, key)].present())
                axioms.append(writes[(txn_id, key)].equals(decoded_writes[key]))
            else:
                axioms.append(writes[(txn_id, key)].empty())
        for constraint in self.constraints(vars):
            axioms.append(constraint)
        return And(axioms), vars


name, id = "withdrawal", 1
inputs = ["amount"]
reads = {"acc": "t"}
writes = lambda vars: {"acc": vars["t"] - vars["amount"]}
constraints = lambda vars: [vars["t"] >= vars["amount"], vars["amount"] > 0]

withdrawal1 = Template((name, id), inputs, reads, writes, constraints)

name, id = "withdrawal", 2
inputs = ["amount"]
reads = {"acc": "t"}
writes = lambda _: {}
constraints = lambda vars: [vars["t"] < vars["amount"], vars["amount"] > 0]

withdrawal2 = Template((name, id), inputs, reads, writes, constraints)

name, id = "deposit", 1
inputs = ["amount"]
reads = {"acc": "t"}
writes = lambda vars: {"acc": vars["t"] + vars["amount"]}
constraints = lambda vars: [vars["amount"] > 0]

deposit1 = Template((name, id), inputs, reads, writes, constraints)
