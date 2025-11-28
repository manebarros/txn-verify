from abc import ABC, abstractmethod
from typing import Dict, Set, Union


class Expression(ABC):
    """Abstract base class for all expressions"""

    @abstractmethod
    def get_variables(self) -> Set[str]:
        """Get all variables in the expression"""
        pass

    @abstractmethod
    def __str__(self) -> str:
        """String representation of the expression"""
        pass


class AtomicExpression(Expression):
    def __init__(self, val: Union[str, int]):
        self.val = val

class BinaryExpression(Expression):
    def __init__(self, left: val: Union[str, int]):
        self.val = val


class Formula(Expression):
    """Abstract base class for logical formulas"""

    @abstractmethod
    def evaluate(self, assignment: Dict[str, Union[bool, int]]) -> bool:
        """Evaluate the formula given a variable assignment"""
        pass


class Variable(Formula):
    """Represents a propositional variable"""

    def __init__(self, name: str):
        self.name = name

    def evaluate(self, assignment: Dict[str, Union[bool, int]]) -> bool:
        return assignment.get(self.name, False)

    def __str__(self) -> str:
        return self.name

    def get_variables(self) -> Set[str]:
        return {self.name}


# Integer Expression Classes


class IntVariable(IntExpression):
    """Represents an integer variable"""

    def __init__(self, name: str):
        self.name = name

    def evaluate(self, assignment: Dict[str, int]) -> int:
        return assignment.get(self.name, 0)

    def __str__(self) -> str:
        return self.name

    def get_variables(self) -> Set[str]:
        return {self.name}


class IntConstant(IntExpression):
    """Represents an integer constant"""

    def __init__(self, value: int):
        self.value = value

    def evaluate(self, assignment: Dict[str, int]) -> int:
        return self.value

    def __str__(self) -> str:
        return str(self.value)

    def get_variables(self) -> Set[str]:
        return set()


class Add(IntExpression):
    """Represents integer addition"""

    def __init__(self, left: IntExpression, right: IntExpression):
        self.left = left
        self.right = right

    def evaluate(self, assignment: Dict[str, int]) -> int:
        return self.left.evaluate(assignment) + self.right.evaluate(assignment)

    def __str__(self) -> str:
        return f"({self.left} + {self.right})"

    def get_variables(self) -> Set[str]:
        return self.left.get_variables() | self.right.get_variables()


class Subtract(IntExpression):
    """Represents integer subtraction"""

    def __init__(self, left: IntExpression, right: IntExpression):
        self.left = left
        self.right = right

    def evaluate(self, assignment: Dict[str, int]) -> int:
        return self.left.evaluate(assignment) - self.right.evaluate(assignment)

    def __str__(self) -> str:
        return f"({self.left} - {self.right})"

    def get_variables(self) -> Set[str]:
        return self.left.get_variables() | self.right.get_variables()


class Multiply(IntExpression):
    """Represents integer multiplication"""

    def __init__(self, left: IntExpression, right: IntExpression):
        self.left = left
        self.right = right

    def evaluate(self, assignment: Dict[str, int]) -> int:
        return self.left.evaluate(assignment) * self.right.evaluate(assignment)

    def __str__(self) -> str:
        return f"({self.left} * {self.right})"

    def get_variables(self) -> Set[str]:
        return self.left.get_variables() | self.right.get_variables()


class Divide(IntExpression):
    """Represents integer division"""

    def __init__(self, left: IntExpression, right: IntExpression):
        self.left = left
        self.right = right

    def evaluate(self, assignment: Dict[str, int]) -> int:
        right_val = self.right.evaluate(assignment)
        if right_val == 0:
            raise ValueError("Division by zero")
        return self.left.evaluate(assignment) // right_val

    def __str__(self) -> str:
        return f"({self.left} / {self.right})"

    def get_variables(self) -> Set[str]:
        return self.left.get_variables() | self.right.get_variables()


# Comparison operators (return boolean formulas)


class Equals(Formula):
    """Represents equality comparison"""

    def __init__(self, left: IntExpression, right: IntExpression):
        self.left = left
        self.right = right

    def evaluate(self, assignment: Dict[str, Union[bool, int]]) -> bool:
        return self.left.evaluate(assignment) == self.right.evaluate(assignment)

    def __str__(self) -> str:
        return f"({self.left} = {self.right})"

    def get_variables(self) -> Set[str]:
        return self.left.get_variables() | self.right.get_variables()


class LessThan(Formula):
    """Represents less-than comparison"""

    def __init__(self, left: IntExpression, right: IntExpression):
        self.left = left
        self.right = right

    def evaluate(self, assignment: Dict[str, Union[bool, int]]) -> bool:
        return self.left.evaluate(assignment) < self.right.evaluate(assignment)

    def __str__(self) -> str:
        return f"({self.left} < {self.right})"

    def get_variables(self) -> Set[str]:
        return self.left.get_variables() | self.right.get_variables()


class LessThanOrEqual(Formula):
    """Represents less-than-or-equal comparison"""

    def __init__(self, left: IntExpression, right: IntExpression):
        self.left = left
        self.right = right

    def evaluate(self, assignment: Dict[str, Union[bool, int]]) -> bool:
        return self.left.evaluate(assignment) <= self.right.evaluate(assignment)

    def __str__(self) -> str:
        return f"({self.left} ≤ {self.right})"

    def get_variables(self) -> Set[str]:
        return self.left.get_variables() | self.right.get_variables()


class GreaterThan(Formula):
    """Represents greater-than comparison"""

    def __init__(self, left: IntExpression, right: IntExpression):
        self.left = left
        self.right = right

    def evaluate(self, assignment: Dict[str, Union[bool, int]]) -> bool:
        return self.left.evaluate(assignment) > self.right.evaluate(assignment)

    def __str__(self) -> str:
        return f"({self.left} > {self.right})"

    def get_variables(self) -> Set[str]:
        return self.left.get_variables() | self.right.get_variables()


class GreaterThanOrEqual(Formula):
    """Represents greater-than-or-equal comparison"""

    def __init__(self, left: IntExpression, right: IntExpression):
        self.left = left
        self.right = right

    def evaluate(self, assignment: Dict[str, Union[bool, int]]) -> bool:
        return self.left.evaluate(assignment) >= self.right.evaluate(assignment)

    def __str__(self) -> str:
        return f"({self.left} ≥ {self.right})"

    def get_variables(self) -> Set[str]:
        return self.left.get_variables() | self.right.get_variables()


class Not(Formula):
    """Represents logical negation"""

    def __init__(self, operand: Formula):
        self.operand = operand

    def evaluate(self, assignment: Dict[str, Union[bool, int]]) -> bool:
        return not self.operand.evaluate(assignment)

    def __str__(self) -> str:
        return f"¬{self.operand}"

    def get_variables(self) -> Set[str]:
        return self.operand.get_variables()


class And(Formula):
    """Represents logical conjunction"""

    def __init__(self, left: Formula, right: Formula):
        self.left = left
        self.right = right

    def evaluate(self, assignment: Dict[str, Union[bool, int]]) -> bool:
        return self.left.evaluate(assignment) and self.right.evaluate(assignment)

    def __str__(self) -> str:
        return f"({self.left} ∧ {self.right})"

    def get_variables(self) -> Set[str]:
        return self.left.get_variables() | self.right.get_variables()


class Or(Formula):
    """Represents logical disjunction"""

    def __init__(self, left: Formula, right: Formula):
        self.left = left
        self.right = right

    def evaluate(self, assignment: Dict[str, Union[bool, int]]) -> bool:
        return self.left.evaluate(assignment) or self.right.evaluate(assignment)

    def __str__(self) -> str:
        return f"({self.left} ∨ {self.right})"

    def get_variables(self) -> Set[str]:
        return self.left.get_variables() | self.right.get_variables()


class Implies(Formula):
    """Represents logical implication"""

    def __init__(self, left: Formula, right: Formula):
        self.left = left
        self.right = right

    def evaluate(self, assignment: Dict[str, Union[bool, int]]) -> bool:
        return not self.left.evaluate(assignment) or self.right.evaluate(assignment)

    def __str__(self) -> str:
        return f"({self.left} → {self.right})"

    def get_variables(self) -> Set[str]:
        return self.left.get_variables() | self.right.get_variables()


# Example usage
if __name__ == "__main__":
    # Example 1: Pure logical formula: (p ∧ q) → r
    print("=== Example 1: Logical Formula ===")
    p = Variable("p")
    q = Variable("q")
    r = Variable("r")

    formula1 = Implies(And(p, q), r)

    print(f"Formula: {formula1}")
    print(f"Variables: {formula1.get_variables()}")

    assignment1 = {"p": True, "q": True, "r": True}
    assignment2 = {"p": True, "q": True, "r": False}

    print(f"With {assignment1}: {formula1.evaluate(assignment1)}")
    print(f"With {assignment2}: {formula1.evaluate(assignment2)}")

    # Example 2: Integer expressions: (x + 5) * y
    print("\n=== Example 2: Integer Expression ===")
    x = IntVariable("x")
    y = IntVariable("y")
    five = IntConstant(5)

    expr = Multiply(Add(x, five), y)

    print(f"Expression: {expr}")
    print(f"Variables: {expr.get_variables()}")

    int_assignment = {"x": 3, "y": 4}
    print(f"With {int_assignment}: {expr.evaluate(int_assignment)}")

    # Example 3: Mixed formula with comparisons: (x + y < 10) ∧ (x > 0)
    print("\n=== Example 3: Mixed Formula ===")
    ten = IntConstant(10)
    zero = IntConstant(0)

    formula2 = And(LessThan(Add(x, y), ten), GreaterThan(x, zero))

    print(f"Formula: {formula2}")
    print(f"Variables: {formula2.get_variables()}")

    mixed_assignment1 = {"x": 3, "y": 4}
    mixed_assignment2 = {"x": 3, "y": 8}

    print(f"With {mixed_assignment1}: {formula2.evaluate(mixed_assignment1)}")
    print(f"With {mixed_assignment2}: {formula2.evaluate(mixed_assignment2)}")
