"""Context management for interprocedural analysis."""

from dataclasses import dataclass
from typing import List, Optional, Tuple


@dataclass(frozen=True)
class Context:
    """Calling context for interprocedural analysis using call strings.

    A context represents a specific calling context for a function, distinguished
    by the sequence of call sites that led to this function invocation.

    Example:
        main() calls f() at line 5 → Context("f", (5,))
        f() calls g() at line 12 → Context("g", (5, 12))
        main() calls f() at line 8 → Context("f", (8,)) - different context!
    """

    function_name: str
    call_string: Tuple[int, ...]  # Tuple of call site line numbers (hashable)

    # Class-level configuration
    CALL_STRING_CUTOFF = 2

    @staticmethod
    def get_context(
        fn_name: str, calling_ctx: Optional["Context"], call_site: int
    ) -> "Context":
        """Create a new context by extending the calling context with a new call site.

        This method implements call string construction for context-sensitive
        interprocedural analysis. It maintains bounded call strings by truncating
        to the cutoff length.

        TODO: Implement context creation with call string cutoff of 2.
        Handle main function (calling_ctx is None) and regular function calls.

        Args:
            fn_name: Name of the function being called
            calling_ctx: The context from which this function is being called (None for main)
            call_site: Line number of the call site

        Returns:
            New context with extended call string, truncated if necessary
        """
        # TODO: Implement get_context method
        raise NotImplementedError("Students must implement get_context method")

    @staticmethod
    def main_context() -> "Context":
        """Create the initial context for the main function.

        Returns:
            Context for main function with empty call string
        """
        return Context("main", ())

    def __str__(self) -> str:
        """String representation for debugging and display."""
        call_str = ", ".join(map(str, self.call_string)) if self.call_string else "∅"
        return f"Context({self.function_name}, [{call_str}])"

    def __repr__(self) -> str:
        """Official string representation."""
        return f"Context(function_name='{self.function_name}', call_string={self.call_string})"
