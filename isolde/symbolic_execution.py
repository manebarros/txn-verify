from typing import List

from analysis.cfg import CFG, EdgeType
from isolde.better_templates import Path, Template
from languages.three_txn_addr import (
    ConstAssign,
    Halt,
    IfGoto,
    Op,
    OpAssign,
    Opr,
    ReadAssign,
    VarAssign,
    Write,
)


def process_node(
    line: int,
    cfg: CFG,
    reads,
    writes,
    var_state,
    constraints,
) -> List[Path]:
    instr = cfg.nodes[line]

    # Halt instruction
    if isinstance(instr, Halt):
        return [Path(reads, writes, constraints)]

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
        cfg.successors(line)[0],
        cfg,
        reads,
        writes,
        var_state,
        constraints,
    )


def build_all_templates(cfgs) -> List[Template]:
    templates = []
    for txn in cfgs:
        param, cfg = cfgs[txn]
        paths = process_node(
            cfg.entry_nodes()[0],
            cfg,
            [],
            {},
            {param: (lambda vars: vars[param])},
            [],
        )
        templates.append(Template(txn, [param], paths))
    return templates


def build_symtxn(cfg):
    pass
