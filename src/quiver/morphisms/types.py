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
from ..effects import Effect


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

    effects = Effect.PURE
    default_cost = 0.001  # Very cheap
    default_latency = 1.0  # Very fast (1ms)

    def execute_impl(self, data: Any) -> Any:
        """
        Execute the transformation.

        Override this method to implement your transformation logic.
        """
        raise NotImplementedError(
            f"You must implement execute_impl() in {self.__class__.__name__}\n\n"
            f"Example:\n"
            f"    class {self.__class__.__name__}(Transform):\n"
            f"        def execute_impl(self, data):\n"
            f"            # Your transformation logic here\n"
            f"            return transformed_data\n\n"
            f"See: https://github.com/yourusername/quiver/tree/main/examples"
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

    effects = Effect.PURE
    default_cost = 0.001
    default_latency = 1.0

    def execute_impl(self, data: Any) -> Any:
        """
        Execute the filter.

        Override this method to implement your filter logic.
        """
        raise NotImplementedError(
            f"You must implement execute_impl() in {self.__class__.__name__}\n\n"
            f"Example:\n"
            f"    class {self.__class__.__name__}(Filter):\n"
            f"        def execute_impl(self, data):\n"
            f"            # Return filtered/selected data\n"
            f"            return [item for item in data if condition(item)]\n\n"
            f"See: https://github.com/yourusername/quiver/tree/main/examples"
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

    effects = Effect.PURE
    default_cost = 0.01
    default_latency = 10.0  # 10ms

    def execute_impl(self, data: Any) -> Any:
        """
        Execute the join.

        Override this method to implement your join logic.
        """
        raise NotImplementedError(
            f"You must implement execute_impl() in {self.__class__.__name__}\n\n"
            f"Example:\n"
            f"    class {self.__class__.__name__}(Join):\n"
            f"        def execute_impl(self, data):\n"
            f"            # Join two datasets\n"
            f"            return merge(data['left'], data['right'], on='id')\n\n"
            f"See: https://github.com/yourusername/quiver/tree/main/examples"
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

    effects = Effect.NETWORK | Effect.TIME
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
            f"You must implement execute_impl() in {self.__class__.__name__}\n\n"
            f"Example:\n"
            f"    class {self.__class__.__name__}(APICall):\n"
            f"        def execute_impl(self, data):\n"
            f"            import requests\n"
            f"            response = requests.get(self.endpoint, params=data)\n"
            f"            return response.json()\n\n"
            f"Or use APIMorphism for built-in retry logic:\n"
            f"    from quiver.morphisms import APIMorphism\n\n"
            f"See: https://github.com/yourusername/quiver/tree/main/examples"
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

    effects = Effect.DATABASE | Effect.TIME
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
            f"You must implement execute_impl() in {self.__class__.__name__}\n\n"
            f"Example:\n"
            f"    class {self.__class__.__name__}(DatabaseQuery):\n"
            f"        def execute_impl(self, data):\n"
            f"            # Execute query with parameters\n"
            f"            cursor.execute(self.query, data)\n"
            f"            return cursor.fetchall()\n\n"
            f"Or use connector classes:\n"
            f"    from quiver.connectors import PostgresDB\n"
            f"    db = PostgresDB('postgresql://...')\n\n"
            f"See: https://github.com/yourusername/quiver/tree/main/examples"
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

    effects = Effect.IO | Effect.TIME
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
            f"You must implement execute_impl() in {self.__class__.__name__}\n\n"
            f"Example:\n"
            f"    class {self.__class__.__name__}(MLModel):\n"
            f"        def execute_impl(self, data):\n"
            f"            # Load model and predict\n"
            f"            model = load_model(self.model_path)\n"
            f"            return model.predict(data)\n\n"
            f"Effects: Set effects = Effect.IO (model loading has side effects)\n\n"
            f"See: https://github.com/yourusername/quiver/tree/main/examples"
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

    effects = Effect.NETWORK | Effect.RANDOM | Effect.TIME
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
            f"You must implement execute_impl() in {self.__class__.__name__}\n\n"
            f"Example:\n"
            f"    class {self.__class__.__name__}(LLMPrompt):\n"
            f"        def execute_impl(self, data):\n"
            f"            # Format prompt and call LLM\n"
            f"            prompt = self.prompt_template.format(**data)\n"
            f"            return openai.chat(prompt, model=self.model)\n\n"
            f"Or use connector classes:\n"
            f"    from quiver.connectors import OpenAIChat\n"
            f"    llm = OpenAIChat(api_key='...', model='gpt-4')\n\n"
            f"See: https://github.com/yourusername/quiver/tree/main/examples"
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

    effects = Effect.PURE  # Reasoning is usually pure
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
            f"You must implement execute_impl() in {self.__class__.__name__}\n\n"
            f"Example:\n"
            f"    class {self.__class__.__name__}(SemanticMorphism):\n"
            f"        def execute_impl(self, data):\n"
            f"            # Apply ontology reasoning\n"
            f"            reasoner = load_ontology(self.ontology_uri)\n"
            f"            return reasoner.infer(data)\n\n"
            f"Hint: Set reasoning=True for automated inference\n\n"
            f"See: https://github.com/yourusername/quiver/tree/main/examples"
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

    effects = Effect.NETWORK | Effect.RANDOM | Effect.TIME  # LLM call
    default_cost = 5.0  # LLM + reasoning cost
    default_latency = 1500.0  # LLM latency + reasoning

    def execute_impl(self, data: Any) -> Any:
        """
        Execute ontology alignment.

        Override this method to implement your alignment logic.
        """
        raise NotImplementedError(
            f"You must implement execute_impl() in {self.__class__.__name__}\n\n"
            f"Example:\n"
            f"    class {self.__class__.__name__}(OntologyAlignment):\n"
            f"        def execute_impl(self, data):\n"
            f"            # Use LLM to align ontologies\n"
            f"            prompt = f'Map {{data}} from ontology A to B'\n"
            f"            return llm.call(prompt)\n\n"
            f"Hint: This combines LLM reasoning with ontology structure\n\n"
            f"See: https://github.com/yourusername/quiver/tree/main/examples"
        )


# =================================================================
# BATCH PROCESSING (Efficient list processing)
# =================================================================


class Batch(Morphism):
    """
    Batch processing morphism that applies a single-item morphism to a list.

    Takes a morphism A → B and creates a morphism List[A] → List[B].
    Supports both sequential and parallel execution.

    Characteristics:
    - Inherits effects from inner morphism
    - Can parallelize pure morphisms
    - Cost scales with batch size
    - Handles errors gracefully (fail-fast or collect errors)

    Examples:
        >>> # Process multiple bills in batch
        >>> fetch_bill = FetchBillAPI(...)  # str → dict
        >>> fetch_bills = Batch(fetch_bill)  # List[str] → List[dict]
        >>> results = execute(fetch_bills, ["HB-1", "HB-2", "HB-3"])
        >>>
        >>> # Batch LLM classification
        >>> classify = LLMClassify(...)  # Bill → Classification
        >>> classify_batch = Batch(classify, parallel=False)  # Sequential for rate limits
        >>> classifications = execute(classify_batch, bills)

    Args:
        inner: The morphism to apply to each item
        parallel: If True, use parallel execution for pure morphisms (default: auto)
        fail_fast: If True, stop on first error. If False, collect all results.
        name: Optional custom name
    """

    def __init__(
        self,
        inner: Morphism,
        parallel: Optional[bool] = None,
        fail_fast: bool = True,
        name: Optional[str] = None,
    ):
        """
        Create a batch processing morphism.

        Args:
            inner: Morphism to apply to each item (A → B)
            parallel: Whether to use parallel execution:
                     - None (default): auto-detect based on purity
                     - True: force parallel execution
                     - False: force sequential execution
            fail_fast: If True, stop on first error. If False, collect all errors.
            name: Optional custom name (default: "batch_{inner.name}")
        """
        # Create list types from inner morphism types
        from ..core.types import DataType

        list_dom = DataType(f"List[{inner.dom.name}]", list)
        list_cod = DataType(f"List[{inner.cod.name}]", list)

        # Use batch name
        batch_name = name or f"batch_{inner.name}"

        super().__init__(batch_name, list_dom, list_cod)

        self.inner = inner
        self.fail_fast = fail_fast

        # Auto-detect parallel execution based on purity
        if parallel is None:
            self.parallel = inner.effects == Effect.PURE
        else:
            self.parallel = parallel

        # Inherit effects from inner morphism
        self.effects = inner.effects

        # Cost scales with batch size (conservative estimate)
        # We don't know batch size at construction time, so use inner cost as baseline
        self.cost = inner.cost
        self.latency = inner.latency

    def execute_impl(self, data: list) -> list:
        """
        Execute the inner morphism on each item in the list.

        Args:
            data: List of items to process

        Returns:
            List of processed items

        Raises:
            Exception: If fail_fast=True and any item fails
        """
        if not isinstance(data, list):
            raise TypeError(f"Batch requires list input, got {type(data)}")

        # Empty list case
        if not data:
            return []

        # Update cost based on actual batch size
        self.cost = self.inner.cost * len(data)

        # Sequential execution
        if not self.parallel:
            return self._execute_sequential(data)

        # Parallel execution for pure morphisms
        else:
            return self._execute_parallel(data)

    def _execute_sequential(self, data: list) -> list:
        """Execute morphism sequentially on each item."""
        results = []
        for item in data:
            try:
                result = self.inner.execute(item)
                results.append(result)
            except Exception as e:
                if self.fail_fast:
                    raise
                else:
                    # Collect error as result
                    results.append({"error": str(e), "item": item})
        return results

    def _execute_parallel(self, data: list) -> list:
        """Execute morphism in parallel on each item."""
        try:
            from ..monoidal import execute_parallel, parallel
        except ImportError:
            # Fall back to sequential if parallel not available
            return self._execute_sequential(data)

        # For now, use sequential execution
        # TODO: Implement true parallel batch execution using monoidal structure
        # This requires creating a tensor product of the inner morphism with itself
        return self._execute_sequential(data)

    def __repr__(self) -> str:
        """Readable representation."""
        mode = "parallel" if self.parallel else "sequential"
        return f"Batch({self.inner.name}, {mode}): {self.dom} → {self.cod}"


def batch(inner: Morphism, parallel: Optional[bool] = None, fail_fast: bool = True) -> Batch:
    """
    Convenience function to create a Batch morphism.

    Args:
        inner: Morphism to apply to each item
        parallel: Whether to use parallel execution (None = auto-detect)
        fail_fast: If True, stop on first error

    Returns:
        Batch morphism

    Examples:
        >>> classify = LLMClassify("classify", Bill, Classification)
        >>> classify_batch = batch(classify)
        >>> results = execute(classify_batch, [bill1, bill2, bill3])
    """
    return Batch(inner, parallel=parallel, fail_fast=fail_fast)
