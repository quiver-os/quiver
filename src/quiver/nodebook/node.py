"""
Node system for Quiver Nodebook.

Defines the core abstractions:
- NodeType: Type system for inputs/outputs
- Input: Input parameter definition
- Output: Output definition
- Schema: Node metadata
- Node: Base class for all nodes
"""

from dataclasses import dataclass, field, asdict
from typing import Any, List, Optional
from enum import StrEnum


class NodeType(StrEnum):
    """Type system for node inputs/outputs.

    Uses semantic names (STRING, NUMBER) not technical ones (Tensor, DataFrame).
    Follows ComfyUI pattern for accessibility.
    """

    # Primitives
    STRING = "STRING"
    NUMBER = "NUMBER"  # Accepts int or float
    INT = "INT"
    FLOAT = "FLOAT"
    BOOLEAN = "BOOLEAN"

    # Collections
    LIST = "LIST"
    DICT = "DICT"

    # Special
    ANY = "ANY"  # Escape hatch (use sparingly)

    def is_compatible_with(self, other: "NodeType") -> bool:
        """Check if this type can connect to another type."""
        # ANY accepts everything
        if self == NodeType.ANY or other == NodeType.ANY:
            return True

        # NUMBER accepts INT or FLOAT
        if self == NodeType.NUMBER and other in (NodeType.INT, NodeType.FLOAT):
            return True
        if other == NodeType.NUMBER and self in (NodeType.INT, NodeType.FLOAT):
            return True

        # Otherwise must be exact match
        return self == other


@dataclass
class Input:
    """Input parameter definition.

    Defines a single input parameter for a node, including:
    - Type and validation rules
    - Default value
    - UI hints (label, tooltip)
    - Constraints (min, max, step)

    Examples:
        >>> Input.String("text", default="Hello", tooltip="Input text")
        >>> Input.Number("count", default=10, min=0, max=100)
    """

    name: str
    type: NodeType
    label: str
    default: Any = None
    tooltip: str = ""

    # Number constraints
    min: Optional[float] = None
    max: Optional[float] = None
    step: Optional[float] = None

    # String constraints
    multiline: bool = False
    placeholder: str = ""

    # UI hints
    required: bool = True

    @classmethod
    def String(
        cls,
        name: str,
        label: str = None,
        default: str = "",
        tooltip: str = "",
        multiline: bool = False,
        placeholder: str = "",
        required: bool = True
    ) -> "Input":
        """Create a string input parameter."""
        return cls(
            name=name,
            type=NodeType.STRING,
            label=label or name.replace("_", " ").title(),
            default=default,
            tooltip=tooltip,
            multiline=multiline,
            placeholder=placeholder,
            required=required
        )

    @classmethod
    def Number(
        cls,
        name: str,
        label: str = None,
        default: float = 0,
        min: float = None,
        max: float = None,
        step: float = None,
        tooltip: str = "",
        required: bool = True
    ) -> "Input":
        """Create a number input parameter (accepts int or float)."""
        return cls(
            name=name,
            type=NodeType.NUMBER,
            label=label or name.replace("_", " ").title(),
            default=default,
            tooltip=tooltip,
            min=min,
            max=max,
            step=step,
            required=required
        )

    @classmethod
    def Int(
        cls,
        name: str,
        label: str = None,
        default: int = 0,
        min: int = None,
        max: int = None,
        step: int = 1,
        tooltip: str = "",
        required: bool = True
    ) -> "Input":
        """Create an integer input parameter."""
        return cls(
            name=name,
            type=NodeType.INT,
            label=label or name.replace("_", " ").title(),
            default=default,
            tooltip=tooltip,
            min=min,
            max=max,
            step=step,
            required=required
        )

    @classmethod
    def Boolean(
        cls,
        name: str,
        label: str = None,
        default: bool = False,
        tooltip: str = "",
        required: bool = True
    ) -> "Input":
        """Create a boolean input parameter."""
        return cls(
            name=name,
            type=NodeType.BOOLEAN,
            label=label or name.replace("_", " ").title(),
            default=default,
            tooltip=tooltip,
            required=required
        )


@dataclass
class Output:
    """Output definition.

    Defines a single output from a node.

    Examples:
        >>> Output("result", NodeType.NUMBER, tooltip="The computed result")
    """

    name: str
    type: NodeType
    tooltip: str = ""


@dataclass
class Schema:
    """Node metadata schema.

    Complete specification of a node's interface and behavior.
    Used to generate UI and validate connections.

    Follows ComfyUI pattern: metadata drives UI generation.

    Examples:
        >>> Schema(
        ...     display_name="Add Numbers",
        ...     category="math",
        ...     description="Add two numbers together",
        ...     inputs=[
        ...         Input.Number("a", default=0),
        ...         Input.Number("b", default=0)
        ...     ],
        ...     outputs=[
        ...         Output("result", NodeType.NUMBER)
        ...     ]
        ... )
    """

    display_name: str
    category: str
    description: str
    inputs: List[Input]
    outputs: List[Output]

    # Quiver-specific (effects, cost, latency)
    effects: List[str] = field(default_factory=list)
    cost: float = 0.0
    latency: float = 0.0

    # UI metadata (optional)
    color: str = "blue"
    icon: str = ""

    def to_dict(self) -> dict:
        """Serialize schema for API/UI.

        Returns a JSON-serializable dictionary containing all schema metadata.
        Used by the /api/nodes endpoint to send schema to frontend.
        """
        return {
            "display_name": self.display_name,
            "category": self.category,
            "description": self.description,
            "inputs": [asdict(inp) for inp in self.inputs],
            "outputs": [asdict(out) for out in self.outputs],
            "effects": self.effects,
            "cost": self.cost,
            "latency": self.latency,
            "color": self.color,
            "icon": self.icon
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Schema":
        """Deserialize schema from dictionary."""
        return cls(
            display_name=data["display_name"],
            category=data["category"],
            description=data["description"],
            inputs=[Input(**inp) for inp in data["inputs"]],
            outputs=[Output(**out) for out in data["outputs"]],
            effects=data.get("effects", []),
            cost=data.get("cost", 0.0),
            latency=data.get("latency", 0.0),
            color=data.get("color", "blue"),
            icon=data.get("icon", "")
        )


class Node:
    """Base class for all Quiver Nodebook nodes.

    Subclasses must:
    1. Define a `schema` class attribute with node metadata
    2. Implement the `execute()` method

    The execute() method receives keyword arguments matching the input names
    and must return a tuple of outputs matching the output definitions.

    Examples:
        >>> class AddNumbers(Node):
        ...     schema = Schema(
        ...         display_name="Add Numbers",
        ...         category="math",
        ...         description="Add two numbers",
        ...         inputs=[
        ...             Input.Number("a", default=0),
        ...             Input.Number("b", default=0)
        ...         ],
        ...         outputs=[
        ...             Output("result", NodeType.NUMBER)
        ...         ]
        ...     )
        ...
        ...     def execute(self, a, b):
        ...         return (a + b,)
        ...
        >>> node = AddNumbers()
        >>> result = node.execute(a=5, b=3)
        >>> assert result == (8,)
    """

    schema: Schema

    def __init__(self):
        """Initialize node.

        Subclasses can override to add state, but should call super().__init__().
        """
        if not hasattr(self, 'schema'):
            raise AttributeError(
                f"{self.__class__.__name__} must define a 'schema' class attribute"
            )

    def execute(self, **inputs) -> tuple:
        """Execute node with given inputs.

        Args:
            **inputs: Keyword arguments matching input parameter names

        Returns:
            Tuple of output values matching output definitions

        Raises:
            NotImplementedError: If subclass doesn't implement this method
        """
        raise NotImplementedError(
            f"{self.__class__.__name__} must implement execute() method"
        )

    def validate_inputs(self, **inputs) -> None:
        """Validate input values against schema.

        Args:
            **inputs: Input values to validate

        Raises:
            ValueError: If inputs are invalid
        """
        # Check all required inputs are present
        for inp in self.schema.inputs:
            if inp.required and inp.name not in inputs:
                raise ValueError(
                    f"Missing required input: {inp.name}"
                )

        # Validate number constraints
        for inp in self.schema.inputs:
            if inp.name in inputs and inp.type in (NodeType.NUMBER, NodeType.INT, NodeType.FLOAT):
                value = inputs[inp.name]

                if inp.min is not None and value < inp.min:
                    raise ValueError(
                        f"Input {inp.name} = {value} is below minimum {inp.min}"
                    )

                if inp.max is not None and value > inp.max:
                    raise ValueError(
                        f"Input {inp.name} = {value} is above maximum {inp.max}"
                    )

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}: {self.schema.display_name}>"
