"""Tests for morphism type library."""

import pytest

from quiver.core import DataType
from quiver.core.utils import get_max_latency, get_total_cost, is_pure_query
from quiver.effects import Effect
from quiver.morphisms import (
    APICall,
    DatabaseQuery,
    Filter,
    Join,
    LLMPrompt,
    MLModel,
    OntologyAlignment,
    SemanticMorphism,
    Transform,
)


class TestPureMorphisms:
    """Test pure morphism types."""

    def test_transform_is_pure(self):
        """Transform morphisms are pure."""
        Number = DataType("Number")
        transform = Transform("double", Number, Number)
        assert transform.effects == Effect.PURE

    def test_transform_low_cost(self):
        """Transform has low cost."""
        Number = DataType("Number")
        transform = Transform("double", Number, Number)
        assert transform.default_cost == 0.001
        assert transform.default_latency == 1.0

    def test_filter_is_pure(self):
        """Filter morphisms are pure."""
        Data = DataType("Data")
        filter_op = Filter("filterPositive", Data, Data)
        assert filter_op.effects == Effect.PURE

    def test_join_is_pure(self):
        """Join morphisms are pure."""
        A = DataType("A")
        B = DataType("B")
        C = DataType("C")
        join = Join("joinAB", A @ B, C)
        assert join.effects == Effect.PURE


class TestEffectfulMorphisms:
    """Test effectful morphism types."""

    def test_api_call_is_effectful(self):
        """API calls are effectful."""
        Query = DataType("Query")
        Response = DataType("Response")
        api = APICall("fetchData", Query, Response, endpoint="/api/data")
        assert api.effects != Effect.PURE
        assert Effect.NETWORK in api.effects

    def test_api_call_has_endpoint(self):
        """API call stores endpoint."""
        Query = DataType("Query")
        Response = DataType("Response")
        api = APICall("fetchData", Query, Response, endpoint="/api/data")
        assert api.endpoint == "/api/data"

    def test_api_call_cost(self):
        """API call has appropriate cost."""
        Query = DataType("Query")
        Response = DataType("Response")
        api = APICall("fetchData", Query, Response)
        assert api.default_cost == 1.0
        assert api.default_latency == 200.0

    def test_database_query_is_effectful(self):
        """Database queries are effectful."""
        Query = DataType("Query")
        Results = DataType("Results")
        db = DatabaseQuery("select", Query, Results, query="SELECT * FROM table")
        assert db.effects != Effect.PURE
        assert Effect.DATABASE in db.effects
        assert db.query == "SELECT * FROM table"

    def test_ml_model_is_effectful(self):
        """ML models are effectful."""
        Input = DataType("Input")
        Output = DataType("Output")
        model = MLModel("classify", Input, Output, model_path="/models/classifier")
        assert model.effects != Effect.PURE
        assert Effect.IO in model.effects
        assert model.model_path == "/models/classifier"

    def test_llm_prompt_is_effectful(self):
        """LLM prompts are effectful."""
        Text = DataType("Text")
        Analysis = DataType("Analysis")
        llm = LLMPrompt("analyze", Text, Analysis, prompt_template="Analyze: {text}")
        assert llm.effects != Effect.PURE
        assert Effect.NETWORK in llm.effects
        assert Effect.RANDOM in llm.effects
        assert llm.prompt_template == "Analyze: {text}"

    def test_llm_prompt_high_cost(self):
        """LLM prompts have high cost."""
        Text = DataType("Text")
        Analysis = DataType("Analysis")
        llm = LLMPrompt("analyze", Text, Analysis)
        assert llm.default_cost == 10.0
        assert llm.default_latency == 2000.0


class TestSemanticMorphisms:
    """Test semantic morphism types."""

    def test_semantic_morphism_is_pure(self):
        """Semantic morphisms are pure by default."""
        A = DataType("A")
        B = DataType("B")
        semantic = SemanticMorphism("enrich", A, B, ontology_uri="http://example.org")
        assert semantic.effects == Effect.PURE
        assert semantic.ontology_uri == "http://example.org"

    def test_ontology_alignment_is_effectful(self):
        """Ontology alignment is effectful (uses LLM)."""
        A = DataType("A")
        B = DataType("B")
        alignment = OntologyAlignment("align", A, B)
        assert alignment.effects != Effect.PURE
        assert Effect.NETWORK in alignment.effects
        assert Effect.RANDOM in alignment.effects
        assert alignment.default_cost == 5.0
        assert alignment.default_latency == 1500.0


class TestHelperFunctions:
    """Test helper utility functions."""

    def test_get_total_cost_single_morphism(self):
        """get_total_cost works with single morphism."""
        Number = DataType("Number")
        transform = Transform("double", Number, Number)
        cost = get_total_cost(transform)
        assert cost == 0.001

    def test_get_total_cost_composition(self):
        """get_total_cost sums costs across composition."""
        Number = DataType("Number")
        Query = DataType("Query")
        Data = DataType("Data")

        api = APICall("fetch", Query, Data)  # cost: 1.0
        transform = Transform("process", Data, Number)  # cost: 0.001
        pipeline = api >> transform

        cost = get_total_cost(pipeline)
        assert cost == pytest.approx(1.001)

    def test_get_max_latency_single_morphism(self):
        """get_max_latency works with single morphism."""
        Number = DataType("Number")
        transform = Transform("double", Number, Number)
        latency = get_max_latency(transform)
        assert latency == 1.0

    def test_get_max_latency_composition(self):
        """get_max_latency sums latencies in sequence."""
        Number = DataType("Number")
        Query = DataType("Query")
        Data = DataType("Data")

        api = APICall("fetch", Query, Data)  # latency: 200ms
        transform = Transform("process", Data, Number)  # latency: 1ms
        pipeline = api >> transform

        latency = get_max_latency(pipeline)
        assert latency == pytest.approx(201.0)

    def test_is_pure_query_pure_morphism(self):
        """is_pure_query returns True for pure morphism."""
        Number = DataType("Number")
        transform = Transform("double", Number, Number)
        assert is_pure_query(transform) is True

    def test_is_pure_query_effectful_morphism(self):
        """is_pure_query returns False for effectful morphism."""
        Query = DataType("Query")
        Data = DataType("Data")
        api = APICall("fetch", Query, Data)
        assert is_pure_query(api) is False

    def test_is_pure_query_pure_composition(self):
        """is_pure_query returns True for all-pure composition."""
        Number = DataType("Number")
        t1 = Transform("step1", Number, Number)
        t2 = Transform("step2", Number, Number)
        pipeline = t1 >> t2
        assert is_pure_query(pipeline) is True

    def test_is_pure_query_mixed_composition(self):
        """is_pure_query returns False if any morphism is effectful."""
        Number = DataType("Number")
        Query = DataType("Query")
        Data = DataType("Data")

        api = APICall("fetch", Query, Data)  # effectful
        transform = Transform("process", Data, Number)  # pure
        pipeline = api >> transform

        assert is_pure_query(pipeline) is False


class TestMorphismComposition:
    """Test that morphism types compose correctly."""

    def test_transform_composition(self):
        """Can compose transform morphisms."""
        Number = DataType("Number")
        t1 = Transform("double", Number, Number)
        t2 = Transform("addOne", Number, Number)
        pipeline = t1 >> t2
        assert pipeline is not None

    def test_mixed_type_composition(self):
        """Can compose different morphism types."""
        Query = DataType("Query")
        Data = DataType("Data")
        Number = DataType("Number")

        api = APICall("fetch", Query, Data)
        transform = Transform("process", Data, Number)
        filter_op = Filter("positive", Number, Number)

        pipeline = api >> transform >> filter_op
        assert pipeline is not None

    def test_parallel_composition(self):
        """Can parallel compose morphisms."""
        Number = DataType("Number")
        t1 = Transform("processA", Number, Number)
        t2 = Transform("processB", Number, Number)
        parallel = t1 @ t2
        assert parallel is not None
