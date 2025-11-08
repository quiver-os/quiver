"""Constant and utility nodes for Quiver Nodebook."""

from quiver.nodebook import Node, Schema, Input, Output, NodeType, node


@node("NumberConstant")
class NumberConstant(Node):
    """Output a constant number value."""

    schema = Schema(
        display_name="Number",
        category="constants",
        description="A constant number value",
        inputs=[
            Input.Number("value", default=0, tooltip="Number value")
        ],
        outputs=[
            Output("output", NodeType.NUMBER, tooltip="The number")
        ],
        effects=["pure"],
        cost=0.0,
        latency=0.0
    )

    def execute(self, value):
        return (value,)


@node("TextConstant")
class TextConstant(Node):
    """Output a constant text value."""

    schema = Schema(
        display_name="Text",
        category="constants",
        description="A constant text value",
        inputs=[
            Input.String("value", default="", multiline=True, tooltip="Text value")
        ],
        outputs=[
            Output("output", NodeType.STRING, tooltip="The text")
        ],
        effects=["pure"],
        cost=0.0,
        latency=0.0
    )

    def execute(self, value):
        return (value,)


@node("BooleanConstant")
class BooleanConstant(Node):
    """Output a constant boolean value."""

    schema = Schema(
        display_name="Boolean",
        category="constants",
        description="A constant true/false value",
        inputs=[
            Input.Boolean("value", default=False, tooltip="Boolean value")
        ],
        outputs=[
            Output("output", NodeType.BOOLEAN, tooltip="The boolean")
        ],
        effects=["pure"],
        cost=0.0,
        latency=0.0
    )

    def execute(self, value):
        return (value,)


@node("PrintValue")
class PrintValue(Node):
    """Print a value and pass it through (useful for debugging)."""

    schema = Schema(
        display_name="Print Value",
        category="debug",
        description="Print a value to console and pass it through",
        inputs=[
            Input(name="value", type=NodeType.ANY, label="Value", default="", tooltip="Value to print"),
            Input.String("label", default="", required=False, tooltip="Optional label")
        ],
        outputs=[
            Output("output", NodeType.ANY, tooltip="The same value (passed through)")
        ],
        effects=["io"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, value, label=""):
        if label:
            print(f"{label}: {value}")
        else:
            print(value)
        return (value,)


@node("Comment")
class Comment(Node):
    """A comment node for documentation (does nothing)."""

    schema = Schema(
        display_name="Comment",
        category="debug",
        description="Add a comment to your workflow for documentation",
        inputs=[
            Input.String("comment", default="", multiline=True, tooltip="Comment text")
        ],
        outputs=[],
        effects=["pure"],
        cost=0.0,
        latency=0.0
    )

    def execute(self, comment):
        # Comment nodes don't produce output
        return ()
