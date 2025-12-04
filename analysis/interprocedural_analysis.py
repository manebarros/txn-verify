"""Interprocedural analysis framework."""

from abc import ABC, abstractmethod
from typing import Dict, Set, Optional, Any
from collections import defaultdict

from analysis.context import Context
from analysis.dataflow_analysis import Summary, DataflowAnalysis
from analysis.cfg import build_cfg
from languages.three_addr import Program, FunctionDeclaration


class InterproceduralAnalysis(ABC):
    """Base class for interprocedural dataflow analyses.

    This framework implements the tabulation algorithm for context-sensitive
    interprocedural analysis using call strings. It can be specialized for
    different analysis types (sign analysis, constant propagation, liveness).

    The algorithm maintains:
    - A worklist of contexts to analyze
    - A summary table mapping contexts to input/output states
    - A caller table tracking which contexts call which other contexts
    """

    def __init__(self, program: Program):
        """Initialize the interprocedural analysis.

        Args:
            program: The program to analyze
            intraprocedural_analysis_class: Class of the intraprocedural analysis
                                          (e.g., SignAnalysis, ConstantPropagation)
        """
        self.program = program

        # Tabulation algorithm data structures
        self.worklist: Set[Context] = set()
        self.analyzing: Set[Context] = set()  # Contexts currently being analyzed
        self.results: Dict[Context, Summary] = {}
        self.callers: Dict[Context, Set[Context]] = defaultdict(set)

        # Analysis statistics
        self.iterations = 0
        self.function_analyses = 0

    def analyze_program(self):
        """Main entry point for interprocedural analysis.

        This method implements the tabulation algorithm for context-sensitive
        interprocedural analysis.

        Returns:
            Dictionary mapping contexts to their analysis summaries
        """
        # TODO: Implement analyze_program method
        raise NotImplementedError("Students must implement analyze_program method")

    def analyze(self, context: Context, input_state: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze a single function in the given context.

        Args:
            context: The calling context for this function
            input_state: The input state for this analysis

        Returns:
            The output state from the analysis
        """
        # TODO: Implement analyze method
        raise NotImplementedError("Students must implement analyze method")

    def results_for(
        self, context: Context, input_state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Get or compute output state for the given context and input.

        This implements the resultsFor function from the interprocedural analysis
        pseudocode.

        Args:
            context: The calling context for the function
            input_state: The input state (parameter values)

        Returns:
            Output state for this context and input
        """
        # TODO: Implement results_for method
        raise NotImplementedError("Students must implement results_for method")

    def add_caller(self, callee_context: Context, caller_context: Context) -> None:
        """Record that caller_context calls callee_context.

        This is used to track dependencies for the worklist algorithm.
        When a callee's summary changes, we need to re-analyze all its callers.

        Args:
            callee_context: The context being called
            caller_context: The context making the call
        """
        self.callers[callee_context].add(caller_context)

    def reset_analysis(self) -> None:
        """Reset all analysis state for a fresh run."""
        self.worklist.clear()
        self.analyzing.clear()
        self.results.clear()
        self.callers.clear()
        self.iterations = 0
        self.function_analyses = 0

    def report_statistics(self) -> None:
        """Print analysis statistics."""
        print(f"# INTERPROCEDURAL ANALYSIS STATISTICS:")
        print(f"# Tabulation iterations: {self.iterations}")
        print(f"# Function analyses: {self.function_analyses}")
        print(f"# Unique contexts analyzed: {len(self.results)}")
        print(
            f"# Average analyses per context: {self.function_analyses / max(len(self.results), 1):.1f}"
        )

    # Abstract methods that subclasses must implement

    @abstractmethod
    def create_analysis_instance(
        self, context: Context, input_state: Dict[str, Any]
    ) -> DataflowAnalysis:
        """Create an intraprocedural analysis instance for the given context.

        The analysis instance should be configured to handle function calls
        by consulting this interprocedural analysis for summaries.

        Args:
            context: The calling context
            input_state: The input state for this analysis

        Returns:
            Configured intraprocedural analysis instance
        """
        pass

    @abstractmethod
    def initial_input_state(self, context: Context) -> Dict[str, Any]:
        """Get the initial input state for a function in the given context.

        Args:
            context: The calling context for the function

        Returns:
            Initial input state dictionary with all variables initialized
        """
        pass

    @abstractmethod
    def initial_output_state(self, context: Context) -> Dict[str, Any]:
        """Get the initial output state for a function in the given context.

        Args:
            context: The calling context for the function

        Returns:
            Initial output state dictionary with all variables initialized
        """
        pass

    @abstractmethod
    def join_state(
        self, existing_input: Dict[str, Any], new_input: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Join new input with existing input state.

        Args:
            existing_input: Current input state
            new_input: New input to join

        Returns:
            New joined state
        """
        pass

    @abstractmethod
    def is_more_precise_or_equal(
        self, input1: Dict[str, Any], input2: Dict[str, Any]
    ) -> bool:
        """Check if input1 is less precise than or equal to input2.

        This implements the lattice ordering check (input1 ⊑ input2).
        Used in resultsFor to determine if existing summaries can be reused.

        Args:
            input1: The input state to check
            input2: The reference input state

        Returns:
            True if input1 ⊑ input2 (input1 is less precise or equal)
        """
        pass

    def get_function_parameter_name(self, function_name: str) -> str:
        """Get the parameter name for a function.

        Args:
            function_name: Name of the function

        Returns:
            Parameter name, or "param" as default
        """
        # Look for FunctionDeclaration instruction
        function_listing = self.program[function_name]
        for instruction in function_listing.values():

            if isinstance(instruction, FunctionDeclaration):
                return instruction.parameter
