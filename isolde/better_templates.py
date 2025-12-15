from z3 import Int


class Path:
    def __init__(self, reads, writes, constraints):
        self.reads = reads
        self.writes = writes
        self.constraints = constraints

    def show(self, input_vars) -> str:
        vars = dict(input_vars)
        for obj in self.reads:
            vars[obj] = Int(f"read_from_{obj}")
        return f""" Reads: {self.reads}
Writes: { { obj:rel_exp(vars) for (obj, rel_exp) in self.writes.items() } }
Constraints: { [ rel_exp(vars) for rel_exp in self.constraints ] }
"""


class Template:
    def __init__(self, name, inputs, paths):
        self.name = name
        self.inputs = inputs
        self.paths = paths

    def __str__(self) -> str:
        vars = {input: Int(f"{input}") for input in self.inputs}
        intro = f"Paths for `{self.name}({", ".join(self.inputs)})`\n"
        for path in self.paths:
            intro = intro + f"=== {path.show(vars)} ===\n\n"
        return intro


# name, id = "withdrawal", 1
# inputs = ["amount"]
# reads = [0]
# writes = {0: lambda vars: (vars[0] - vars["amount"])}
# constraints = [
#    lambda vars: (vars[0] >= vars["amount"]),
#    lambda vars: (vars["amount"] > 0),
# ]
# withdrawal1 = Template((name, id), inputs, reads, writes, constraints)
#
# name, id = "withdrawal", 2
# inputs = ["amount"]
# reads = [0]
# writes = {}
# constraints = [
#    lambda vars: (vars[0] < vars["amount"]),
#    lambda vars: (vars["amount"] > 0),
# ]
# withdrawal2 = Template((name, id), inputs, reads, writes, constraints)
#
# name, id = "deposit", 1
# inputs = ["amount"]
# reads = [0]
# writes = {0: lambda vars: vars[0] + vars["amount"]}
# constraints = [lambda vars: vars["amount"] > 0]
# deposit1 = Template((name, id), inputs, reads, writes, constraints)
