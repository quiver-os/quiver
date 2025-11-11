"""Text operation nodes for Quiver Nodebook."""

from quiver.nodebook import Node, Schema, Input, Output, NodeType, node


@node("ConcatenateText")
class ConcatenateText(Node):
    """Concatenate two strings."""

    schema = Schema(
        display_name="Concatenate Text",
        category="text",
        description="Join two text strings together",
        inputs=[
            Input.String("text1", default="", tooltip="First text"),
            Input.String("text2", default="", tooltip="Second text"),
            Input.String("separator", default="", tooltip="Separator between texts")
        ],
        outputs=[
            Output("result", NodeType.STRING, tooltip="Concatenated text")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, text1, text2, separator):
        return (text1 + separator + text2,)


@node("FormatText")
class FormatText(Node):
    """Format text using template and value."""

    schema = Schema(
        display_name="Format Text",
        category="text",
        description="Format text using a template with {value} placeholder",
        inputs=[
            Input.String("template", default="Result: {value}", tooltip="Template with {value} placeholder"),
            Input(name="value", type=NodeType.ANY, label="Value", default="", tooltip="Value to insert")
        ],
        outputs=[
            Output("result", NodeType.STRING, tooltip="Formatted text")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, template, value):
        return (template.format(value=value),)


@node("TextLength")
class TextLength(Node):
    """Get the length of a text string."""

    schema = Schema(
        display_name="Text Length",
        category="text",
        description="Count the number of characters in text",
        inputs=[
            Input.String("text", default="", tooltip="Input text")
        ],
        outputs=[
            Output("length", NodeType.INT, tooltip="Number of characters")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, text):
        return (len(text),)


@node("UpperCase")
class UpperCase(Node):
    """Convert text to uppercase."""

    schema = Schema(
        display_name="Uppercase",
        category="text",
        description="Convert text to uppercase",
        inputs=[
            Input.String("text", default="", tooltip="Input text")
        ],
        outputs=[
            Output("result", NodeType.STRING, tooltip="Uppercase text")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, text):
        return (text.upper(),)


@node("LowerCase")
class LowerCase(Node):
    """Convert text to lowercase."""

    schema = Schema(
        display_name="Lowercase",
        category="text",
        description="Convert text to lowercase",
        inputs=[
            Input.String("text", default="", tooltip="Input text")
        ],
        outputs=[
            Output("result", NodeType.STRING, tooltip="Lowercase text")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, text):
        return (text.lower(),)


@node("SplitText")
class SplitText(Node):
    """Split text by a separator."""

    schema = Schema(
        display_name="Split Text",
        category="text",
        description="Split text into a list of parts",
        inputs=[
            Input.String("text", default="", tooltip="Text to split"),
            Input.String("separator", default=",", tooltip="Separator to split by")
        ],
        outputs=[
            Output("parts", NodeType.LIST, tooltip="List of text parts")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, text, separator):
        return (text.split(separator),)


@node("ReplaceText")
class ReplaceText(Node):
    """Replace occurrences of a substring."""

    schema = Schema(
        display_name="Replace Text",
        category="text",
        description="Replace all occurrences of old with new",
        inputs=[
            Input.String("text", default="", tooltip="Input text"),
            Input.String("old", default="", tooltip="Text to replace"),
            Input.String("new", default="", tooltip="Replacement text")
        ],
        outputs=[
            Output("result", NodeType.STRING, tooltip="Text with replacements")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, text, old, new):
        return (text.replace(old, new),)


@node("TrimText")
class TrimText(Node):
    """Remove whitespace from the beginning and end of text."""

    schema = Schema(
        display_name="Trim Text",
        category="text",
        description="Remove leading and trailing whitespace",
        inputs=[
            Input.String("text", default="", tooltip="Input text")
        ],
        outputs=[
            Output("result", NodeType.STRING, tooltip="Trimmed text")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, text):
        return (text.strip(),)


@node("ContainsText")
class ContainsText(Node):
    """Check if text contains a substring."""

    schema = Schema(
        display_name="Contains Text",
        category="text",
        description="Check if text contains a substring",
        inputs=[
            Input.String("text", default="", tooltip="Text to search in"),
            Input.String("substring", default="", tooltip="Substring to search for")
        ],
        outputs=[
            Output("contains", NodeType.BOOLEAN, tooltip="True if substring is found"),
            Output("count", NodeType.INT, tooltip="Number of occurrences")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, text, substring):
        contains = substring in text
        count = text.count(substring)
        return (contains, count)
