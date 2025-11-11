"""Logic and comparison nodes for Quiver Nodebook."""

from quiver.nodebook import Node, Schema, Input, Output, NodeType, node


@node("CompareNumbers")
class CompareNumbers(Node):
    """Compare two numbers."""

    schema = Schema(
        display_name="Compare Numbers",
        category="logic",
        description="Compare two numbers and return multiple comparison results",
        inputs=[
            Input.Number("a", default=0, tooltip="First number"),
            Input.Number("b", default=0, tooltip="Second number")
        ],
        outputs=[
            Output("equal", NodeType.BOOLEAN, tooltip="True if a == b"),
            Output("less_than", NodeType.BOOLEAN, tooltip="True if a < b"),
            Output("greater_than", NodeType.BOOLEAN, tooltip="True if a > b")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, a, b):
        return (a == b, a < b, a > b)


@node("IfThenElse")
class IfThenElse(Node):
    """Conditional node that returns one of two values based on condition."""

    schema = Schema(
        display_name="If-Then-Else",
        category="logic",
        description="Return 'then_value' if condition is true, otherwise 'else_value'",
        inputs=[
            Input.Boolean("condition", default=False, tooltip="Condition to check"),
            Input(name="then_value", type=NodeType.ANY, label="Then Value", default=1, tooltip="Value if condition is true"),
            Input(name="else_value", type=NodeType.ANY, label="Else Value", default=0, tooltip="Value if condition is false")
        ],
        outputs=[
            Output("result", NodeType.ANY, tooltip="Selected value")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, condition, then_value, else_value):
        return (then_value if condition else else_value,)


@node("And")
class And(Node):
    """Logical AND of two boolean values."""

    schema = Schema(
        display_name="AND",
        category="logic",
        description="Logical AND: true only if both inputs are true",
        inputs=[
            Input.Boolean("a", default=False, tooltip="First boolean"),
            Input.Boolean("b", default=False, tooltip="Second boolean")
        ],
        outputs=[
            Output("result", NodeType.BOOLEAN, tooltip="a AND b")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, a, b):
        return (a and b,)


@node("Or")
class Or(Node):
    """Logical OR of two boolean values."""

    schema = Schema(
        display_name="OR",
        category="logic",
        description="Logical OR: true if either input is true",
        inputs=[
            Input.Boolean("a", default=False, tooltip="First boolean"),
            Input.Boolean("b", default=False, tooltip="Second boolean")
        ],
        outputs=[
            Output("result", NodeType.BOOLEAN, tooltip="a OR b")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, a, b):
        return (a or b,)


@node("Not")
class Not(Node):
    """Logical NOT (negation)."""

    schema = Schema(
        display_name="NOT",
        category="logic",
        description="Logical NOT: invert a boolean value",
        inputs=[
            Input.Boolean("value", default=False, tooltip="Boolean to invert")
        ],
        outputs=[
            Output("result", NodeType.BOOLEAN, tooltip="NOT value")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, value):
        return (not value,)


@node("IsEmpty")
class IsEmpty(Node):
    """Check if a value is empty."""

    schema = Schema(
        display_name="Is Empty",
        category="logic",
        description="Check if a string, list, or dict is empty",
        inputs=[
            Input(name="value", type=NodeType.ANY, label="Value", default="", tooltip="Value to check")
        ],
        outputs=[
            Output("is_empty", NodeType.BOOLEAN, tooltip="True if value is empty")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, value):
        try:
            return (len(value) == 0,)
        except TypeError:
            # If len() doesn't work, check if None
            return (value is None,)


@node("Xor")
class Xor(Node):
    """Logical XOR (exclusive OR)."""

    schema = Schema(
        display_name="XOR",
        category="logic",
        description="Logical XOR: true if exactly one input is true",
        inputs=[
            Input.Boolean("a", default=False, tooltip="First boolean"),
            Input.Boolean("b", default=False, tooltip="Second boolean")
        ],
        outputs=[
            Output("result", NodeType.BOOLEAN, tooltip="a XOR b")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, a, b):
        return (a != b,)
