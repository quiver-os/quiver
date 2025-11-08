"""Tests for Quiver Nodebook node system."""

import pytest
from quiver.nodebook import Node, Schema, Input, Output, NodeType


class TestNodeType:
    """Test NodeType compatibility checking."""

    def test_exact_match(self):
        """Same types are compatible."""
        assert NodeType.STRING.is_compatible_with(NodeType.STRING)
        assert NodeType.NUMBER.is_compatible_with(NodeType.NUMBER)

    def test_any_accepts_all(self):
        """ANY type accepts everything."""
        assert NodeType.ANY.is_compatible_with(NodeType.STRING)
        assert NodeType.STRING.is_compatible_with(NodeType.ANY)

    def test_number_accepts_int_float(self):
        """NUMBER type accepts INT or FLOAT."""
        assert NodeType.NUMBER.is_compatible_with(NodeType.INT)
        assert NodeType.NUMBER.is_compatible_with(NodeType.FLOAT)
        assert NodeType.INT.is_compatible_with(NodeType.NUMBER)
        assert NodeType.FLOAT.is_compatible_with(NodeType.NUMBER)

    def test_incompatible_types(self):
        """Different types are incompatible."""
        assert not NodeType.STRING.is_compatible_with(NodeType.NUMBER)
        assert not NodeType.BOOLEAN.is_compatible_with(NodeType.INT)


class TestInput:
    """Test Input parameter definition."""

    def test_string_input(self):
        """Can create string input."""
        inp = Input.String("text", default="Hello", tooltip="Input text")

        assert inp.name == "text"
        assert inp.type == NodeType.STRING
        assert inp.default == "Hello"
        assert inp.tooltip == "Input text"

    def test_number_input(self):
        """Can create number input with constraints."""
        inp = Input.Number(
            "count",
            default=10,
            min=0,
            max=100,
            step=1,
            tooltip="Count value"
        )

        assert inp.name == "count"
        assert inp.type == NodeType.NUMBER
        assert inp.default == 10
        assert inp.min == 0
        assert inp.max == 100
        assert inp.step == 1

    def test_int_input(self):
        """Can create integer input."""
        inp = Input.Int("steps", default=20, min=1, max=1000)

        assert inp.name == "steps"
        assert inp.type == NodeType.INT
        assert inp.default == 20

    def test_boolean_input(self):
        """Can create boolean input."""
        inp = Input.Boolean("enabled", default=True, tooltip="Enable feature")

        assert inp.name == "enabled"
        assert inp.type == NodeType.BOOLEAN
        assert inp.default is True

    def test_auto_label(self):
        """Labels are auto-generated from names."""
        inp = Input.String("my_parameter")
        assert inp.label == "My Parameter"

    def test_custom_label(self):
        """Can provide custom label."""
        inp = Input.String("param", label="Custom Label")
        assert inp.label == "Custom Label"


class TestOutput:
    """Test Output definition."""

    def test_output_creation(self):
        """Can create output definition."""
        out = Output("result", NodeType.NUMBER, tooltip="The result")

        assert out.name == "result"
        assert out.type == NodeType.NUMBER
        assert out.tooltip == "The result"


class TestSchema:
    """Test Schema metadata."""

    def test_schema_creation(self):
        """Can create schema with full metadata."""
        schema = Schema(
            display_name="Add Numbers",
            category="math",
            description="Add two numbers together",
            inputs=[
                Input.Number("a", default=0),
                Input.Number("b", default=0)
            ],
            outputs=[
                Output("result", NodeType.NUMBER, tooltip="Sum of a and b")
            ],
            effects=[]
        )

        assert schema.display_name == "Add Numbers"
        assert schema.category == "math"
        assert len(schema.inputs) == 2
        assert len(schema.outputs) == 1

    def test_schema_to_dict(self):
        """Can serialize schema to dictionary."""
        schema = Schema(
            display_name="Test Node",
            category="test",
            description="Test",
            inputs=[Input.String("text")],
            outputs=[Output("result", NodeType.STRING)],
            effects=["pure"],
            cost=1.0,
            latency=100.0
        )

        data = schema.to_dict()

        assert data["display_name"] == "Test Node"
        assert data["category"] == "test"
        assert len(data["inputs"]) == 1
        assert len(data["outputs"]) == 1
        assert data["effects"] == ["pure"]
        assert data["cost"] == 1.0
        assert data["latency"] == 100.0

    def test_schema_from_dict(self):
        """Can deserialize schema from dictionary."""
        data = {
            "display_name": "Test Node",
            "category": "test",
            "description": "Test description",
            "inputs": [{
                "name": "text",
                "type": "STRING",
                "label": "Text",
                "default": "",
                "tooltip": "",
                "min": None,
                "max": None,
                "step": None,
                "multiline": False,
                "placeholder": "",
                "required": True
            }],
            "outputs": [{
                "name": "result",
                "type": "STRING",
                "tooltip": ""
            }],
            "effects": [],
            "cost": 0.0,
            "latency": 0.0,
            "color": "blue",
            "icon": ""
        }

        schema = Schema.from_dict(data)

        assert schema.display_name == "Test Node"
        assert len(schema.inputs) == 1
        assert schema.inputs[0].name == "text"


class TestNode:
    """Test Node base class."""

    def test_node_must_have_schema(self):
        """Node without schema raises error."""
        class InvalidNode(Node):
            def execute(self, **inputs):
                return (None,)

        with pytest.raises(AttributeError, match="must define a 'schema'"):
            InvalidNode()

    def test_node_must_implement_execute(self):
        """Node without execute() raises error."""
        class IncompleteNode(Node):
            schema = Schema(
                display_name="Test",
                category="test",
                description="Test",
                inputs=[],
                outputs=[]
            )

        node = IncompleteNode()
        with pytest.raises(NotImplementedError, match="must implement execute"):
            node.execute()

    def test_simple_node(self):
        """Can create and execute a simple node."""
        class AddNumbers(Node):
            schema = Schema(
                display_name="Add Numbers",
                category="math",
                description="Add two numbers",
                inputs=[
                    Input.Number("a", default=0),
                    Input.Number("b", default=0)
                ],
                outputs=[
                    Output("result", NodeType.NUMBER)
                ]
            )

            def execute(self, a, b):
                return (a + b,)

        node = AddNumbers()
        result = node.execute(a=5, b=3)
        assert result == (8,)

    def test_node_with_defaults(self):
        """Node uses default values when not provided."""
        class GreetNode(Node):
            schema = Schema(
                display_name="Greet",
                category="text",
                description="Greet someone",
                inputs=[
                    Input.String("name", default="World")
                ],
                outputs=[
                    Output("greeting", NodeType.STRING)
                ]
            )

            def execute(self, name):
                return (f"Hello, {name}!",)

        node = GreetNode()
        result = node.execute(name="Alice")
        assert result == ("Hello, Alice!",)

    def test_validate_inputs_missing_required(self):
        """Validation fails if required input missing."""
        class RequiredInputNode(Node):
            schema = Schema(
                display_name="Test",
                category="test",
                description="Test",
                inputs=[
                    Input.String("required_param", required=True)
                ],
                outputs=[]
            )

            def execute(self, required_param):
                return ()

        node = RequiredInputNode()
        with pytest.raises(ValueError, match="Missing required input"):
            node.validate_inputs()

    def test_validate_inputs_number_constraints(self):
        """Validation checks number constraints."""
        class ConstrainedNode(Node):
            schema = Schema(
                display_name="Test",
                category="test",
                description="Test",
                inputs=[
                    Input.Number("value", min=0, max=100)
                ],
                outputs=[]
            )

            def execute(self, value):
                return ()

        node = ConstrainedNode()

        # Below minimum
        with pytest.raises(ValueError, match="below minimum"):
            node.validate_inputs(value=-1)

        # Above maximum
        with pytest.raises(ValueError, match="above maximum"):
            node.validate_inputs(value=101)

        # Within range (no error)
        node.validate_inputs(value=50)

    def test_node_repr(self):
        """Node has readable repr."""
        class TestNode(Node):
            schema = Schema(
                display_name="Test Node",
                category="test",
                description="Test",
                inputs=[],
                outputs=[]
            )

            def execute(self):
                return ()

        node = TestNode()
        assert "TestNode" in repr(node)
        assert "Test Node" in repr(node)
