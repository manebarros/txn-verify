"""Control Flow Graph construction and manipulation."""

from dataclasses import dataclass
from typing import Dict, List, Set, Tuple
from enum import Enum, auto
from collections import defaultdict

from languages.three_addr import (
    Instruction,
    Listing,
    ConstAssign,
    Return,
    VarAssign,
    OpAssign,
    Goto,
    IfGoto,
    Print,
    Halt,
)


class EdgeType(Enum):
    """Types of CFG edges."""

    DIRECT = auto()  # Direct control flow
    COND_T = auto()  # Conditional true branch
    COND_F = auto()  # Conditional false branch
    RETURN = auto() # Return from function
    NO_EDGE = auto()  # No edge

    def __str__(self):
        return {
            EdgeType.DIRECT: "Direct",
            EdgeType.COND_T: "True",
            EdgeType.COND_F: "False",
            EdgeType.RETURN: "Return",
            EdgeType.NO_EDGE: "",
        }[self]


@dataclass
class CFG:
    """Control Flow Graph representation."""

    nodes: Dict[int, Instruction]  # line number -> instruction
    edges: Dict[Tuple[int, int], EdgeType]  # (src, dst) -> edge type

    def successors(self, node: int) -> List[int]:
        """Get successor nodes of given node."""
        succs = []
        for (src, dst), _ in self.edges.items():
            if src == node:
                succs.append(dst)
        return succs

    def incoming(self, node: int) -> List[Tuple[int, EdgeType]]:
        """Get outgoing edges from given node as (successor_node, edge_type) tuples."""
        incoming_edges = []
        for (src, dst), edge_type in self.edges.items():
            if dst == node:
                incoming_edges.append((src, edge_type))
        return incoming_edges

    def outgoing(self, node: int) -> List[Tuple[int, EdgeType]]:
        """Get outgoing edges from given node as (successor_node, edge_type) tuples."""
        outgoing_edges = []
        for (src, dst), edge_type in self.edges.items():
            if src == node:
                outgoing_edges.append((dst, edge_type))
        return outgoing_edges

    def predecessors(self, node: int) -> List[int]:
        """Get predecessor nodes of given node."""
        preds = []
        for (src, dst), _ in self.edges.items():
            if dst == node:
                preds.append(src)
        return preds

    def edge_type(self, src: int, dst: int) -> EdgeType:
        """Get edge type between two nodes."""
        return self.edges.get((src, dst), EdgeType.NO_EDGE)

    def all_nodes(self) -> List[int]:
        """Get all node numbers in sorted order."""
        return sorted(self.nodes.keys())

    def all_variables(self) -> Set[str]:
        """Get all variables used in the program."""
        variables = set()

        for instruction in self.nodes.values():
            if isinstance(instruction, (ConstAssign, VarAssign, OpAssign)):
                # Variable being assigned to
                variables.add(instruction.var)

            if isinstance(instruction, VarAssign):
                # Source variable
                variables.add(instruction.source)

            elif isinstance(instruction, OpAssign):
                # Left and right operands
                variables.add(instruction.left)
                variables.add(instruction.right)

            elif isinstance(instruction, IfGoto):
                # Condition variable
                variables.add(instruction.var)

            elif isinstance(instruction, Print):
                # Variable being printed
                variables.add(instruction.var)

        return variables

    def entry_nodes(self) -> List[int]:
        """Get entry nodes (nodes with no predecessors)."""
        return [node for node in self.all_nodes() if not self.predecessors(node)]

    def exit_nodes(self) -> List[int]:
        """Get exit nodes (nodes with no successors)."""
        return [node for node in self.all_nodes() if not self.successors(node)]

    def return_nodes(self) -> List[int]:
        """Get return nodes. Since we know all return nodes point to -1, we can get the incoming nodes to -1"""
        return [src for (src, dst) in self.incoming(-1)]

    def post_order_traversal(self, start_nodes: List[int] = None) -> List[int]:
        """Perform post-order traversal of CFG.

        Args:
            start_nodes: Nodes to start traversal from. If None, uses entry nodes.

        Returns:
            List of nodes in post-order (children before parents)
        """
        if start_nodes is None:
            start_nodes = self.entry_nodes()

        visited = set()
        post_order = []

        def dfs(node: int):
            if node in visited:
                return
            visited.add(node)

            # Visit all successors first (post-order: children before parent)
            for successor in self.successors(node):
                dfs(successor)

            # Add current node after visiting successors
            post_order.append(node)

        for start_node in start_nodes:
            dfs(start_node)

        return post_order

    def reverse_post_order_traversal(self, start_nodes: List[int] = None) -> List[int]:
        """Perform reverse post-order traversal of CFG.

        This is optimal ordering for forward dataflow analysis as it processes
        nodes in topological order when possible, minimizing worklist iterations.

        Args:
            start_nodes: Nodes to start traversal from. If None, uses entry nodes.

        Returns:
            List of nodes in reverse post-order (good for forward analysis)
        """
        return list(reversed(self.post_order_traversal(start_nodes)))

    def reverse_post_order_backward(self, start_nodes: List[int] = None) -> List[int]:
        """Perform reverse post-order traversal for backward analysis.

        For backward analysis, we want to process nodes in reverse control flow order.
        This starts from exit nodes and follows predecessors.

        Args:
            start_nodes: Nodes to start traversal from. If None, uses exit nodes.

        Returns:
            List of nodes in order optimal for backward analysis
        """
        if start_nodes is None:
            start_nodes = self.exit_nodes()

        visited = set()
        post_order = []

        def dfs(node: int):
            if node in visited:
                return
            visited.add(node)

            # Visit all predecessors first (following reverse control flow)
            for predecessor in self.predecessors(node):
                dfs(predecessor)

            # Add current node after visiting predecessors
            post_order.append(node)

        for start_node in start_nodes:
            dfs(start_node)

        # Return in reverse order for optimal backward analysis
        return list(reversed(post_order))


def build_cfg(listing: Listing) -> CFG:
    """Build CFG from 3-address code listing."""
    nodes = dict(listing)  # Copy listing
    edges = {}

    line_numbers = sorted(listing.keys())

    for i, lineno in enumerate(line_numbers):
        instr = listing[lineno]

        if isinstance(instr, Halt):
            # Halt has no successors
            continue

        elif isinstance(instr, Goto):
            # Unconditional jump
            if instr.target in nodes:
                edges[(lineno, instr.target)] = EdgeType.DIRECT

        elif isinstance(instr, IfGoto):
            # Conditional jump - two successors
            # True branch (condition holds)
            if instr.target in nodes:
                edges[(lineno, instr.target)] = EdgeType.COND_T

            # False branch (condition doesn't hold) - fall through
            if i + 1 < len(line_numbers):
                next_line = line_numbers[i + 1]
                edges[(lineno, next_line)] = EdgeType.COND_F

        elif isinstance(instr, Return):
            # Add dummy node of -1 for dest node
            if -1 not in nodes:
                nodes[-1] = None
            edges[(lineno, -1)] = EdgeType.RETURN

        else:
            # Other instructions (assignments, print) - fall through
            if i + 1 < len(line_numbers):
                next_line = line_numbers[i + 1]
                edges[(lineno, next_line)] = EdgeType.DIRECT

    return CFG(nodes, edges)


def string_of_cfg(cfg: CFG) -> str:
    """Convert CFG to string representation."""
    lines = ["CFG:"]
    lines.append("Nodes:")
    for lineno in cfg.all_nodes():
        instr = cfg.nodes[lineno]
        lines.append(f"  {lineno}: {instr}")

    lines.append("Edges:")
    for (src, dst), edge_type in sorted(cfg.edges.items()):
        lines.append(f"  {src} -> {dst} ({edge_type})")

    return "\n".join(lines)


# Interprocedural CFG utilities


def build_call_graph(program: "Program") -> Dict[str, Set[str]]:
    """Build call graph from program.

    Args:
        program: Multi-function program

    Returns:
        Dictionary mapping function names to sets of functions they call
    """
    from languages.three_addr import FunctionCall, Program

    call_graph = defaultdict(set)

    for func_name, listing in program.items():
        for instruction in listing.values():
            if isinstance(instruction, FunctionCall):
                call_graph[func_name].add(instruction.func_name)

    return dict(call_graph)


def find_call_sites(program: "Program") -> Dict[int, "FunctionCall"]:
    """Find all function call sites in the program.

    Args:
        program: Multi-function program

    Returns:
        Dictionary mapping line numbers to FunctionCall instructions
    """
    from languages.three_addr import FunctionCall

    call_sites = {}

    for func_name, listing in program.items():
        for line_no, instruction in listing.items():
            if isinstance(instruction, FunctionCall):
                call_sites[line_no] = instruction

    return call_sites


def get_function_calls_in_function(
    function_listing: "Listing",
) -> Dict[int, "FunctionCall"]:
    """Get all function calls within a specific function.

    Args:
        function_listing: Instructions for a single function

    Returns:
        Dictionary mapping line numbers to FunctionCall instructions in this function
    """
    from languages.three_addr import FunctionCall

    calls = {}
    for line_no, instruction in function_listing.items():
        if isinstance(instruction, FunctionCall):
            calls[line_no] = instruction

    return calls


def string_of_call_graph(call_graph: Dict[str, Set[str]]) -> str:
    """Convert call graph to string representation.

    Args:
        call_graph: Call graph as returned by build_call_graph

    Returns:
        String representation of the call graph
    """
    lines = ["Call Graph:"]

    for caller, callees in sorted(call_graph.items()):
        if callees:
            callees_str = ", ".join(sorted(callees))
            lines.append(f"  {caller} → {callees_str}")
        else:
            lines.append(f"  {caller} → (no calls)")

    return "\n".join(lines)


def get_function_variables(function_listing: "Listing") -> Set[str]:
    """Get all variables used in a specific function.

    Args:
        function_listing: Instructions for a single function

    Returns:
        Set of all variable names that appear in the function
    """
    from languages.three_addr import (
        ConstAssign,
        VarAssign,
        OpAssign,
        IfGoto,
        Print,
        FunctionCall,
        Return,
        FunctionDeclaration,
    )

    variables = set()

    for instruction in function_listing.values():
        if isinstance(instruction, (ConstAssign, VarAssign, OpAssign)):
            # Variable being assigned to
            variables.add(instruction.var)

        if isinstance(instruction, VarAssign):
            # Source variable
            variables.add(instruction.source)

        elif isinstance(instruction, OpAssign):
            # Left and right operands
            variables.add(instruction.left)
            variables.add(instruction.right)

        elif isinstance(instruction, IfGoto):
            # Condition variable
            variables.add(instruction.var)

        elif isinstance(instruction, Print):
            # Variable being printed
            variables.add(instruction.var)

        elif isinstance(instruction, FunctionCall):
            # Result variable and argument variable
            variables.add(instruction.var)
            variables.add(instruction.arg)

        elif isinstance(instruction, Return):
            # Return variable
            variables.add(instruction.var)

        elif isinstance(instruction, FunctionDeclaration):
            # Parameter variable (if present)
            if instruction.parameter:
                variables.add(instruction.parameter)

    return variables
