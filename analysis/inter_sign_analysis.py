"""Interprocedural Sign Analysis Implementation."""

from typing import Dict, Any
from analysis.context import Context
from analysis.interprocedural_analysis import InterproceduralAnalysis
from analysis.sign_analysis import SignAnalysis, SignDomain
from analysis.dataflow_analysis import DataflowAnalysis
from analysis.cfg import build_cfg, get_function_variables
from languages.three_addr import Program, Return, FunctionDeclaration, FunctionCall


class InterSignAnalysis(InterproceduralAnalysis):
    """Context-sensitive interprocedural sign analysis using call strings."""

    def __init__(self, program: Program):
        """Initialize interprocedural sign analysis."""
        super().__init__(program)

    def create_analysis_instance(
        self, context: Context, input_state: Dict[str, Any]
    ) -> DataflowAnalysis:
        """Create a sign analysis instance configured for interprocedural analysis."""
        return SignAnalysis(
            context=context, input_state=input_state, interprocedural_analysis=self
        )

    def initial_input_state(self, context: Context) -> Dict[str, Any]:
        """Get the initial input state for a function in the given context."""
        # Get all variables in the function and initialize to TOP (unknown)
        function_listing = self.program[context.function_name]
        variables = get_function_variables(function_listing)
        return {var: SignDomain.TOP for var in variables}

    def initial_output_state(self, context: Context) -> Dict[str, Any]:
        """Get the initial output state for a function in the given context."""
        # Get all variables in the function and initialize to BOT (uninitialized)
        function_listing = self.program[context.function_name]
        variables = get_function_variables(function_listing)
        variables.add("$result")
        return {var: SignDomain.BOT for var in variables}

    def join_state(
        self, existing_input: Dict[str, Any], new_input: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Join new input with existing input state using sign domain lattice."""
        result = dict(existing_input)

        # Create a temporary SignAnalysis instance for join operations
        temp_analysis = SignAnalysis()

        # Join all variables from new_input
        for var, new_value in new_input.items():
            old_value = existing_input.get(var, SignDomain.BOT)
            joined_value = temp_analysis.join_values(old_value, new_value)
            result[var] = joined_value

        return result

    def is_more_precise_or_equal(
        self, input1: Dict[str, Any], input2: Dict[str, Any]
    ) -> bool:
        """Check if input1 is more precise than or equal to input2 using sign domain lattice."""
        for var in input1:
            val1 = input1[var]
            val2 = input2[var]

            # Check lattice ordering: val1 ⊑ val2
            if val1 == val2:
                continue
            elif val1 == SignDomain.BOT:  # BOT is bottom of lattice
                continue
            elif val2 == SignDomain.TOP:  # TOP is top of lattice
                continue
            else:
                return False

        return True

    def report_warnings(self, summaries: Dict[Context, Any]) -> None:
        """Report analysis-specific warnings and results."""
        print("\n# INTERPROCEDURAL SIGN ANALYSIS RESULTS:")

        # Report function summaries
        for context, summary in summaries.items():
            print(f"Function {context.function_name} in context {context}:")
            input_str = ", ".join(
                f"{k}={v}" for k, v in sorted(summary.input_state.items())
            )
            print(f"  Input:  {input_str}")
            output_str = ", ".join(
                f"{k}={v}" for k, v in sorted(summary.output_state.items())
            )
            print(f"  Output: {output_str}")
            print()
