"""Data manipulation nodes for Quiver Nodebook."""

from quiver.nodebook import Node, Schema, Input, Output, NodeType, node


@node("CreateList")
class CreateList(Node):
    """Create a list from individual values."""

    schema = Schema(
        display_name="Create List",
        category="data",
        description="Create a list from up to 5 values",
        inputs=[
            Input(name="item1", type=NodeType.ANY, label="Item 1", default=None, required=False, tooltip="First item"),
            Input(name="item2", type=NodeType.ANY, label="Item 2", default=None, required=False, tooltip="Second item"),
            Input(name="item3", type=NodeType.ANY, label="Item 3", default=None, required=False, tooltip="Third item"),
            Input(name="item4", type=NodeType.ANY, label="Item 4", default=None, required=False, tooltip="Fourth item"),
            Input(name="item5", type=NodeType.ANY, label="Item 5", default=None, required=False, tooltip="Fifth item")
        ],
        outputs=[
            Output("list", NodeType.LIST, tooltip="Created list")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, item1=None, item2=None, item3=None, item4=None, item5=None):
        items = [item1, item2, item3, item4, item5]
        # Filter out None values
        result = [item for item in items if item is not None]
        return (result,)


@node("GetListItem")
class GetListItem(Node):
    """Get an item from a list by index."""

    schema = Schema(
        display_name="Get List Item",
        category="data",
        description="Get an item from a list at the specified index",
        inputs=[
            Input(name="list", type=NodeType.LIST, label="List", default=[], tooltip="Input list"),
            Input.Int("index", default=0, min=0, tooltip="Index to retrieve")
        ],
        outputs=[
            Output("item", NodeType.ANY, tooltip="Item at index")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, list, index):
        if index >= len(list):
            raise IndexError(f"Index {index} out of range for list of length {len(list)}")
        return (list[index],)


@node("ListLength")
class ListLength(Node):
    """Get the length of a list."""

    schema = Schema(
        display_name="List Length",
        category="data",
        description="Count the number of items in a list",
        inputs=[
            Input(name="list", type=NodeType.LIST, label="List", default=[], tooltip="Input list")
        ],
        outputs=[
            Output("length", NodeType.INT, tooltip="Number of items")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, list):
        return (len(list),)


@node("FilterByThreshold")
class FilterByThreshold(Node):
    """Filter a list of numbers by a threshold."""

    schema = Schema(
        display_name="Filter by Threshold",
        category="data",
        description="Filter numbers that are greater than or equal to threshold",
        inputs=[
            Input(name="numbers", type=NodeType.LIST, label="Numbers", default=[], tooltip="List of numbers"),
            Input.Number("threshold", default=0, tooltip="Threshold value")
        ],
        outputs=[
            Output("filtered", NodeType.LIST, tooltip="Filtered numbers"),
            Output("count", NodeType.INT, tooltip="Count of filtered items")
        ],
        effects=["pure"],
        cost=0.0,
        latency=2.0
    )

    def execute(self, numbers, threshold):
        filtered = [n for n in numbers if n >= threshold]
        return (filtered, len(filtered))


@node("SumList")
class SumList(Node):
    """Sum all numbers in a list."""

    schema = Schema(
        display_name="Sum List",
        category="data",
        description="Calculate the sum of all numbers in a list",
        inputs=[
            Input(name="numbers", type=NodeType.LIST, label="Numbers", default=[], tooltip="List of numbers")
        ],
        outputs=[
            Output("sum", NodeType.NUMBER, tooltip="Sum of all numbers"),
            Output("count", NodeType.INT, tooltip="Count of numbers")
        ],
        effects=["pure"],
        cost=0.0,
        latency=2.0
    )

    def execute(self, numbers):
        if not numbers:
            return (0, 0)
        return (sum(numbers), len(numbers))


@node("CreateDict")
class CreateDict(Node):
    """Create a dictionary from key-value pairs."""

    schema = Schema(
        display_name="Create Dictionary",
        category="data",
        description="Create a dictionary with up to 3 key-value pairs",
        inputs=[
            Input.String("key1", default="", required=False, tooltip="First key"),
            Input(name="value1", type=NodeType.ANY, label="Value 1", default=None, required=False, tooltip="First value"),
            Input.String("key2", default="", required=False, tooltip="Second key"),
            Input(name="value2", type=NodeType.ANY, label="Value 2", default=None, required=False, tooltip="Second value"),
            Input.String("key3", default="", required=False, tooltip="Third key"),
            Input(name="value3", type=NodeType.ANY, label="Value 3", default=None, required=False, tooltip="Third value")
        ],
        outputs=[
            Output("dict", NodeType.DICT, tooltip="Created dictionary")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, key1="", value1=None, key2="", value2=None, key3="", value3=None):
        result = {}
        if key1:
            result[key1] = value1
        if key2:
            result[key2] = value2
        if key3:
            result[key3] = value3
        return (result,)


@node("GetDictValue")
class GetDictValue(Node):
    """Get a value from a dictionary by key."""

    schema = Schema(
        display_name="Get Dict Value",
        category="data",
        description="Get a value from a dictionary using a key",
        inputs=[
            Input(name="dict", type=NodeType.DICT, label="Dictionary", default={}, tooltip="Input dictionary"),
            Input.String("key", default="", tooltip="Key to retrieve")
        ],
        outputs=[
            Output("value", NodeType.ANY, tooltip="Value at key"),
            Output("found", NodeType.BOOLEAN, tooltip="True if key exists")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, dict, key):
        if key in dict:
            return (dict[key], True)
        return (None, False)


@node("AppendToList")
class AppendToList(Node):
    """Append an item to a list."""

    schema = Schema(
        display_name="Append to List",
        category="data",
        description="Add an item to the end of a list",
        inputs=[
            Input(name="list", type=NodeType.LIST, label="List", default=[], tooltip="Input list"),
            Input(name="item", type=NodeType.ANY, label="Item", default=None, tooltip="Item to append")
        ],
        outputs=[
            Output("result", NodeType.LIST, tooltip="List with item appended")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, list, item):
        result = list.copy()
        result.append(item)
        return (result,)


@node("JoinList")
class JoinList(Node):
    """Join list items into a string."""

    schema = Schema(
        display_name="Join List",
        category="data",
        description="Join list items into a string with separator",
        inputs=[
            Input(name="list", type=NodeType.LIST, label="List", default=[], tooltip="List of items to join"),
            Input.String("separator", default=", ", tooltip="Separator between items")
        ],
        outputs=[
            Output("result", NodeType.STRING, tooltip="Joined string")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, list, separator):
        # Convert all items to strings
        str_items = [str(item) for item in list]
        return (separator.join(str_items),)


@node("ReverseList")
class ReverseList(Node):
    """Reverse the order of items in a list."""

    schema = Schema(
        display_name="Reverse List",
        category="data",
        description="Reverse the order of items in a list",
        inputs=[
            Input(name="list", type=NodeType.LIST, label="List", default=[], tooltip="Input list")
        ],
        outputs=[
            Output("result", NodeType.LIST, tooltip="Reversed list")
        ],
        effects=["pure"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, list):
        result = list.copy()
        result.reverse()
        return (result,)


@node("AverageList")
class AverageList(Node):
    """Calculate the average of numbers in a list."""

    schema = Schema(
        display_name="Average List",
        category="data",
        description="Calculate the average (mean) of numbers in a list",
        inputs=[
            Input(name="numbers", type=NodeType.LIST, label="Numbers", default=[], tooltip="List of numbers")
        ],
        outputs=[
            Output("average", NodeType.NUMBER, tooltip="Average value"),
            Output("count", NodeType.INT, tooltip="Count of numbers")
        ],
        effects=["pure"],
        cost=0.0,
        latency=2.0
    )

    def execute(self, numbers):
        if not numbers:
            return (0, 0)
        return (sum(numbers) / len(numbers), len(numbers))
