"""3-address code interpreter."""

from typing import Dict, Any, List, Tuple, Union
from languages.three_addr import (
    Listing, Program, ConstAssign, VarAssign, OpAssign,
    Goto, IfGoto, Print, Halt, Op, Opr,
    FunctionCall, Return, FunctionDeclaration
)

class ThreeAddrInterpreter:
    """Interpreter for 3-address code programs with function support."""

    def __init__(self, program: Program, verbose: bool = False):
        self.program = program
        self.verbose = verbose
        self.memory: Dict[str, int] = {}  # Variable -> value
        self.halted = False
        self.step_count = 0

        # Start execution in main function
        if "main" not in self.program:
            raise RuntimeError("Program must have a 'main' function")

        # Call stack: List of (function_name, return_pc, local_vars)
        self.call_stack: List[Tuple[str, int, Dict[str, int]]] = []

        # Current execution context
        self.current_function = "main"
        self.pc = self._get_first_instruction_line(self.current_function)

    def _get_first_instruction_line(self, func_name: str) -> int:
        """Get the first instruction line in a function (skipping function declaration)."""
        listing = self.program[func_name]
        for line_num in sorted(listing.keys()):
            instr = listing[line_num]
            if not isinstance(instr, FunctionDeclaration):
                return line_num
        raise RuntimeError(f"Function {func_name} has no executable instructions")
    
    def get_var(self, name: str) -> int:
        """Get variable value, defaulting to 0 if undefined."""
        return self.memory.get(name, 0)
    
    def set_var(self, name: str, value: int):
        """Set variable value."""
        self.memory[name] = value
    
    def eval_op(self, op: Op, left: int, right: int) -> int:
        """Evaluate binary operation."""
        if op == Op.ADD:
            return left + right
        elif op == Op.SUB:
            return left - right
        elif op == Op.MUL:
            return left * right
        elif op == Op.DIV:
            if right == 0:
                raise RuntimeError(f"Division by zero at PC {self.pc}")
            return left // right  # Integer division
        else:
            raise RuntimeError(f"Unknown operation: {op}")
    
    def eval_comparison(self, op: Opr, left: int, right: int) -> bool:
        """Evaluate comparison operation."""
        if op == Opr.LT:
            return left < right
        elif op == Opr.EQ:
            return left == right
        else:
            raise RuntimeError(f"Unknown comparison: {op}")
    
    def step(self) -> bool:
        """Execute one instruction. Returns False if halted."""
        current_listing = self.program[self.current_function]

        if self.halted or self.pc not in current_listing:
            return False

        instr = current_listing[self.pc]
        self.step_count += 1
        
        if self.verbose:
            print(f"Step {self.step_count}: {self.current_function}[{self.pc}] {instr}")
            print(f"  Memory: {dict(sorted(self.memory.items()))}")
            if self.call_stack:
                print(f"  Call stack depth: {len(self.call_stack)}")
        
        # Execute instruction
        if isinstance(instr, ConstAssign):
            self.set_var(instr.var, instr.value)
            self.pc += 1
            
        elif isinstance(instr, VarAssign):
            value = self.get_var(instr.source)
            self.set_var(instr.var, value)
            self.pc += 1
            
        elif isinstance(instr, OpAssign):
            # Handle operands that can be either variables or numeric literals
            def get_operand_value(operand):
                try:
                    # Try to parse as integer first
                    return int(operand)
                except ValueError:
                    # If not an integer, treat as variable name
                    return self.get_var(operand)
            
            left_val = get_operand_value(instr.left)
            right_val = get_operand_value(instr.right)
            result = self.eval_op(instr.op, left_val, right_val)
            if self.verbose:
                print(f"    OpAssign: {instr.var} := {instr.left}({left_val}) {instr.op.value} {instr.right}({right_val}) = {result}")
            self.set_var(instr.var, result)
            self.pc += 1
            
        elif isinstance(instr, Goto):
            self.pc = instr.target
            
        elif isinstance(instr, IfGoto):
            var_val = self.get_var(instr.var)
            if self.eval_comparison(instr.op, var_val, 0):
                self.pc = instr.target
            else:
                self.pc += 1
                
        elif isinstance(instr, Print):
            value = self.get_var(instr.var)
            print(value)
            self.pc += 1
            
        elif isinstance(instr, Halt):
            self.halted = True
            if self.verbose:
                print("Program halted")
            return False

        elif isinstance(instr, FunctionDeclaration):
            # Function declarations are skipped during execution
            self.pc += 1

        elif isinstance(instr, FunctionCall):
            # Call function: push current context, jump to function
            if instr.func_name not in self.program:
                raise RuntimeError(f"Unknown function: {instr.func_name}")

            # Get argument value
            arg_value = self.get_var(instr.arg)

            # Push current context onto call stack
            self.call_stack.append((self.current_function, self.pc + 1, self.memory.copy()))

            # Switch to called function
            self.current_function = instr.func_name
            self.pc = self._get_first_instruction_line(self.current_function)

            # Set up parameter (get parameter name from function declaration)
            func_listing = self.program[self.current_function]
            func_decl = None
            for line_instr in func_listing.values():
                if isinstance(line_instr, FunctionDeclaration):
                    func_decl = line_instr
                    break

            if func_decl and func_decl.parameter:
                # Clear memory and set parameter
                self.memory = {func_decl.parameter: arg_value}
            elif func_decl and func_decl.name == "main":
                # Main function - clear memory
                self.memory = {}
            else:
                raise RuntimeError(f"Function {instr.func_name} declaration not found")

            if self.verbose:
                print(f"    Function call: {instr.func_name}({arg_value})")

        elif isinstance(instr, Return):
            # Return from function: pop context, set return value
            if not self.call_stack:
                raise RuntimeError("Return instruction outside of function call")

            return_value = self.get_var(instr.var)

            # Pop context from call stack
            caller_func, return_pc, caller_memory = self.call_stack.pop()

            # Restore caller context
            self.current_function = caller_func
            self.pc = return_pc
            self.memory = caller_memory

            # Set return value in caller's memory (from FunctionCall instruction)
            current_listing = self.program[self.current_function]
            call_instr = current_listing[self.pc - 1]  # Previous instruction was function call
            if isinstance(call_instr, FunctionCall):
                self.set_var(call_instr.var, return_value)

            if self.verbose:
                print(f"    Return: {return_value} -> {call_instr.var if isinstance(call_instr, FunctionCall) else '?'}")

        else:
            raise RuntimeError(f"Unknown instruction type: {type(instr)}")
        
        # Check for infinite loops (safety)
        if self.step_count > 10000:
            raise RuntimeError("Program exceeded maximum steps (possible infinite loop)")
        
        return True
    
    def run(self):
        """Run the program until completion."""
        if self.verbose:
            print(f"Starting execution in {self.current_function} at PC {self.pc}")
            total_instructions = sum(len(listing) for listing in self.program.values())
            print(f"Program: {len(self.program)} functions, {total_instructions} total instructions")
            print()
        
        while self.step():
            pass
        
        if self.verbose:
            print(f"\nExecution completed in {self.step_count} steps")
            print(f"Final memory: {dict(sorted(self.memory.items()))}")