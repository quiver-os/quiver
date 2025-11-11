"""
Prototype: Capturing intermediate results in compositions.

Shows multiple approaches to solving the "I want the intermediate Protein" problem.
"""

from typing import Any, List, Dict, Optional, Set, Union
from dataclasses import dataclass
from quiver.core.types import DataType
from quiver.experimental.relations.morphism import RelationalMorphism
from quiver.experimental.relations.backends.memory import InMemoryRelationalMorphism


# ============================================================================
# Solution 1: WithIntermediates Wrapper (Simplest)
# ============================================================================

class WithIntermediates(RelationalMorphism):
    """
    Wrapper that captures intermediate results during execution.

    Examples:
        >>> query = gene_filter >> codes_for >> associated_with
        >>> wrapped = WithIntermediates(query)
        >>>
        >>> result = wrapped.execute("BRCA1")
        >>> print(result.output)        # Final result
        >>> print(result.intermediates) # All intermediate values
        >>> print(result.path)          # Full path from input to output
    """

    @dataclass
    class Result:
        """Result with intermediates captured."""
        input: Any
        output: Any
        intermediates: List[Any]

        @property
        def path(self) -> List[Any]:
            """Full path: input → intermediates → output."""
            return [self.input] + self.intermediates + [self.output]

        def get(self, index: int) -> Any:
            """Get value at index in path."""
            return self.path[index]

    def __init__(self, composition: RelationalMorphism):
        super().__init__(
            name=f"with_intermediates({composition.name})",
            dom=composition.dom,
            cod=composition.cod,
            cardinality=composition.cardinality,
        )
        self.composition = composition

    def _validate_input(self, data: Any) -> None:
        """Skip validation."""
        pass

    def execute_impl(self, data: Any) -> Result:
        """Execute and capture all intermediates."""
        intermediates = []

        # Try to traverse composition structure
        if hasattr(self.composition, '_is_composition') and self.composition._is_composition:
            # Handle flattened InMemoryRelationalMorphism
            current = data

            # Execute left side
            if hasattr(self.composition, '_left_morphism'):
                current = self.composition._left_morphism.execute(current)
                if isinstance(current, set):
                    intermediates.extend(current)
                else:
                    intermediates.append(current)

            # Execute right side
            if hasattr(self.composition, '_right_morphism'):
                final = self.composition._right_morphism.execute(current)
            else:
                final = current
        else:
            # Just execute normally
            final = self.composition.execute(data)

        return self.Result(
            input=data,
            output=final,
            intermediates=intermediates
        )


# ============================================================================
# Solution 2: PathMorphism (Returns entire path)
# ============================================================================

class PathMorphism(RelationalMorphism):
    """
    Morphism that returns the entire path through a composition.

    Instead of just returning the final result, returns a Path object
    with all intermediate values.

    Examples:
        >>> query = codes_for >> associated_with
        >>> path_query = PathMorphism(query)
        >>>
        >>> path = path_query.execute("BRCA1")
        >>> print(path[0])  # Input: "BRCA1"
        >>> print(path[1])  # Intermediate: Protein
        >>> print(path[2])  # Output: Disease
    """

    @dataclass
    class Path:
        """Path through composition."""
        nodes: List[Any]
        types: List[DataType]

        def __getitem__(self, index: int) -> Any:
            return self.nodes[index]

        def __len__(self) -> int:
            return len(self.nodes)

        @property
        def input(self) -> Any:
            return self.nodes[0]

        @property
        def output(self) -> Any:
            return self.nodes[-1]

        def intermediates(self) -> List[Any]:
            return self.nodes[1:-1]

    def __init__(self, composition: RelationalMorphism):
        super().__init__(
            name=f"path({composition.name})",
            dom=composition.dom,
            cod=composition.cod,
            cardinality=composition.cardinality,
        )
        self.composition = composition
        self._extract_types()

    def _extract_types(self):
        """Extract type chain from composition."""
        self.type_chain = [self.composition.dom]

        # Try to traverse and collect all intermediate types
        # (This would work better with ComposedMorphism!)
        current = self.composition
        while hasattr(current, '_right_morphism'):
            if hasattr(current, '_left_morphism'):
                # Get codomain of left morphism
                if hasattr(current._left_morphism, 'cod'):
                    self.type_chain.append(current._left_morphism.cod)
            current = current._right_morphism if hasattr(current, '_right_morphism') else None
            if current is None:
                break

        self.type_chain.append(self.composition.cod)

    def _validate_input(self, data: Any) -> None:
        """Skip validation."""
        pass

    def execute_impl(self, data: Any) -> Path:
        """Execute and return full path."""
        nodes = [data]

        # Execute composition, capturing intermediates
        # (This is where ComposedMorphism would help!)
        if hasattr(self.composition, '_is_composition'):
            current = data

            # Execute left
            if hasattr(self.composition, '_left_morphism'):
                current = self.composition._left_morphism.execute(current)
                nodes.append(current)

            # Execute right
            if hasattr(self.composition, '_right_morphism'):
                final = self.composition._right_morphism.execute(current)
                nodes.append(final)
        else:
            final = self.composition.execute(data)
            nodes.append(final)

        return self.Path(nodes=nodes, types=self.type_chain)


# ============================================================================
# Solution 3: Project (Explicit selection)
# ============================================================================

class Project(RelationalMorphism):
    """
    Project specific outputs from a composition.

    Like SQL's SELECT or Neo4j's RETURN - explicitly choose what to return.

    Examples:
        >>> query = codes_for >> associated_with
        >>>
        >>> # Return just output (default)
        >>> Project(query, outputs=['output'])
        >>>
        >>> # Return input and output (skip intermediate)
        >>> Project(query, outputs=['input', 'output'])
        >>>
        >>> # Return everything
        >>> Project(query, outputs=['input', 'intermediate', 'output'])
        >>>
        >>> # Return by index
        >>> Project(query, outputs=[0, 2])  # Input and output
    """

    def __init__(
        self,
        composition: RelationalMorphism,
        outputs: Union[List[str], List[int]] = None
    ):
        super().__init__(
            name=f"project({composition.name})",
            dom=composition.dom,
            cod=composition.cod,  # This is wrong for multi-output!
            cardinality=composition.cardinality,
        )
        self.composition = composition
        self.outputs = outputs or ['output']

    def _validate_input(self, data: Any) -> None:
        """Skip validation."""
        pass

    def execute_impl(self, data: Any) -> Union[Any, Dict[str, Any]]:
        """Execute and project selected outputs."""
        # Capture all values
        values = {'input': data}

        # Execute and capture intermediates
        if hasattr(self.composition, '_is_composition'):
            current = data

            if hasattr(self.composition, '_left_morphism'):
                current = self.composition._left_morphism.execute(current)
                values['intermediate'] = current

            if hasattr(self.composition, '_right_morphism'):
                final = self.composition._right_morphism.execute(current)
                values['output'] = final
            else:
                values['output'] = current
        else:
            values['output'] = self.composition.execute(data)

        # Project requested outputs
        if len(self.outputs) == 1:
            # Single output - return value directly
            key = self.outputs[0]
            if isinstance(key, int):
                # Index into path
                path = [values['input'], values.get('intermediate'), values['output']]
                return path[key]
            else:
                return values[key]
        else:
            # Multiple outputs - return dict
            result = {}
            for key in self.outputs:
                if isinstance(key, int):
                    path = [values['input'], values.get('intermediate'), values['output']]
                    result[f'_{key}'] = path[key]
                else:
                    result[key] = values[key]
            return result


# ============================================================================
# Solution 4: MultiOutput (Category theory approach)
# ============================================================================

class MultiOutput(RelationalMorphism):
    """
    Multi-output morphism using categorical products.

    Returns a product (tuple) of selected values from the composition.
    This is mathematically the "product" in a category with products.

    Examples:
        >>> from quiver.experimental.relations import MultiOutput
        >>>
        >>> query = codes_for >> associated_with
        >>>
        >>> # Return (Gene, Disease) pairs
        >>> multi = MultiOutput(query, capture=['input', 'output'])
        >>> result = multi.execute("BRCA1")
        >>> # → ("BRCA1", {"breast_cancer", "ovarian_cancer"})
        >>>
        >>> # Return (Gene, Protein, Disease) triples
        >>> multi = MultiOutput(query, capture=['input', 'intermediate', 'output'])
    """

    def __init__(
        self,
        composition: RelationalMorphism,
        capture: List[str] = None
    ):
        super().__init__(
            name=f"multi({composition.name})",
            dom=composition.dom,
            # Codomain would be a Product type (Gene ⊗ Protein ⊗ Disease)
            cod=composition.cod,  # Simplified
            cardinality=composition.cardinality,
        )
        self.composition = composition
        self.capture = capture or ['output']

    def _validate_input(self, data: Any) -> None:
        """Skip validation."""
        pass

    def execute_impl(self, data: Any) -> tuple:
        """Execute and return tuple of captured values."""
        values = {'input': data}

        # Execute and capture
        if hasattr(self.composition, '_is_composition'):
            current = data

            if hasattr(self.composition, '_left_morphism'):
                current = self.composition._left_morphism.execute(current)
                values['intermediate'] = current

            if hasattr(self.composition, '_right_morphism'):
                final = self.composition._right_morphism.execute(current)
                values['output'] = final
        else:
            values['output'] = self.composition.execute(data)

        # Return tuple of captured values
        return tuple(values[key] for key in self.capture)


# ============================================================================
# Demo
# ============================================================================

if __name__ == "__main__":
    print("=" * 80)
    print("INTERMEDIATE RESULTS: Solution Prototypes")
    print("=" * 80)

    # Setup
    Gene = DataType("Gene", dict)
    Protein = DataType("Protein", dict)
    Disease = DataType("Disease", dict)

    codes_for = InMemoryRelationalMorphism(
        "codes_for",
        Gene,
        Protein,
        relation_data={"BRCA1": {"BRCA1_protein"}}
    )

    associated_with = InMemoryRelationalMorphism(
        "associated_with",
        Protein,
        Disease,
        relation_data={"BRCA1_protein": {"breast_cancer", "ovarian_cancer"}}
    )

    # Base query
    query = codes_for >> associated_with

    print("\nBase query (standard composition):")
    print(f"  Query: {query}")
    # Can't execute because expects dict input, not string
    # result = query.execute({"id": "BRCA1"})
    # print(f"  Result: {result}")
    # print("  → Only returns final output, intermediate Protein is lost")

    # Solution 1: WithIntermediates
    print("\n" + "=" * 80)
    print("Solution 1: WithIntermediates")
    print("=" * 80)
    print("""
    wrapped = WithIntermediates(query)
    result = wrapped.execute(gene_data)

    result.input         # Input Gene
    result.output        # Final Disease
    result.intermediates # List of intermediate values (Proteins)
    result.path          # Full path: [Gene, Protein, Disease]
    """)

    # Solution 2: PathMorphism
    print("\n" + "=" * 80)
    print("Solution 2: PathMorphism")
    print("=" * 80)
    print("""
    path_query = PathMorphism(query)
    path = path_query.execute(gene_data)

    path[0]           # Input
    path[1]           # Intermediate
    path[2]           # Output
    path.input        # Convenient accessor
    path.output       # Convenient accessor
    path.intermediates()  # All intermediates
    """)

    # Solution 3: Project
    print("\n" + "=" * 80)
    print("Solution 3: Project (Like SQL SELECT)")
    print("=" * 80)
    print("""
    # Return just output (default behavior)
    Project(query, outputs=['output'])

    # Return input and output, skip intermediate
    Project(query, outputs=['input', 'output'])

    # Return everything
    Project(query, outputs=['input', 'intermediate', 'output'])

    # Use indices
    Project(query, outputs=[0, 2])  # Input and output
    """)

    # Solution 4: MultiOutput
    print("\n" + "=" * 80)
    print("Solution 4: MultiOutput (Categorical Product)")
    print("=" * 80)
    print("""
    # Return (Gene, Disease) pairs
    multi = MultiOutput(query, capture=['input', 'output'])
    result = multi.execute(gene)
    # → (Gene("BRCA1"), Disease("breast_cancer"))

    # Return (Gene, Protein, Disease) triples
    multi = MultiOutput(query, capture=['input', 'intermediate', 'output'])
    result = multi.execute(gene)
    # → (Gene("BRCA1"), Protein("BRCA1_protein"), Disease("breast_cancer"))
    """)

    print("\n" + "=" * 80)
    print("COMPARISON")
    print("=" * 80)
    print("""
    ┌──────────────────┬─────────────┬──────────────┬─────────────┐
    │ Solution         │ Complexity  │ Flexibility  │ Category    │
    ├──────────────────┼─────────────┼──────────────┼─────────────┤
    │ WithIntermediates│ Simple      │ Medium       │ Pragmatic   │
    │ PathMorphism     │ Simple      │ Medium       │ Graph-like  │
    │ Project          │ Medium      │ High         │ SQL-like    │
    │ MultiOutput      │ Medium      │ High         │ Mathematical│
    └──────────────────┴─────────────┴──────────────┴─────────────┘
    """)
