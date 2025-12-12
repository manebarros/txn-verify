from abc import ABC, abstractmethod
from typing import List

from z3 import And, Int

from analysis.cfg import CFG, EdgeType
from languages.three_txn_addr import (
    ConstAssign,
    Goto,
    Halt,
    IfGoto,
    Op,
    OpAssign,
    Opr,
    ReadAssign,
    VarAssign,
    Write,
)


class Template:
    def __init__(self, name, inputs, reads, writes, constraints):
        self.name = name
        self.inputs = inputs
        self.reads = reads
        self.writes = writes
        self.constraints = constraints

    def __str__(self) -> str:
        vars = {input: Int(f"{input}") for input in self.inputs}
        for obj in self.reads:
            vars[obj] = Int(f"read_from_{obj}")
        return f"""=== Template {self.name} ===
  Inputs: {self.inputs}
  Reads: {self.reads}
  Writes: { { obj:rel_exp(vars) for (obj, rel_exp) in self.writes.items() } }
  Constraints: { [ rel_exp(vars) for rel_exp in self.constraints ] }
        """

    def formula(self, txn_id, keys, read_vars, write_vars, input_vars):
        axioms = []
        vars = dict(input_vars)
        for key in keys:
            if key in self.reads:
                axioms.append(read_vars[(txn_id, key)].present())
                vars[key] = read_vars[(txn_id, key)].val
            else:
                axioms.append(read_vars[(txn_id, key)].empty())
        for key in keys:
            if key in self.writes:
                axioms.append(write_vars[(txn_id, key)].present())
                axioms.append(write_vars[(txn_id, key)].equals(self.writes[key](vars)))
            else:
                axioms.append(write_vars[(txn_id, key)].empty())
        for constraint in self.constraints:
            axioms.append(constraint(vars))
        return And(axioms)


def process_node(
    txn_name: str,
    parameter: str,
    line: int,
    cfg: CFG,
    reads,
    writes,
    var_state,
    constraints,
) -> List[Template]:
    instr = cfg.nodes[line]

    # Halt instruction
    if isinstance(instr, Halt):
        return [Template(txn_name, [parameter], reads, writes, constraints)]

    # Branching instruction
    if isinstance(instr, IfGoto):
        templates = []
        for succ, edge_type in cfg.outgoing(line):
            new_constraints = list(constraints)
            if edge_type == EdgeType.COND_T:
                if instr.op == Opr.LT:
                    new_constraints.append(lambda vars: var_state[instr.var](vars) < 0)
                else:
                    new_constraints.append(lambda vars: var_state[instr.var](vars) == 0)
            else:
                if instr.op == Opr.LT:
                    new_constraints.append(lambda vars: var_state[instr.var](vars) >= 0)
                else:
                    new_constraints.append(lambda vars: var_state[instr.var](vars) != 0)
            templates.extend(
                process_node(
                    txn_name,
                    parameter,
                    succ,
                    cfg,
                    list(reads),
                    dict(writes),
                    dict(var_state),
                    new_constraints,
                )
            )
        return templates

    if isinstance(instr, ConstAssign):
        var_state[instr.var] = lambda _: instr.value

    elif isinstance(instr, VarAssign):
        var_state[instr.var] = lambda vars: var_state[instr.source](vars)

    elif isinstance(instr, OpAssign):
        lexp = var_state[instr.left]
        rexp = var_state[instr.right]
        match instr.op:
            case Op.ADD:
                var_state[instr.var] = lambda vars: lexp(vars) + rexp(vars)
            case Op.SUB:
                var_state[instr.var] = lambda vars: lexp(vars) - rexp(vars)
            case Op.MUL:
                var_state[instr.var] = lambda vars: lexp(vars) * rexp(vars)
            case Op.DIV:
                var_state[instr.var] = lambda vars: lexp(vars) / rexp(vars)
    elif isinstance(instr, ReadAssign):
        reads.append(instr.obj)
        var_state[instr.var] = lambda vars: vars[instr.obj]
    elif isinstance(instr, Write):
        writes[instr.obj] = var_state[instr.var]
    else:
        pass

    return process_node(
        txn_name,
        parameter,
        cfg.successors(line)[0],
        cfg,
        reads,
        writes,
        var_state,
        constraints,
    )


def build_templates(txn_name: str, txn_parameter: str, cfg: CFG) -> List[Template]:
    return process_node(
        txn_name,
        txn_parameter,
        cfg.entry_nodes()[0],
        cfg,
        [],
        {},
        {txn_parameter: (lambda vars: vars[txn_parameter])},
        [],
    )


def build_all_templates(cfgs) -> List[Template]:
    templates = []
    for txn in cfgs:
        txn_templates = build_templates(txn, *cfgs[txn])
        for template in txn_templates:
            templates.append(template)
    return templates


name, id = "withdrawal", 1
inputs = ["amount"]
reads = [0]
writes = {0: lambda vars: (vars[0] - vars["amount"])}
constraints = [
    lambda vars: (vars[0] >= vars["amount"]),
    lambda vars: (vars["amount"] > 0),
]
withdrawal1 = Template((name, id), inputs, reads, writes, constraints)

name, id = "withdrawal", 2
inputs = ["amount"]
reads = [0]
writes = {}
constraints = [
    lambda vars: (vars[0] < vars["amount"]),
    lambda vars: (vars["amount"] > 0),
]
withdrawal2 = Template((name, id), inputs, reads, writes, constraints)

name, id = "deposit", 1
inputs = ["amount"]
reads = [0]
writes = {0: lambda vars: vars[0] + vars["amount"]}
constraints = [lambda vars: vars["amount"] > 0]
deposit1 = Template((name, id), inputs, reads, writes, constraints)

print(deposit1)
print(withdrawal1)
print(withdrawal2)
