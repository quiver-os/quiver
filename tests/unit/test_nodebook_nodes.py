"""Tests for example Quiver Nodebook nodes."""

import pytest
from quiver.nodebook import registry
from quiver.nodebook.nodes import math, text, logic, data, constants


class TestNodeRegistration:
    """Test that all example nodes are properly registered."""

    def test_math_nodes_registered(self):
        """Math nodes are registered."""
        assert "AddNumbers" in registry
        assert "SubtractNumbers" in registry
        assert "MultiplyNumbers" in registry
        assert "DivideNumbers" in registry
        assert "PowerOf" in registry
        assert "Absolute" in registry
        assert "MinMax" in registry

    def test_text_nodes_registered(self):
        """Text nodes are registered."""
        assert "ConcatenateText" in registry
        assert "FormatText" in registry
        assert "TextLength" in registry
        assert "UpperCase" in registry
        assert "LowerCase" in registry
        assert "SplitText" in registry
        assert "ReplaceText" in registry

    def test_logic_nodes_registered(self):
        """Logic nodes are registered."""
        assert "CompareNumbers" in registry
        assert "IfThenElse" in registry
        assert "And" in registry
        assert "Or" in registry
        assert "Not" in registry
        assert "IsEmpty" in registry

    def test_data_nodes_registered(self):
        """Data nodes are registered."""
        assert "CreateList" in registry
        assert "GetListItem" in registry
        assert "ListLength" in registry
        assert "FilterByThreshold" in registry
        assert "SumList" in registry
        assert "CreateDict" in registry
        assert "GetDictValue" in registry

    def test_constant_nodes_registered(self):
        """Constant nodes are registered."""
        assert "NumberConstant" in registry
        assert "TextConstant" in registry
        assert "BooleanConstant" in registry
        assert "PrintValue" in registry
        assert "Comment" in registry

    def test_all_nodes_have_schemas(self):
        """All registered nodes have valid schemas."""
        for node_id in registry.list_nodes():
            schema = registry.get_schema(node_id)
            assert "display_name" in schema
            assert "category" in schema
            assert "inputs" in schema
            assert "outputs" in schema


class TestMathNodes:
    """Test math node execution."""

    def test_add_numbers(self):
        """AddNumbers executes correctly."""
        node_class = registry.get("AddNumbers")
        node = node_class()
        result = node.execute(a=5, b=3)
        assert result == (8,)

    def test_multiply_numbers(self):
        """MultiplyNumbers executes correctly."""
        node_class = registry.get("MultiplyNumbers")
        node = node_class()
        result = node.execute(a=6, b=7)
        assert result == (42,)

    def test_divide_numbers(self):
        """DivideNumbers returns quotient and remainder."""
        node_class = registry.get("DivideNumbers")
        node = node_class()
        result = node.execute(dividend=17, divisor=5)
        assert result == (3, 2)

    def test_divide_by_zero_raises(self):
        """DivideNumbers raises error on division by zero."""
        node_class = registry.get("DivideNumbers")
        node = node_class()
        with pytest.raises(ValueError, match="divide by zero"):
            node.execute(dividend=10, divisor=0)

    def test_power_of(self):
        """PowerOf executes correctly."""
        node_class = registry.get("PowerOf")
        node = node_class()
        result = node.execute(base=2, exponent=3)
        assert result == (8,)

    def test_min_max(self):
        """MinMax returns both min and max."""
        node_class = registry.get("MinMax")
        node = node_class()
        result = node.execute(a=5, b=10)
        assert result == (5, 10)


class TestTextNodes:
    """Test text node execution."""

    def test_concatenate_text(self):
        """ConcatenateText joins strings."""
        node_class = registry.get("ConcatenateText")
        node = node_class()
        result = node.execute(text1="Hello", text2="World", separator=" ")
        assert result == ("Hello World",)

    def test_format_text(self):
        """FormatText uses template."""
        node_class = registry.get("FormatText")
        node = node_class()
        result = node.execute(template="Result: {value}", value=42)
        assert result == ("Result: 42",)

    def test_text_length(self):
        """TextLength counts characters."""
        node_class = registry.get("TextLength")
        node = node_class()
        result = node.execute(text="Hello")
        assert result == (5,)

    def test_upper_case(self):
        """UpperCase converts to uppercase."""
        node_class = registry.get("UpperCase")
        node = node_class()
        result = node.execute(text="hello")
        assert result == ("HELLO",)

    def test_split_text(self):
        """SplitText splits by separator."""
        node_class = registry.get("SplitText")
        node = node_class()
        result = node.execute(text="a,b,c", separator=",")
        assert result == (["a", "b", "c"],)


class TestLogicNodes:
    """Test logic node execution."""

    def test_compare_numbers(self):
        """CompareNumbers returns all comparisons."""
        node_class = registry.get("CompareNumbers")
        node = node_class()

        result = node.execute(a=5, b=10)
        assert result == (False, True, False)  # not equal, less than, not greater than

        result = node.execute(a=10, b=10)
        assert result == (True, False, False)  # equal, not less, not greater

    def test_if_then_else(self):
        """IfThenElse returns correct branch."""
        node_class = registry.get("IfThenElse")
        node = node_class()

        result = node.execute(condition=True, then_value=10, else_value=20)
        assert result == (10,)

        result = node.execute(condition=False, then_value=10, else_value=20)
        assert result == (20,)

    def test_and(self):
        """AND logic gate."""
        node_class = registry.get("And")
        node = node_class()

        assert node.execute(a=True, b=True) == (True,)
        assert node.execute(a=True, b=False) == (False,)
        assert node.execute(a=False, b=True) == (False,)
        assert node.execute(a=False, b=False) == (False,)

    def test_or(self):
        """OR logic gate."""
        node_class = registry.get("Or")
        node = node_class()

        assert node.execute(a=True, b=True) == (True,)
        assert node.execute(a=True, b=False) == (True,)
        assert node.execute(a=False, b=True) == (True,)
        assert node.execute(a=False, b=False) == (False,)

    def test_not(self):
        """NOT logic gate."""
        node_class = registry.get("Not")
        node = node_class()

        assert node.execute(value=True) == (False,)
        assert node.execute(value=False) == (True,)

    def test_is_empty(self):
        """IsEmpty checks emptiness."""
        node_class = registry.get("IsEmpty")
        node = node_class()

        assert node.execute(value="") == (True,)
        assert node.execute(value="hello") == (False,)
        assert node.execute(value=[]) == (True,)
        assert node.execute(value=[1, 2]) == (False,)


class TestDataNodes:
    """Test data node execution."""

    def test_create_list(self):
        """CreateList creates a list."""
        node_class = registry.get("CreateList")
        node = node_class()

        result = node.execute(item1=1, item2=2, item3=3)
        assert result == ([1, 2, 3],)

    def test_get_list_item(self):
        """GetListItem retrieves by index."""
        node_class = registry.get("GetListItem")
        node = node_class()

        result = node.execute(list=[10, 20, 30], index=1)
        assert result == (20,)

    def test_list_length(self):
        """ListLength counts items."""
        node_class = registry.get("ListLength")
        node = node_class()

        result = node.execute(list=[1, 2, 3, 4, 5])
        assert result == (5,)

    def test_filter_by_threshold(self):
        """FilterByThreshold filters numbers."""
        node_class = registry.get("FilterByThreshold")
        node = node_class()

        result = node.execute(numbers=[1, 5, 10, 15, 20], threshold=10)
        assert result == ([10, 15, 20], 3)

    def test_sum_list(self):
        """SumList sums numbers."""
        node_class = registry.get("SumList")
        node = node_class()

        result = node.execute(numbers=[1, 2, 3, 4, 5])
        assert result == (15, 5)

    def test_create_dict(self):
        """CreateDict creates dictionary."""
        node_class = registry.get("CreateDict")
        node = node_class()

        result = node.execute(key1="name", value1="Alice", key2="age", value2=30)
        assert result == ({"name": "Alice", "age": 30},)

    def test_get_dict_value(self):
        """GetDictValue retrieves by key."""
        node_class = registry.get("GetDictValue")
        node = node_class()

        result = node.execute(dict={"name": "Alice", "age": 30}, key="name")
        assert result == ("Alice", True)

        result = node.execute(dict={"name": "Alice"}, key="missing")
        assert result == (None, False)


class TestConstantNodes:
    """Test constant node execution."""

    def test_number_constant(self):
        """NumberConstant outputs number."""
        node_class = registry.get("NumberConstant")
        node = node_class()

        result = node.execute(value=42)
        assert result == (42,)

    def test_text_constant(self):
        """TextConstant outputs text."""
        node_class = registry.get("TextConstant")
        node = node_class()

        result = node.execute(value="Hello, World!")
        assert result == ("Hello, World!",)

    def test_boolean_constant(self):
        """BooleanConstant outputs boolean."""
        node_class = registry.get("BooleanConstant")
        node = node_class()

        result = node.execute(value=True)
        assert result == (True,)

    def test_print_value(self, capsys):
        """PrintValue prints and passes through."""
        node_class = registry.get("PrintValue")
        node = node_class()

        result = node.execute(value=42, label="Answer")
        assert result == (42,)

        captured = capsys.readouterr()
        assert "Answer: 42" in captured.out

    def test_comment(self):
        """Comment node executes without output."""
        node_class = registry.get("Comment")
        node = node_class()

        result = node.execute(comment="This is a comment")
        assert result == ()
