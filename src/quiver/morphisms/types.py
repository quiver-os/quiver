"""
Concrete morphism type implementations.

Implements the unified abstraction where ALL operations are morphisms:
- API calls, database queries, ML models, LLM prompts
- Pure transformations, filters, joins
- Semantic reasoning and ontology alignment

Supports the 6-layer architecture:
- Layer 1: Base composition (all morphisms)
- Layer 2: Monoidal structure (parallel with @)
- Layer 3: Effect tracking (pure vs effectful)
- Layer 4: Resource annotations (cost, latency)
"""

from typing import Any, Optional

from ..core.morphism import Morphism
from ..core.types import DataType


# =================================================================
# PURE OPERATIONS (Layer 3: No side effects)
# =================================================================


class Transform(Morphism):
    """
    Pure data transformation.

    Characteristics:
    - No side effects
    - Deterministic
    - Can be safely reordered/parallelized
    - Cheap to execute

    Examples:
    - Filter data
    - Map over collection
    - Compute derived fields
    - Parse/serialize
    """

    is_pure = True
    default_cost = 0.001  # Very cheap
    default_latency = 1.0  # Very fast (1ms)

    def execute_impl(self, data: Any) -> Any:
        """
        Execute the transformation.

        Override this method to implement your transformation logic.
        """
        raise NotImplementedError(
            f"{self.__class__.__name__}.execute_impl() must be implemented"
        )


class Filter(Morphism):
    """
    Pure filter operation.

    Characteristics:
    - No side effects
    - Preserves type (dom = cod)
    - Can be fused with other filters

    Examples:
    - Filter by criteria
    - Select by date range
    - Match predicates
    """

    is_pure = True
    default_cost = 0.001
    default_latency = 1.0

    def execute_impl(self, data: Any) -> Any:
        """
        Execute the filter.

        Override this method to implement your filter logic.
        """
        raise NotImplementedError(
            f"{self.__class__.__name__}.execute_impl() must be implemented"
        )


class Join(Morphism):
    """
    Pure join operation between datasets.

    Characteristics:
    - No side effects
    - Associative (can reorder)
    - Can be parallelized

    Examples:
    - Join bills with legislators
    - Merge API responses
    - Combine ontology mappings
    """

    is_pure = True
    default_cost = 0.01
    default_latency = 10.0  # 10ms

    def execute_impl(self, data: Any) -> Any:
        """
        Execute the join.

        Override this method to implement your join logic.
        """
        raise NotImplementedError(
            f"{self.__class__.__name__}.execute_impl() must be implemented"
        )


# =================================================================
# EFFECTFUL OPERATIONS (Layer 3: Have side effects)
# =================================================================


class APICall(Morphism):
    """
    External API call.

    Characteristics:
    - Side effects (network I/O)
    - Non-deterministic (may fail)
    - Expensive (rate limits, latency)
    - Must respect ordering

    Examples:
    - REST API calls
    - GraphQL queries
    - External service integration
    """

    is_pure = False
    default_cost = 1.0  # API credit
    default_latency = 200.0  # 200ms network latency

    def __init__(
        self,
        name: str,
        dom: DataType,
        cod: DataType,
        endpoint: Optional[str] = None,
        **params: Any,
    ):
        """
        Create an API call morphism.

        Args:
            name: Operation name
            dom: Domain (input type)
            cod: Codomain (output type)
            endpoint: API endpoint URL
            **params: Additional parameters
        """
        super().__init__(name, dom, cod)
        self.endpoint = endpoint
        self.params = params

    def execute_impl(self, data: Any) -> Any:
        """
        Execute the API call.

        Override this method to implement your API call logic.
        For a better base class with retry logic, see APIMorphism.
        """
        raise NotImplementedError(
            f"{self.__class__.__name__}.execute_impl() must be implemented"
        )


class DatabaseQuery(Morphism):
    """
    Database query operation.

    Characteristics:
    - Side effects (reads, possible writes)
    - Generally fast but depends on indexes
    - Can be expensive for large scans

    Examples:
    - PostgreSQL query
    - SQLite query
    - Neo4j Cypher query
    """

    is_pure = False  # Reads are technically side effects
    default_cost = 0.1
    default_latency = 50.0  # 50ms DB latency

    def __init__(
        self,
        name: str,
        dom: DataType,
        cod: DataType,
        query: Optional[str] = None,
        **params: Any,
    ):
        """
        Create a database query morphism.

        Args:
            name: Operation name
            dom: Domain (input type)
            cod: Codomain (output type)
            query: SQL/query string
            **params: Additional parameters
        """
        super().__init__(name, dom, cod)
        self.query = query
        self.params = params

    def execute_impl(self, data: Any) -> Any:
        """
        Execute the database query.

        Override this method to implement your query logic.
        """
        raise NotImplementedError(
            f"{self.__class__.__name__}.execute_impl() must be implemented"
        )


class MLModel(Morphism):
    """
    Machine learning model prediction.

    Characteristics:
    - Side effects (model loading, GPU memory)
    - Expensive (compute)
    - High latency for large models

    Examples:
    - Classification
    - Entity extraction
    - Sentiment analysis
    - Embedding generation
    """

    is_pure = False  # Model state is side effect
    default_cost = 0.5  # Compute cost
    default_latency = 100.0  # 100ms inference

    def __init__(
        self,
        name: str,
        dom: DataType,
        cod: DataType,
        model_path: Optional[str] = None,
        **params: Any,
    ):
        """
        Create an ML model morphism.

        Args:
            name: Operation name
            dom: Domain (input type)
            cod: Codomain (output type)
            model_path: Path to model file
            **params: Additional parameters
        """
        super().__init__(name, dom, cod)
        self.model_path = model_path
        self.params = params

    def execute_impl(self, data: Any) -> Any:
        """
        Execute the ML model.

        Override this method to implement your model logic.
        """
        raise NotImplementedError(
            f"{self.__class__.__name__}.execute_impl() must be implemented"
        )


class LLMPrompt(Morphism):
    """
    Large language model prompt.

    Characteristics:
    - Side effects (API call, tokens)
    - VERY expensive
    - High latency
    - Non-deterministic (sampling)

    Examples:
    - Natural language to query
    - Text analysis
    - Ontology alignment
    - Summarization
    """

    is_pure = False
    default_cost = 10.0  # High API cost
    default_latency = 2000.0  # 2 second latency

    def __init__(
        self,
        name: str,
        dom: DataType,
        cod: DataType,
        prompt_template: Optional[str] = None,
        model: str = "claude-3-5-sonnet-20241022",
        **params: Any,
    ):
        """
        Create an LLM prompt morphism.

        Args:
            name: Operation name
            dom: Domain (input type)
            cod: Codomain (output type)
            prompt_template: Template string for the prompt
            model: LLM model identifier
            **params: Additional parameters
        """
        super().__init__(name, dom, cod)
        self.prompt_template = prompt_template
        self.model = model
        self.params = params

    def execute_impl(self, data: Any) -> Any:
        """
        Execute the LLM prompt.

        Override this method to implement your LLM logic.
        """
        raise NotImplementedError(
            f"{self.__class__.__name__}.execute_impl() must be implemented"
        )


# =================================================================
# SEMANTIC OPERATIONS (Ontology-aware)
# =================================================================


class SemanticMorphism(Morphism):
    """
    Ontology-aware transformation.

    Characteristics:
    - Preserves semantic meaning
    - Uses OWL/OBO reasoning
    - May be pure or effectful (depends on reasoner)

    Examples:
    - GO annotation enrichment
    - Disease ontology mapping
    - Political ontology reasoning
    - Cross-ontology alignment
    """

    is_pure = True  # Reasoning is usually pure
    default_cost = 0.1
    default_latency = 50.0  # Reasoning overhead

    def __init__(
        self,
        name: str,
        dom: DataType,
        cod: DataType,
        ontology_uri: Optional[str] = None,
        reasoning: bool = True,
        **params: Any,
    ):
        """
        Create a semantic morphism.

        Args:
            name: Operation name
            dom: Domain (input type)
            cod: Codomain (output type)
            ontology_uri: URI of the ontology
            reasoning: Whether to enable reasoning
            **params: Additional parameters
        """
        super().__init__(name, dom, cod)
        self.ontology_uri = ontology_uri
        self.reasoning = reasoning
        self.params = params

    def execute_impl(self, data: Any) -> Any:
        """
        Execute semantic transformation.

        Override this method to implement your semantic logic.
        """
        raise NotImplementedError(
            f"{self.__class__.__name__}.execute_impl() must be implemented"
        )


class OntologyAlignment(SemanticMorphism):
    """
    LLM-powered ontology alignment.

    Maps concepts between different ontologies using LLM reasoning.

    Examples:
    - Map political terms to biomedical
    - Align historical ontologies
    - Bridge domain-specific vocabularies
    """

    is_pure = False  # LLM call is effectful
    default_cost = 5.0  # LLM + reasoning cost
    default_latency = 1500.0  # LLM latency + reasoning

    def execute_impl(self, data: Any) -> Any:
        """
        Execute ontology alignment.

        Override this method to implement your alignment logic.
        """
        raise NotImplementedError(
            f"{self.__class__.__name__}.execute_impl() must be implemented"
        )
