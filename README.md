Homework 5: Context-Sensitive Interprocedural Analysis
=========================================

### Assignment Objectives:
- Implement inter-procedural analysis algorithms
- Introduce context sensitivity to dataflow analysis.
- Understand the tradeoffs in precision for context-sensitive analysis
### Handin Instructions:

Submit your completed implementation via Gradescope.

### Grading:
This homework is worth 100 points. The point distribution is:

- Problem 1 (Intraprocedural Sign Analysis): 10 points
- Problem 2 (Interprocedural Sign Analysis): 70 points
- Problem 3 (Precision Loss Example): 20 points

### Setup:

Create a virtual environment and install dependencies:
```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # On Linux/Mac
# or
venv\Scripts\activate     # On Windows

# Install dependencies
pip install -r requirements.txt

# Install project in development mode (enables console commands)
pip install -e .
```

After installation, you can run the interprocedural sign analysis:
```bash
# Run analyses
analyze --interprocedural-sign tests/inputs/interprocedural/unit_tests/simple_call.w3a
```

## WHILE3ADDR Language Extensions for Interprocedural Analysis

For this assignment, we extend the WHILE3ADDR language with function definitions and calls to support interprocedural analysis. The following three new instruction types have been added:

### New Function Instructions

#### 1. Function Declaration
```python
FunctionDeclaration(name: str, parameter: str)
# Syntax: fun function_name(parameter_name):
# Example: fun factorial(n):
```

#### 2. Function Call
```python
FunctionCall(var: str, func_name: str, arg: str)
# Syntax: result_var := function_name(argument_var)
# Example: result := factorial(x)
```

#### 3. Return Statement
```python
Return(var: str)
# Syntax: return variable_name
# Example: return result
```

### Function Conventions

**Function Signatures:**
- The `main` function takes no arguments and serves as the program entry point
- All other functions take exactly one integer parameter and return exactly one integer

**Control Flow Assumptions:**
You can assume the following are all true:
- Each function must have exactly **one return path** (single return statement at the end)
- All control flow within a function must eventually reach the single return statement

**Example Program:**
```
1: fun main():
2: x := 5
3: result := double(x)
4: print result
5: halt
6: fun double(param):
7: two := 2
8: result := param * two
9: return result
```

## Program Representation

Programs are represented as a dictionary mapping function names to their instruction listings:

```python
Program = Dict[str, FunctionListing]
FunctionListing = Dict[int, Instruction]  # Maps line numbers to instructions
```

**Access Pattern:**
```python
# Get the main function's instructions
main_listing = program["main"]

# Get a specific function's instructions
factorial_listing = program["factorial"]

# Get instruction at line 5 in main
instruction = program["main"][5]
```

The program structure enables interprocedural analysis by providing:
- **Function boundaries**: Each function has its own instruction listing
- **Return value handling**: Single return point for consistent dataflow

### Project Structure:

- `languages/` - Language definitions (WHILE and WHILE3ADDR code)
- `analysis/` - Dataflow analysis framework (**your main work is here**)
- `compiler/` - Compiler from WHILE to WHILE3ADDR code
- `interpreters/` - Interpreters for WHILE3ADDR 
- `bin/` - Command-line tools
- `tests/` - Test suite with example inputs

When doing the assignment, you will need to implement methods marked with TODO. Feel free
to add new helper methods or variables, but do not modify any of the existing implemented methods in 
the classes.

---

Problem 1: Intraprocedural Sign Analysis
------------------------------------

**Objective:** Implement sign analysis within individual functions (no function calls yet).

**Task:** Complete the `SignAnalysis.forward_flow` method in `analysis/sign_analysis.py` to handle all WHILE3ADDR instructions for sign analysis.

**Sign Domain Lattice:**
```
       TOP (unknown)
      / |  \
   NEG  ZERO POS
      \ | /
       BOT (uninitialized)
```

**Testing:**
```bash
# Test individual cases
analyze --sign tests/inputs/sign_analysis/unit_tests/simple.w3a
```

**Note:** You can simply reuse your solution from HW3. The instruction types are the same except you should ignore `FunctionCall` and `Return` instructions for now (they will be handled in Problem 2).

---

Problem 2: Context-Sensitive Interprocedural Analysis
-------------------------------------------

**Overview:** Extend your sign analysis to handle function calls by implementing context sensitivity with call strings. You'll need to edit three files to create a complete interprocedural analysis framework.

### Part A: Context (`analysis/context.py`)

**Task:** Implement the `Context.get_context` static method for call string construction. Note: we represent call strings as a `Tuple` rather than a `List` due to hashing 
of mutable object restrictions in Python. You will need to create a new `Tuple` each time you want to change the call string.

```python
@staticmethod
def get_context(function_name: str, caller_context: 'Context', call_site: int) -> 'Context':
    """Create a new context for a function call with call string of cutoff 2."""
```

**Requirements:**
- Use call strings with a **cutoff of 2** (maximum 2 call sites in the string)
- For `main` function: return `Context("main", ())`
- For other functions: add the call site to caller's call string, keeping only last 2 elements

### Part B: Interprocedural Framework (`analysis/interprocedural_analysis.py`)

**Task:** Implement the three core methods of the context-sensitive interprocedural analysis algorithm, following the pseudocode we went over in class.

1. `analyze_program(self)`

2. `analyze(self, context: Context, input_state: Dict[str, Any] -> Dict[str, Any])`

3. `results_for(context: Context, input_state: Dict[str, Any]) -> Dict[str, Any]`

**Key data structures:**
- `self.worklist`: Set of contexts to analyze
- `self.results`: Maps contexts to Summary(input_state, output_state) (this is the final result of the analysis)
- `self.analyzing`: Tracks contexts currently being analyzed
- `self.callers`: Tracks caller/callee relationship

### Part C: Sign Analysis Extension (`analysis/sign_analysis.py`)

**Task:** Extend your `forward_flow` method to handle `FunctionCall` instructions.

**Add these cases to your existing `forward_flow`:**
```python
elif isinstance(instruction, FunctionCall):
    # Handle interprocedural function call
elif isinstance(instruction, Return):
    # Handle return
```

The output state of your intraprocedural analysis should include the variable `$result` mapped to the appropriate
return value.

**Testing:**
```bash
analyze --interprocedural-sign tests/inputs/interprocedural/unit_tests/simple_call.w3a
```

To assist with your implementation, we've provided some helper functions in the framework. Feel free to use or ignore them.

**In `interprocedural_analysis.py`:**
- `get_function_parameter_name(function_name)`: Extracts the parameter name given the function name.

**In `inter_sign_analysis.py`:**
- Implementations of methods (`initial_input_state`, `initial_output_state`, `join_state`, `is_more_precise_or_equal`) specialized for sign analysis. Please do not change `initial_input_state` or `initial_output_state`, as these will affect the overall results of the analysis printed and graded.
- `create_analysis_instance`: Creates properly configured `SignAnalysis` instances for interprocedural analysis

---

Problem 3: Precision Loss Analysis
----------------------------------------

**Task:** Create a WHILE3ADDR program that loses precision due to the call string cutoff of 2, then provide a detailed analysis of why this happens.

### Your Submission Should Include:

#### 1. **Example Program**
Create a WHILE3ADDR program (save as `precision_loss_example.w3a`) that demonstrates precision loss.

#### 2. **Precision Loss Explanation**
Write a detailed explanation that explains the control-flow of the test case and the reason for the loss of precision. Show what the expected output with 
a higher call string cutoff and what the actual output was (feel free to edit the cutoff constant in `analysis/context.py` for this part).

#### 3. **Testing Your Example**
Run your program with the interprocedural analysis:
```bash
analyze --interprocedural-sign precision_loss_example.w3a
```
Verify that your analysis shows the precision loss you predicted. Upload the test case `precision_loss_example.w3a` and your explanation in `precision_loss.txt` 

---

Submission: Gradescope 
-----------------------------------------------------
Upload each of your files in `analysis/` as well as your precision loss example and explanation on Gradescope here: 
https://www.gradescope.com/courses/1103580/assignments/6838846/

---

## CFG (Control Flow Graph) API Reference

The `CFG` class in `analysis/cfg.py` provides the control flow graph representation and utilities you'll need for implementing dataflow analyses. Here are the key methods available:

### Basic Graph Structure

```python
cfg.nodes: Dict[int, Instruction]  # Maps line numbers to instructions
cfg.edges: Dict[Tuple[int, int], EdgeType]  # Maps (src, dst) to edge types
```

### Node Traversal Methods

```python
# Get all nodes in the CFG
cfg.all_nodes() -> List[int]
# Returns: Sorted list of all line numbers

# Get successor nodes
cfg.successors(node: int) -> List[int]
# Returns: List of immediate successor line numbers

# Get predecessor nodes
cfg.predecessors(node: int) -> List[int]
# Returns: List of immediate predecessor line numbers

# Get outgoing edges with types
cfg.outgoing(node: int) -> List[Tuple[int, EdgeType]]
# Returns: List of (successor_node, edge_type) pairs

# Get incoming edges with types
cfg.incoming(node: int) -> List[Tuple[int, EdgeType]]
# Returns: List of (predecessor_node, edge_type) pairs

# Get edge type between two nodes
cfg.edge_type(src: int, dst: int) -> EdgeType
# Returns: EdgeType.DIRECT, EdgeType.COND_T, EdgeType.COND_F, or EdgeType.NO_EDGE
```

### Entry and Exit Points

```python
# Get entry nodes (no predecessors)
cfg.entry_nodes() -> List[int]
# Returns: List of entry point line numbers

# Get exit nodes (no successors)
cfg.exit_nodes() -> List[int]
# Returns: List of exit point line numbers. NOTE: since all programs / functions have one return path, this will be a singleton list.
```

### Traversal Orderings (Optimization for Dataflow Analysis)

```python
# Post-order traversal (children before parents)
cfg.post_order_traversal(start_nodes: List[int] = None) -> List[int]
# Returns: Nodes in post-order, useful for dependency analysis

# Reverse post-order traversal (optimal for forward analysis)
cfg.reverse_post_order_traversal(start_nodes: List[int] = None) -> List[int]
# Returns: Nodes in reverse post-order, minimizes worklist iterations for forward dataflow

# Reverse post-order for backward analysis
cfg.reverse_post_order_backward(start_nodes: List[int] = None) -> List[int]
# Returns: Nodes in optimal order for backward dataflow analysis
```

### Variable Analysis

```python
# Get all variables used in the program
cfg.all_variables() -> Set[str]
# Returns: Set of all variable names that appear in assignments, operations, conditions, or prints
```

### Edge Types

The `EdgeType` enum defines different kinds of control flow:

```python
EdgeType.DIRECT    # Normal sequential flow or unconditional jump
EdgeType.COND_T    # Conditional branch when condition is true
EdgeType.COND_F    # Conditional branch when condition is false
EdgeType.RETURN    # Edge from return instruction to dummy end node
EdgeType.NO_EDGE   # No edge exists between two nodes
```

### CFG Construction

```python
# Build CFG from a function's instruction listing
build_cfg(listing: Listing) -> CFG

# Convert CFG to string for debugging
string_of_cfg(cfg: CFG) -> str
```

**Important CFG Structure for Functions:**
- All `Return` statements in functions have an edge to a dummy exit node with line number `-1`
- The exit node (`cfg.exit_nodes()[0]`) will return `-1` for all functions
---

## Interprocedural Analysis Utilities

Additional functions in `analysis/cfg.py` support interprocedural analysis:

### Call Graph Analysis

```python
# Build call graph from multi-function program
build_call_graph(program: Program) -> Dict[str, Set[str]]
# Returns: Dictionary mapping function names to sets of functions they call

# Convert call graph to string representation
string_of_call_graph(call_graph: Dict[str, Set[str]]) -> str
# Returns: Human-readable call graph representation
```

### Function Call Site Analysis

```python
# Find all function call sites across entire program
find_call_sites(program: Program) -> Dict[int, FunctionCall]
# Returns: Dictionary mapping line numbers to FunctionCall instructions

# Get function calls within a specific function
get_function_calls_in_function(function_listing: Listing) -> Dict[int, FunctionCall]
# Returns: Dictionary mapping line numbers to FunctionCall instructions in that function
```

### Variable Analysis for Functions

```python
# Get all variables used in a specific function (including function-specific instructions)
get_function_variables(function_listing: Listing) -> Set[str]
# Returns: Set of all variable names including parameters, return variables, and call arguments
# Handles: FunctionDeclaration parameters, FunctionCall variables, Return variables
```

### Usage Examples

**Basic CFG analysis:**
```python
# Build CFG for a function
cfg = build_cfg(program["main"])

# Get optimal node ordering for forward analysis
nodes = cfg.reverse_post_order_traversal()

# Process nodes in order
for node in nodes:
    instruction = cfg.nodes[node]
    # ... process instruction
```

**Interprocedural analysis setup:**
```python
# Build call graph for whole program
call_graph = build_call_graph(program)

# Find all call sites
call_sites = find_call_sites(program)

# Get variables for each function
for func_name, listing in program.items():
    variables = get_function_variables(listing)
    print(f"Function {func_name} uses variables: {variables}")
```

---

## WHILE3ADDR Code Language Reference

The WHILE3ADDR language (defined in `languages/three_addr.py`) has the following instruction types:

### Assignment Instructions

```python
# Constant assignment
ConstAssign(var: str, value: int)
# Syntax: x := 5

# Variable assignment  
VarAssign(var: str, source: str)
# Syntax: x := y

# Binary operation assignment
OpAssign(var: str, left: str, right: str, op: Op)
# Syntax: x := y + z
# Operations: + (ADD), - (SUB), * (MUL), / (DIV)
```

### Control Flow Instructions

```python
# Unconditional jump
Goto(target: int)
# Syntax: goto 10

# Conditional jump
IfGoto(var: str, op: Opr, target: int)
# Syntax: if x < 0 goto 10
# Syntax: if x = 0 goto 10
# Comparisons: < (LT), = (EQ)
```

### I/O and Termination

```python
# Print variable
Print(var: str)
# Syntax: print x

# Program termination
Halt()
# Syntax: halt
```

### Operators

```python
# Arithmetic operators
Op.ADD  # +
Op.SUB  # -
Op.MUL  # *
Op.DIV  # /

# Comparison operators  
Opr.LT  # <
Opr.EQ  # =
```




