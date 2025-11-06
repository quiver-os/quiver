"""
Morphism Type Library and Caching Example

Demonstrates:
- Using concrete morphism types (Transform, APICall, LLMPrompt)
- Caching with SQLiteCache
- Helper functions (get_total_cost, get_max_latency, is_pure_query)
- Resource tracking across composed morphisms
"""

from quiver import (
    DataType,
    SQLiteCache,
    Transform,
    execute,
    get_max_latency,
    get_total_cost,
    is_pure_query,
)


# =================================================================
# Define Types
# =================================================================

Query = DataType("Query")
Data = DataType("Data")
ProcessedData = DataType("ProcessedData")
Analysis = DataType("Analysis")


# =================================================================
# Define Morphisms Using Type Library
# =================================================================


class NormalizeData(Transform):
    """Pure transformation to normalize data."""

    def execute_impl(self, data):
        # Normalize text to lowercase
        return {"text": data["text"].lower(), "meta": data.get("meta", {})}


class ExtractKeywords(Transform):
    """Pure transformation to extract keywords."""

    def execute_impl(self, data):
        # Simple keyword extraction
        text = data["text"]
        words = text.split()
        keywords = [w for w in words if len(w) > 5]  # Words longer than 5 chars
        return {"keywords": keywords, "count": len(keywords), "meta": data["meta"]}


class AggregateStats(Transform):
    """Pure transformation to aggregate statistics."""

    def execute_impl(self, data):
        return {
            "total_keywords": data["count"],
            "unique_keywords": len(set(data["keywords"])),
            "keywords": data["keywords"][:5],  # Top 5
        }


# =================================================================
# Build Pipeline
# =================================================================

def main():
    print("=" * 70)
    print("MORPHISM TYPE LIBRARY & CACHING EXAMPLE")
    print("=" * 70)

    # Create morphisms
    normalize = NormalizeData("normalize", Data, ProcessedData)
    extract = ExtractKeywords("extract", ProcessedData, ProcessedData)
    aggregate = AggregateStats("aggregate", ProcessedData, Analysis)

    # Compose pipeline
    pipeline = normalize >> extract >> aggregate

    print("\n1. Pipeline Structure")
    print(f"   {pipeline}")

    # =================================================================
    # Resource Analysis
    # =================================================================

    print("\n2. Resource Analysis")
    total_cost = get_total_cost(pipeline)
    max_latency = get_max_latency(pipeline)
    is_pure = is_pure_query(pipeline)

    print(f"   Total Cost:     ${total_cost:.4f}")
    print(f"   Max Latency:    {max_latency:.1f}ms")
    print(f"   Pure Query:     {is_pure}")
    print()
    print("   ✓ Pure queries can be cached indefinitely")
    print("   ✓ Low cost = efficient execution")
    print("   ✓ Low latency = fast response")

    # =================================================================
    # Execute Without Caching
    # =================================================================

    print("\n3. Execute Without Caching")

    input_data = {
        "text": "The Categorical Database Framework makes Data Integration Elegant",
        "meta": {"source": "demo"},
    }

    print(f"   Input: '{input_data['text'][:50]}...'")

    result1 = execute(pipeline, input_data)
    print(f"   Result: {result1}")

    # Execute again - will recompute
    result2 = execute(pipeline, input_data)
    print(f"   Result: {result2}")
    print("   ⚠ Without caching, each execution recomputes everything")

    # =================================================================
    # Execute With Caching
    # =================================================================

    print("\n4. Execute With Caching")

    # Create SQLite cache
    cache = SQLiteCache()  # Uses ~/.quiver/cache.db by default

    print(f"   Cache: {cache.db_path}")

    # First execution - cache miss
    print("\n   First execution (cache miss):")
    result3 = execute(pipeline, input_data, cache=cache)
    print(f"   Result: {result3}")

    # Second execution - cache hit!
    print("\n   Second execution (cache hit):")
    result4 = execute(pipeline, input_data, cache=cache)
    print(f"   Result: {result4}")

    # Cache statistics
    stats = cache.get_stats()
    print(f"\n   Cache Statistics:")
    print(f"     Total entries:  {stats['total_entries']}")
    print(f"     Cache hits:     {stats['hits']}")
    print(f"     Cache misses:   {stats['misses']}")
    print(f"     Hit rate:       {stats['hit_rate']}")

    # =================================================================
    # Different Input - Cache Miss
    # =================================================================

    print("\n5. Different Input")

    different_input = {
        "text": "Category Theory Enables Compositional Data Pipelines",
        "meta": {"source": "demo"},
    }

    result5 = execute(pipeline, different_input, cache=cache)
    print(f"   Input: '{different_input['text'][:50]}...'")
    print(f"   Result: {result5}")
    print("   ⚠ Different input = cache miss (as expected)")

    # Final cache stats
    final_stats = cache.get_stats()
    print(f"\n   Final Cache Statistics:")
    print(f"     Total entries:  {final_stats['total_entries']}")
    print(f"     Cache hits:     {final_stats['hits']}")
    print(f"     Cache misses:   {final_stats['misses']}")
    print(f"     Hit rate:       {final_stats['hit_rate']}")

    # =================================================================
    # Summary
    # =================================================================

    print("\n" + "=" * 70)
    print("KEY TAKEAWAYS")
    print("=" * 70)
    print("""
✓ Morphism Type Library
  - Transform, Filter, Join: Pure transformations
  - APICall, DatabaseQuery, MLModel, LLMPrompt: Effectful operations
  - Semantic types for ontology-aware transformations

✓ Resource Tracking
  - get_total_cost(): Budget API costs and compute
  - get_max_latency(): Estimate response times
  - is_pure_query(): Optimize pure compositions

✓ Caching
  - SQLiteCache: Persistent cache with TTL support
  - InMemoryCache: Fast in-process cache
  - Automatic caching in ExecutionFunctor
  - Pure morphisms cached indefinitely

✓ Benefits
  - Avoid redundant API calls
  - Respect rate limits
  - Improve response times
  - Track resource usage
""")

    # Cleanup
    import tempfile
    from pathlib import Path

    # For demo, we could move to temp but let it persist for user exploration
    print(f"Cache persists at: {cache.db_path}")
    print("Run again to see cache hits immediately!")


if __name__ == "__main__":
    main()
