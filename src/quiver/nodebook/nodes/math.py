"""Math operation nodes for Quiver Nodebook."""

from quiver.nodebook import Node, Schema, Input, Output, NodeType, node


@node("AddNumbers")
class AddNumbers(Node):
    """Add two numbers together."""

    schema = Schema(
        display_name="Add Numbers",
        category="math",
        description="Add two numbers together",
        inputs=[
            Input.Number("a", default=0, tooltip="First number"),
            Input.Number("b", default=0, tooltip="Second number")
        ],
        outputs=[
            Output("result", NodeType.NUMBER, tooltip="Sum of a and b")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, a, b):
        return (a + b,)


@node("SubtractNumbers")
class SubtractNumbers(Node):
    """Subtract two numbers."""

    schema = Schema(
        display_name="Subtract Numbers",
        category="math",
        description="Subtract b from a",
        inputs=[
            Input.Number("a", default=0, tooltip="Number to subtract from"),
            Input.Number("b", default=0, tooltip="Number to subtract")
        ],
        outputs=[
            Output("result", NodeType.NUMBER, tooltip="Difference (a - b)")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, a, b):
        return (a - b,)


@node("MultiplyNumbers")
class MultiplyNumbers(Node):
    """Multiply two numbers."""

    schema = Schema(
        display_name="Multiply Numbers",
        category="math",
        description="Multiply two numbers together",
        inputs=[
            Input.Number("a", default=1, tooltip="First number"),
            Input.Number("b", default=1, tooltip="Second number")
        ],
        outputs=[
            Output("result", NodeType.NUMBER, tooltip="Product of a and b")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, a, b):
        return (a * b,)


@node("DivideNumbers")
class DivideNumbers(Node):
    """Divide two numbers with quotient and remainder."""

    schema = Schema(
        display_name="Divide Numbers",
        category="math",
        description="Divide two numbers (integer division)",
        inputs=[
            Input.Number("dividend", default=10, tooltip="Number to divide"),
            Input.Number("divisor", default=2, min=1, tooltip="Number to divide by (must be non-zero)")
        ],
        outputs=[
            Output("quotient", NodeType.NUMBER, tooltip="Result of division"),
            Output("remainder", NodeType.NUMBER, tooltip="Remainder after division")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, dividend, divisor):
        if divisor == 0:
            raise ValueError("Cannot divide by zero")
        return (dividend // divisor, dividend % divisor)


@node("PowerOf")
class PowerOf(Node):
    """Raise a number to a power."""

    schema = Schema(
        display_name="Power",
        category="math",
        description="Raise base to the power of exponent",
        inputs=[
            Input.Number("base", default=2, tooltip="Base number"),
            Input.Number("exponent", default=2, tooltip="Exponent")
        ],
        outputs=[
            Output("result", NodeType.NUMBER, tooltip="base ^ exponent")
        ],
        effects=["pure"],
        cost=0.0,
        latency=2.0
    )

    def execute(self, base, exponent):
        return (base ** exponent,)


@node("Absolute")
class Absolute(Node):
    """Get absolute value of a number."""

    schema = Schema(
        display_name="Absolute Value",
        category="math",
        description="Get the absolute value of a number",
        inputs=[
            Input.Number("value", default=0, tooltip="Input number")
        ],
        outputs=[
            Output("result", NodeType.NUMBER, tooltip="Absolute value")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, value):
        return (abs(value),)


@node("MinMax")
class MinMax(Node):
    """Find minimum and maximum of two numbers."""

    schema = Schema(
        display_name="Min/Max",
        category="math",
        description="Find minimum and maximum of two numbers",
        inputs=[
            Input.Number("a", default=0, tooltip="First number"),
            Input.Number("b", default=0, tooltip="Second number")
        ],
        outputs=[
            Output("min", NodeType.NUMBER, tooltip="Minimum value"),
            Output("max", NodeType.NUMBER, tooltip="Maximum value")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, a, b):
        return (min(a, b), max(a, b))


@node("Modulo")
class Modulo(Node):
    """Get the remainder of division."""

    schema = Schema(
        display_name="Modulo",
        category="math",
        description="Get the remainder of a divided by b",
        inputs=[
            Input.Number("a", default=10, tooltip="Dividend"),
            Input.Number("b", default=3, tooltip="Divisor")
        ],
        outputs=[
            Output("remainder", NodeType.NUMBER, tooltip="Remainder of a / b")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, a, b):
        if b == 0:
            raise ValueError("Cannot divide by zero")
        return (a % b,)


@node("Round")
class Round(Node):
    """Round a number to specified decimal places."""

    schema = Schema(
        display_name="Round",
        category="math",
        description="Round a number to specified decimal places",
        inputs=[
            Input.Number("value", default=0, tooltip="Number to round"),
            Input.Int("decimals", default=0, min=0, tooltip="Number of decimal places")
        ],
        outputs=[
            Output("result", NodeType.NUMBER, tooltip="Rounded number")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, value, decimals):
        return (round(value, decimals),)


@node("SquareRoot")
class SquareRoot(Node):
    """Calculate the square root of a number."""

    schema = Schema(
        display_name="Square Root",
        category="math",
        description="Calculate the square root of a number",
        inputs=[
            Input.Number("value", default=0, min=0, tooltip="Input value (must be non-negative)")
        ],
        outputs=[
            Output("result", NodeType.NUMBER, tooltip="Square root of value")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, value):
        if value < 0:
            raise ValueError("Cannot take square root of negative number")
        return (value ** 0.5,)
