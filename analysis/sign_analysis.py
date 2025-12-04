"""Sign Analysis."""

from enum import Enum, auto
from typing import Dict
from analysis.cfg import EdgeType
from analysis.context import Context
from analysis.dataflow_analysis import ForwardFlowAnalysis, State
from analysis.interprocedural_analysis import InterproceduralAnalysis
from languages.three_addr import (
    Instruction,
    ConstAssign,
    Return,
    VarAssign,
    OpAssign,
    IfGoto,
    Print,
    Halt,
    FunctionCall,
    Op,
    Opr,
)

# Type for sign analysis results
SignAnalysisState = Dict[
    str, "SignDomain"
]  # Mapping of variable names to their sign domain values
SignAnalysisResults = Dict[int, Dict[str, "SignDomain"]]


class SignDomain(Enum):
    """Abstract domain for sign analysis.
    
    Forms a lattice:
    
           TOP
          / | \\
       NEG  ZERO POS
          \\ | /
           BOT
    """

    TOP = auto()  # Unknown sign (⊤)
    NEG = auto()  # Negative
    ZERO = auto()  # Zero
    POS = auto()  # Positive
    BOT = auto()  # Bottom (unreachable/uninitialized) (⊥)

    def __str__(self):
        return {
            SignDomain.TOP: "Top",
            SignDomain.NEG: "Neg",
            SignDomain.ZERO: "Z",
            SignDomain.POS: "Pos",
            SignDomain.BOT: "Bot",
        }[self]


class SignAnalysis(ForwardFlowAnalysis):
    """Sign Analysis forward analysis."""

    def __init__(
        self,
        context=None,
        input_state: Dict[str, SignDomain] = None,
        interprocedural_analysis: InterproceduralAnalysis = None,
    ):
        super().__init__(context, input_state)
        self.steps = 0
        self.interprocedural_analysis = interprocedural_analysis

    def alpha(self, value: int) -> SignDomain:
        """Abstraction function: concrete integer -> sign domain.

        Args:
            value: A concrete integer value

        Returns:
            The corresponding abstract domain value:
            - Positive integers should map to SignDomain.POS
            - Zero should map to SignDomain.ZERO
            - Negative integers should map to SignDomain.NEG
        """
        if value > 0:
            return SignDomain.POS
        elif value == 0:
            return SignDomain.ZERO
        else:  # value < 0
            return SignDomain.NEG

    def join_values(self, v1: SignDomain, v2: SignDomain) -> SignDomain:
        """Lattice join operation for sign domain values.
        
        The lattice structure is:
               TOP
              / | \\
           NEG  ZERO POS  
              \\ | /
               BOT
               
        Args:
            v1, v2: Two abstract domain values
            
        Returns:
            The least upper bound (join) of v1 and v2
        """
        # BOT is the bottom element
        if v1 == SignDomain.BOT:
            return v2
        if v2 == SignDomain.BOT:
            return v1

        # TOP is the top element
        if v1 == SignDomain.TOP or v2 == SignDomain.TOP:
            return SignDomain.TOP

        # Same elements
        if v1 == v2:
            return v1

        # Different non-bottom, non-top elements
        # Any combination of NEG, ZERO, POS that are different results in TOP
        return SignDomain.TOP

    def join_states(
        self, s0: SignAnalysisState, s1: SignAnalysisState
    ) -> SignAnalysisState:
        """Join two program states.

        Default implementation joins states by taking the union of variables
        and joining their values. Variables present in only one state are
        copied directly to the result.

        Args:
            s0, s2: Two program states

        Returns:
            The joined state
        """
        result = {}

        # Copy all variables from s0
        for var, val in s0.items():
            if var in s1:
                # Variable exists in both states - join the values
                result[var] = self.join_values(val, s1[var])
            else:
                # Variable only exists in s0 - copy it
                result[var] = val

        # Copy variables that only exist in s1
        for var, val in s1.items():
            if var not in s0:
                result[var] = val

        return result

    def forward_flow(
        self, instruction: Instruction, input_state: State, edge_type: EdgeType
    ) -> State:
        """Flow function for sign analysis.

        Args:
            instruction: The instruction to process
            input_state: The input program state
            edge_type: The type of CFG edge (DIRECT, COND_T, COND_F)

        Returns:
            The output program state after executing the instruction
        """
        # TODO: Implement forward flow function
        raise NotImplementedError("Students must implement forward_flow method")

    def initial_state(self, cfg) -> State:
        """Return the initial state for sign analysis.

        For entry points: all variables should be TOP (unknown).
        For interprocedural analysis: use the provided input_state.
        For other nodes: all variables should be BOT (uninitialized).
        """
        # Get all variables in the program
        all_vars = cfg.all_variables()

        # If we have input_state from interprocedural analysis, use it
        if self.input_state:
            # Start with input state and fill in missing variables
            initial = dict(self.input_state)
            for var in all_vars:
                if var not in initial:
                    initial[var] = SignDomain.TOP
            return initial

        # Initialize all variables to TOP (unknown sign)
        return {var: SignDomain.TOP for var in all_vars}

    def bottom_state(self, cfg) -> State:
        """Return a state with all variables set to BOT."""
        all_vars = cfg.all_variables()
        return {var: SignDomain.BOT for var in all_vars}

    def string_of_state(self, state: State) -> str:
        """Convert state to string representation."""
        if not state:
            return "[ ]"

        items = []
        for var in sorted(state.keys()):
            items.append(f"{var} = {state[var]}")
        return f"[ {'; '.join(items)}; ]"

    def process_results(self, cfg, results: SignAnalysisResults):
        """Process sign analysis results to detect division by zero errors and unreachable branches."""

        print(f"# ALGORITHM RAN IN: {self.steps} steps")
        print()

        lines = ["Sign analysis state (mapping of variables) before each line: "]
        for lineno in sorted(results.keys()):
            state = results[lineno]
            state_str = self.string_of_state(state)
            lines.append(f"{lineno}: {state_str}")
        print("\n".join(lines))

        errors = []
        warnings = []
        unreachable_branches = []

        for lineno in sorted(results.keys()):
            instruction = cfg.nodes[lineno]
            input_state = results[lineno]

            # Check for division by zero in OpAssign instructions
            if isinstance(instruction, OpAssign) and instruction.op == Op.DIV:
                right_var = instruction.right

                if right_var in input_state:
                    right_val = input_state[right_var]

                    if right_val == SignDomain.ZERO:
                        errors.append(
                            f"Line {lineno}: Division by zero error - variable '{right_var}' is definitely zero"
                        )
                    elif right_val == SignDomain.TOP:
                        warnings.append(
                            f"Line {lineno}: Potential division by zero - variable '{right_var}' may be zero"
                        )
                else:
                    # Variable not in state means it's BOT (uninitialized)
                    errors.append(
                        f"Line {lineno}: Division by uninitialized variable '{right_var}'"
                    )

            # Check for unreachable branches in IfGoto instructions
            elif isinstance(instruction, IfGoto):
                from languages.three_addr import Opr

                var_val = input_state.get(instruction.var, SignDomain.BOT)

                if var_val != SignDomain.BOT and var_val != SignDomain.TOP:
                    # We have precise sign information
                    if instruction.op == Opr.LT:  # if x < 0
                        if var_val == SignDomain.POS:
                            # x is positive, so x < 0 is always false
                            unreachable_branches.append(
                                f"Line {lineno}: True branch never taken - '{instruction.var}' is positive, so '{instruction.var} < 0' is always false"
                            )
                        elif var_val == SignDomain.ZERO:
                            # x is zero, so x < 0 is always false
                            unreachable_branches.append(
                                f"Line {lineno}: True branch never taken - '{instruction.var}' is zero, so '{instruction.var} < 0' is always false"
                            )
                        elif var_val == SignDomain.NEG:
                            # x is negative, so x < 0 is always true
                            unreachable_branches.append(
                                f"Line {lineno}: False branch never taken - '{instruction.var}' is negative, so '{instruction.var} < 0' is always true"
                            )

                    elif instruction.op == Opr.EQ:  # if x = 0
                        if var_val == SignDomain.POS:
                            # x is positive, so x = 0 is always false
                            unreachable_branches.append(
                                f"Line {lineno}: True branch never taken - '{instruction.var}' is positive, so '{instruction.var} = 0' is always false"
                            )
                        elif var_val == SignDomain.NEG:
                            # x is negative, so x = 0 is always false
                            unreachable_branches.append(
                                f"Line {lineno}: True branch never taken - '{instruction.var}' is negative, so '{instruction.var} = 0' is always false"
                            )
                        elif var_val == SignDomain.ZERO:
                            # x is zero, so x = 0 is always true
                            unreachable_branches.append(
                                f"Line {lineno}: False branch never taken - '{instruction.var}' is zero, so '{instruction.var} = 0' is always true"
                            )

        # Print results
        if errors:
            print("\n🚫 ERRORS:")
            for error in errors:
                print(f"  {error}")

        if warnings:
            print("\n⚠️  WARNINGS:")
            for warning in warnings:
                print(f"  {warning}")

        if unreachable_branches:
            print("\n🚷 UNREACHABLE BRANCHES:")
            for branch in unreachable_branches:
                print(f"  {branch}")

        if not errors and not warnings and not unreachable_branches:
            print("\n✅ No issues detected.")
