"""Compiler from While language to 3-address code."""

from typing import Dict, Tuple, Union
from languages.while_lang import *
from languages.while_lang import Program as WhileProgram
from languages.three_addr import (
    Instruction, ConstAssign, VarAssign, OpAssign, Goto, IfGoto, Halt,
    FunctionCall, FunctionDeclaration,
    Op, Opr, Listing, Program
)
from languages.three_addr import Print as ThreeAddrPrint
from languages.three_addr import Return as ThreeAddrReturn

class WhileCompiler:
    """Compiler from While language to 3-address code."""

    def __init__(self):
        self.var_counter = 0
        self.listing: Listing = {}
        self.pc = 1
        self.return_var = None  # Variable to store return value
        self.return_label = None  # Label for single return point
    
    def fresh_var(self) -> str:
        """Generate a fresh temporary variable name."""
        self.var_counter += 1
        return f"a{self.var_counter}"
    
    def append_instr(self, instr: Instruction) -> int:
        """Append instruction to program, return the PC it was added at."""
        current_pc = self.pc
        self.listing[current_pc] = instr
        self.pc += 1
        return current_pc
    
    def insert_instr(self, pc: int, instr: Instruction):
        """Insert instruction at specific PC."""
        self.listing[pc] = instr
    
    def compile_aexp(self, expr: AExp) -> str:
        """Compile arithmetic expression to 3-address code.
        
        Returns the variable name containing the result.
        """
        if isinstance(expr, Var):
            return expr.name
            
        elif isinstance(expr, Num):
            temp = self.fresh_var()
            self.append_instr(ConstAssign(0, temp, expr.value))
            return temp
            
        elif isinstance(expr, Add):
            # Special case: constant folding
            if isinstance(expr.left, Num) and isinstance(expr.right, Num):
                temp = self.fresh_var()
                self.append_instr(ConstAssign(0, temp, expr.left.value + expr.right.value))
                return temp
            
            left_var = self.compile_aexp(expr.left)
            right_var = self.compile_aexp(expr.right)
            temp = self.fresh_var()
            self.append_instr(OpAssign(0, temp, left_var, right_var, Op.ADD))
            return temp
            
        elif isinstance(expr, Sub):
            # Special case: constant folding
            if isinstance(expr.left, Num) and isinstance(expr.right, Num):
                temp = self.fresh_var()
                self.append_instr(ConstAssign(0, temp, expr.left.value - expr.right.value))
                return temp
                
            left_var = self.compile_aexp(expr.left)
            right_var = self.compile_aexp(expr.right)
            temp = self.fresh_var()
            self.append_instr(OpAssign(0, temp, left_var, right_var, Op.SUB))
            return temp
            
        elif isinstance(expr, Mul):
            # Special case: constant folding
            if isinstance(expr.left, Num) and isinstance(expr.right, Num):
                temp = self.fresh_var()
                self.append_instr(ConstAssign(0, temp, expr.left.value * expr.right.value))
                return temp
                
            left_var = self.compile_aexp(expr.left)
            right_var = self.compile_aexp(expr.right)
            temp = self.fresh_var()
            self.append_instr(OpAssign(0, temp, left_var, right_var, Op.MUL))
            return temp
            
        elif isinstance(expr, Div):
            left_var = self.compile_aexp(expr.left)
            right_var = self.compile_aexp(expr.right)
            temp = self.fresh_var()
            self.append_instr(OpAssign(0, temp, left_var, right_var, Op.DIV))
            return temp

        elif isinstance(expr, FunCall):
            # For now, only support single-argument functions
            if len(expr.args) != 1:
                raise ValueError(f"Function calls must have exactly one argument, got {len(expr.args)}")
            arg_var = self.compile_aexp(expr.args[0])
            temp = self.fresh_var()
            self.append_instr(FunctionCall(0, temp, expr.name, arg_var))
            return temp

        else:
            raise ValueError(f"Unknown arithmetic expression: {type(expr)}")
    
    def invert_bexp(self, expr: BExp) -> BExp:
        """Apply De Morgan's laws to invert boolean expressions."""
        if isinstance(expr, BTrue):
            return BFalse()
        elif isinstance(expr, BFalse):
            return BTrue()
        elif isinstance(expr, Not):
            return expr.expr
        elif isinstance(expr, And):
            return Or(Not(expr.left), Not(expr.right))
        elif isinstance(expr, Or):
            return And(Not(expr.left), Not(expr.right))
        elif isinstance(expr, Lt):
            # x < y  -->  x >= y  -->  !(x < y)  -->  (x > y) || (x = y)
            return Or(Gt(expr.left, expr.right), Eq(expr.left, expr.right))
        elif isinstance(expr, Leq):
            return Gt(expr.left, expr.right)
        elif isinstance(expr, Eq):
            return Or(Lt(expr.left, expr.right), Gt(expr.left, expr.right))
        elif isinstance(expr, Gt):
            return Or(Lt(expr.left, expr.right), Eq(expr.left, expr.right))
        elif isinstance(expr, Geq):
            return Lt(expr.left, expr.right)
        else:
            raise ValueError(f"Unknown boolean expression: {type(expr)}")
    
    def compile_condition(self, expr: BExp) -> Tuple[str, Opr]:
        """Compile boolean expression to conditional form.
        
        Returns (variable, operator) where the condition is "variable operator 0".
        """
        if isinstance(expr, BTrue):
            temp = self.fresh_var()
            self.append_instr(ConstAssign(0, temp, 0))
            return temp, Opr.EQ
            
        elif isinstance(expr, BFalse):
            temp = self.fresh_var()
            self.append_instr(ConstAssign(0, temp, 1))
            return temp, Opr.EQ
            
        elif isinstance(expr, Lt):
            # Special case: x < 0
            if isinstance(expr.right, Num) and expr.right.value == 0:
                if isinstance(expr.left, Var):
                    return expr.left.name, Opr.LT
                else:
                    left_var = self.compile_aexp(expr.left)
                    return left_var, Opr.LT
            else:
                # General case: x < y  -->  (x - y) < 0
                left_var = self.compile_aexp(expr.left)
                right_var = self.compile_aexp(expr.right)
                temp = self.fresh_var()
                self.append_instr(OpAssign(temp, left_var, right_var, Op.SUB))
                return temp, Opr.LT
                
        elif isinstance(expr, Eq):
            # Special case: x = 0
            if isinstance(expr.right, Num) and expr.right.value == 0:
                if isinstance(expr.left, Var):
                    return expr.left.name, Opr.EQ
                else:
                    left_var = self.compile_aexp(expr.left)
                    return left_var, Opr.EQ
            else:
                # General case: x = y  -->  (x - y) = 0
                left_var = self.compile_aexp(expr.left)
                right_var = self.compile_aexp(expr.right)
                temp = self.fresh_var()
                self.append_instr(OpAssign(temp, left_var, right_var, Op.SUB))
                return temp, Opr.EQ
                
        elif isinstance(expr, Gt):
            # x > y  -->  (y - x) < 0
            left_var = self.compile_aexp(expr.left)
            right_var = self.compile_aexp(expr.right)
            temp = self.fresh_var()
            self.append_instr(OpAssign(temp, right_var, left_var, Op.SUB))
            return temp, Opr.LT
            
        elif isinstance(expr, Leq):
            # x <= y  -->  (x = y) || (x < y)
            return self.compile_condition(Or(Eq(expr.left, expr.right), Lt(expr.left, expr.right)))
            
        elif isinstance(expr, Geq):
            # x >= y  -->  y <= x
            return self.compile_condition(Leq(expr.right, expr.left))
            
        elif isinstance(expr, Not):
            return self.compile_condition(self.invert_bexp(expr.expr))
            
        elif isinstance(expr, And):
            return self.compile_boolean_and(expr.left, expr.right)
            
        elif isinstance(expr, Or):
            return self.compile_boolean_or(expr.left, expr.right)
            
        else:
            raise ValueError(f"Unknown boolean expression: {type(expr)}")
    
    def compile_boolean_and(self, left: BExp, right: BExp) -> Tuple[str, Opr]:
        """Compile boolean AND expression."""
        result_var = self.fresh_var()
        
        # Reserve space for goto that will jump to condition evaluation
        goto_condition_pc = self.pc
        self.pc += 1
        
        # Then branch: result = 1
        then_start_pc = self.pc
        self.append_instr(ConstAssign(result_var, 1))
        goto_end_pc = self.append_instr(Goto(0, 0))  # Will fix target later
        
        # Else branch: result = 0  
        else_start_pc = self.pc
        self.append_instr(ConstAssign(result_var, 0))
        goto_after_pc = self.append_instr(Goto(0, 0))  # Will fix target later
        
        # Condition evaluation starts here
        condition_start_pc = self.pc
        
        # Evaluate first condition
        left_var, left_op = self.compile_condition(left)
        left_jump_pc = self.append_instr(IfGoto(0, left_var, left_op, else_start_pc))
        
        # Evaluate second condition  
        right_var, right_op = self.compile_condition(right)
        self.append_instr(IfGoto(0, right_var, right_op, then_start_pc))
        
        # If we get here, both conditions failed
        self.append_instr(Goto(0, else_start_pc))
        
        end_pc = self.pc
        
        # Fix the goto targets
        self.insert_instr(goto_condition_pc, Goto(0, condition_start_pc))
        self.insert_instr(goto_end_pc, Goto(0, end_pc))
        self.insert_instr(goto_after_pc, Goto(0, end_pc))
        
        return result_var, Opr.EQ
    
    def compile_boolean_or(self, left: BExp, right: BExp) -> Tuple[str, Opr]:
        """Compile boolean OR expression."""
        result_var = self.fresh_var()
        
        # Reserve space for goto that will jump to condition evaluation
        goto_condition_pc = self.pc
        self.pc += 1
        
        # Then branch: result = 1
        then_start_pc = self.pc
        self.append_instr(ConstAssign(result_var, 1))
        goto_end_pc = self.append_instr(Goto(0, 0))  # Will fix target later
        
        # Else branch: result = 0
        else_start_pc = self.pc 
        self.append_instr(ConstAssign(result_var, 0))
        goto_after_pc = self.append_instr(Goto(0, 0))  # Will fix target later
        
        # Condition evaluation starts here
        condition_start_pc = self.pc
        
        # Evaluate first condition - if true, go to then branch
        left_var, left_op = self.compile_condition(left)
        self.append_instr(IfGoto(left_var, left_op, then_start_pc))
        
        # Evaluate second condition - if true, go to then branch
        right_var, right_op = self.compile_condition(right)  
        self.append_instr(IfGoto(0, right_var, right_op, then_start_pc))
        
        # If we get here, both conditions failed
        self.append_instr(Goto(0, else_start_pc))
        
        end_pc = self.pc
        
        # Fix the goto targets
        self.insert_instr(goto_condition_pc, Goto(0, condition_start_pc))
        self.insert_instr(goto_end_pc, Goto(0, end_pc))
        self.insert_instr(goto_after_pc, Goto(0, end_pc))
        
        return result_var, Opr.EQ
    
    def compile_stmt(self, stmt: Stmt):
        """Compile statement to 3-address code."""
        if isinstance(stmt, Skip):
            pass  # No code generated
            
        elif isinstance(stmt, Assign):
            if isinstance(stmt.expr, Var):
                self.append_instr(VarAssign(0, stmt.var, stmt.expr.name))
            elif isinstance(stmt.expr, Num):
                self.append_instr(ConstAssign(0, stmt.var, stmt.expr.value))
            else:
                temp = self.compile_aexp(stmt.expr)
                self.append_instr(VarAssign(0, stmt.var, temp))
                
        elif isinstance(stmt, Seq):
            self.compile_stmt(stmt.first)
            self.compile_stmt(stmt.second)
            
        elif isinstance(stmt, Print):
            var = self.compile_aexp(stmt.expr)
            self.append_instr(ThreeAddrPrint(0, var))
            
        elif isinstance(stmt, If):
            # if condition then stmt1 else stmt2
            #
            # Generated code:
            # goto condition_pc
            # then_start_pc: stmt1
            # goto end_pc  
            # else_start_pc: stmt2
            # goto end_pc
            # condition_pc: evaluate condition
            # if condition goto then_start_pc
            # goto else_start_pc
            # end_pc:
            
            goto_condition_pc = self.pc
            self.pc += 1  # Reserve space for goto
            
            then_start_pc = self.pc
            self.compile_stmt(stmt.then_stmt)
            goto_end_from_then_pc = self.append_instr(Goto(0, 0))  # Will fix later
            
            else_start_pc = self.pc
            self.compile_stmt(stmt.else_stmt)
            goto_end_from_else_pc = self.append_instr(Goto(0, 0))  # Will fix later
            
            condition_pc = self.pc
            cond_var, cond_op = self.compile_condition(stmt.condition)
            self.append_instr(IfGoto(0, cond_var, cond_op, then_start_pc))
            self.append_instr(Goto(0, else_start_pc))
            
            end_pc = self.pc
            
            # Fix the goto targets
            self.insert_instr(goto_condition_pc, Goto(condition_pc))
            self.insert_instr(goto_end_from_then_pc, Goto(0, end_pc))
            self.insert_instr(goto_end_from_else_pc, Goto(0, end_pc))
            
        elif isinstance(stmt, While):
            # while condition do body
            #
            # Generated code:
            # loop_start_pc: evaluate !condition  
            # if !condition goto end_pc
            # body
            # goto loop_start_pc
            # end_pc:
            
            loop_start_pc = self.pc
            
            # Evaluate negated condition
            negated_condition = self.invert_bexp(stmt.condition)
            cond_var, cond_op = self.compile_condition(negated_condition)
            exit_jump_pc = self.append_instr(IfGoto(0, cond_var, cond_op, 0))  # Will fix target
            
            # Compile loop body
            self.compile_stmt(stmt.body)
            
            # Jump back to loop start
            self.append_instr(Goto(0, loop_start_pc))
            
            end_pc = self.pc
            
            # Fix the exit jump target
            self.insert_instr(exit_jump_pc, IfGoto(0, cond_var, cond_op, end_pc))
            
        elif isinstance(stmt, Return):
            # Handle return statement - store value and jump to return label
            if self.return_var is None:
                self.return_var = self.fresh_var()

            # Compile the return expression and assign to return variable
            return_value_var = self.compile_aexp(stmt.expr)
            self.append_instr(VarAssign(0, self.return_var, return_value_var))

            # Jump to the single return point
            if self.return_label is not None:
                self.append_instr(Goto(0, self.return_label))

        elif isinstance(stmt, Let):
            raise ValueError("Let statements not supported in this compiler")

        else:
            raise ValueError(f"Unknown statement: {type(stmt)}")
    
    def compile_function(self, fundef: FunDef) -> Listing:
        """Compile a single function to 3-address code."""
        # Reset state for new function
        self.var_counter = 0
        self.listing = {}
        self.pc = 1
        self.return_var = None
        self.return_label = None

        # Add function declaration
        param = fundef.params[0] if fundef.params else None
        self.append_instr(FunctionDeclaration(0, fundef.name, param))

        # Set up return label and variable
        self.return_label = self.pc + 1000  # Reserve space - will fix later
        if self.return_var is None:
            self.return_var = self.fresh_var()

        # Compile function body
        self.compile_stmt(fundef.body)

        # Single return point
        actual_return_pc = self.pc
        self.append_instr(ThreeAddrReturn(0, self.return_var))

        # Fix any goto statements that reference the return label
        for pc, instr in self.listing.items():
            if isinstance(instr, Goto) and instr.target == self.return_label:
                self.listing[pc] = Goto(0, actual_return_pc)

        # Update return label to actual location
        self.return_label = actual_return_pc

        return self.listing

    def compile(self, program):
        """Compile a While program to 3-address code."""
        if isinstance(program, WhileProgram):
            # Multiple functions - compile each function separately
            compiled_program = {}
            for fundef in program.functions:
                compiled_program[fundef.name] = self.compile_function(fundef)
            return compiled_program
        else:
            # Single statement - compile as flat listing
            self.compile_stmt(program)
            self.append_instr(Halt(0))
            return self.listing

def compile_while_to_3addr(while_program):
    """Compile a While program to 3-address code listing."""
    compiler = WhileCompiler()
    return compiler.compile(while_program)