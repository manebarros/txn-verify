"""Base classes for dataflow analysis framework."""

from abc import ABC, abstractmethod
from typing import Any, Dict, TypeVar, Union
from collections import deque
from dataclasses import dataclass
from analysis.cfg import CFG, EdgeType

# Generic types for domain values and program states
DomainValue = TypeVar("DomainValue")
State = Dict[str, DomainValue]
# Union of all analysis result types (using forward references)
DFResults = Union[
    "SignAnalysisResults", "ConstantPropagationResults", "LivenessAnalysisResults"
]


class DataflowAnalysis(ABC):
    """Abstract base class for all dataflow analyses."""

    def __init__(self, context=None, input_state=None):
        """Initialize dataflow analysis.

        Args:
            context: Optional calling context for interprocedural analysis
            input_state: Optional input state for this analysis
        """
        self.context = context
        self.input_state = input_state

    @abstractmethod
    def run_analysis(self, cfg: CFG) -> DFResults:
        """Run the dataflow analysis on a CFG.

        Args:
            cfg: The control flow graph

        Returns:
            Mapping from program points to states
        """
        pass

    def initial_state(self, cfg: CFG) -> State:
        """Return the initial state for analysis.

        Default implementation returns empty state.
        """
        return {}

    def process_results(self, cfg: CFG, results: DFResults) -> None:
        """Process analysis results to generate errors, warnings, and suggestions.

        Default implementation does nothing. Subclasses should override
        to provide analysis-specific feedback.

        Args:
            cfg: The control flow graph
            results: The dataflow analysis results
        """
        pass


class ForwardFlowAnalysis(DataflowAnalysis):
    """Base class for forward dataflow analyses."""

    def __init__(self, context=None, input_state=None):
        """Initialize forward flow analysis."""
        super().__init__(context, input_state)

    @abstractmethod
    def join_states(self, s1: State, s2: State) -> State:
        pass

    @abstractmethod
    def forward_flow(
        self, instruction: Any, input_state: State, edge_type: EdgeType
    ) -> State:
        """Transfer function for instructions.

        Args:
            instruction: The instruction to process
            input_state: The input program state
            edge_type: The type of edge being traversed

        Returns:
            The output program state after executing the instruction
        """
        pass

    def run_analysis(self, cfg: CFG) -> DFResults:
        """Run forward dataflow analysis using Kildall's worklist algorithm.

        Args:
            cfg: The control flow graph

        Returns:
            Mapping from program points to input states
        """
        return self.kildall_forward(cfg)

    def kildall_forward(self, cfg: CFG) -> DFResults:
        """Naive Kildall's worklist algorithm using arbitrary set ordering."""
        # Initialize worklist with simple instruction order using a set
        worklist = set(cfg.all_nodes())
        input_states = {}
        iterations = 0

        # Initialize all nodes with bottom state
        for node in cfg.all_nodes():
            input_states[node] = self.bottom_state(cfg)

        # Set initial dataflow information for entry nodes
        for entry_node in cfg.entry_nodes():
            input_states[entry_node] = self.initial_state(cfg)

        # Naive worklist algorithm - simple set-based processing
        while worklist:
            # Remove arbitrary node (naive ordering)
            n = worklist.pop()
            iterations += 1

            # For each successor j of n
            for j, edge_type in cfg.outgoing(n):
                # Apply flow function with specific edge type for conditional branches
                edge_output = self.forward_flow(
                    cfg.nodes[n], input_states[n], edge_type
                )
                new_input = self.join_states(input_states[j], edge_output)

                if new_input != input_states[j]:
                    input_states[j] = new_input

                    # Add to worklist (simple set addition)
                    worklist.add(j)

        return input_states


class BackwardFlowAnalysis(DataflowAnalysis):
    """Base class for backward dataflow analyses."""

    def __init__(self, context=None, input_state=None):
        """Initialize backward flow analysis."""
        super().__init__(context, input_state)

    def run_analysis(self, cfg: CFG) -> DFResults:
        """Run backward dataflow analysis using Kildall's worklist algorithm.

        Args:
            cfg: The control flow graph

        Returns:
            Mapping from program points to output states
        """
        raise NotImplementedError("Must implement run_analysis!")

    @abstractmethod
    def reverse_flow(
        self, instruction: Any, output_state: State, edge_type: EdgeType
    ) -> State:
        """Reverse transfer function for instructions.

        Args:
            instruction: The instruction to process
            output_state: The output program state
            edge_type: The type of edge being traversed

        Returns:
            The input program state before executing the instruction
        """
        pass


# Interprocedural Analysis Infrastructure


@dataclass
class Summary:
    """Function summary for interprocedural analysis.

    A summary captures the input-output relationship of a function in a specific context.
    It maps the input state (parameter values) to the output state (return value and
    any side effects).

    Examples:
        Sign Analysis:
            Summary(input={'param': SignDomain.POS}, output={'return': SignDomain.NEG})

        Constant Propagation:
            Summary(input={'param': 5}, output={'return': -5})

        Liveness Analysis:
            Summary(input={'param'}, output=set())
    """

    input_state: State
    output_state: State
    analysis_instance: Any = None  # Store analysis for error reporting
