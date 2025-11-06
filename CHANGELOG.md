# Changelog

All notable changes to Quiver will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- **User-Friendly API** (MAJOR UX IMPROVEMENT)
  - New `quiver.friendly` module with beginner-friendly terminology
  - `Loop` - alias for `TracedMorphism` (feedback loops)
  - `repeat_until()` - alias for `trace_until()` (iteration with condition)
  - `repeat()` - alias for `trace()` (basic looping)
  - `stream()` - alias for `trace_stream()` (streaming)
  - `Pipeline` - alias for `StreamMorphism` (stream processing)
  - `StatefulPipeline` - alias for `StatefulStreamMorphism` (stateful streams)
  - All aliases include beginner-friendly documentation with visual diagrams
  - No category theory knowledge required to use Quiver
  - Examples updated with friendly terminology
  - New example: `06_simple_friendly_api.py` (no math required!)
  - README updated with accessible language
  - Exports both friendly and technical names (use either)
- **Essential Connectors** (MAJOR FEATURE)
  - PostgreSQL connector (`quiver.connectors.postgres`)
    - `PostgresDB` - Database connection factory
    - `PostgresQuery` - Query morphism with parameter binding
    - Support for single-row and multi-row queries
    - Connection pooling and error handling
  - REST API connector (`quiver.connectors.rest`)
    - `RestAPI` - API connection factory
    - `RestGet`, `RestPost`, `RestPut`, `RestDelete` - HTTP method morphisms
    - JSON request/response handling
    - Authentication support (Bearer tokens, custom headers)
    - Automatic retry logic with exponential backoff
  - OpenAI connector (`quiver.connectors.openai`)
    - `OpenAI` - OpenAI API factory
    - `OpenAIChat` - Chat completions (GPT-4, GPT-3.5)
    - `OpenAICompletion` - Text completions
    - `OpenAIEmbedding` - Vector embeddings
    - Temperature and token control
    - System prompts and message formatting
  - All connectors inherit from appropriate base morphism types
  - Full test coverage: 30 passing tests
  - Comprehensive end-to-end example: `05_connectors_end_to_end.py`
  - Dependencies: `psycopg2-binary` (optional), `openai` (optional)
- **Layer 6: Bicategorical Structure** (MAJOR FEATURE)
  - `TwoMorphism` - Transformations between morphisms (rewrites)
  - `RewriteRule` base class - Pattern-based transformation framework
  - Concrete rewrite rules: `FilterFusion`, `TransformFusion`, `IdentityElimination`, `ConstantFolding`
  - `CostModel` abstraction - Compare execution plans by cost
  - Cost model implementations: `DefaultCostModel`, `MonetaryCostModel`, `LatencyCostModel`, `CompositeCostModel`
  - `Optimizer` - Automatic query optimization with multiple strategies (greedy, iterative, exhaustive)
  - Rewrite rule registry with priority-based ordering
  - Vertical composition of 2-morphisms
  - Cost improvement tracking and statistics
  - Enables equational reasoning about program transformations
  - Mathematical foundation: bicategorical structure with 0-cells (types), 1-cells (morphisms), 2-cells (rewrites)
  - Test coverage: 13 passing tests for core bicategorical functionality
  - Comprehensive example: `04_query_optimization.py`
- **Layer 5: Traced Monoidal Category** (MAJOR FEATURE)
  - `TracedMorphism` - Automatic state threading via trace operator
  - `IteratedMorphism` - Iteration with termination conditions
  - `StreamMorphism` - Stateless stream processing with lazy evaluation
  - `StatefulStreamMorphism` - Stateful stream processing with state threading
  - `trace()` operator - The fundamental trace Tr^U_X,Y: (X ⊗ U → Y ⊗ U) → (X → Y)
  - `trace_until()` - Traced iteration with stop condition (for pagination, convergence)
  - `trace_stream()` - Traced streaming for real-time processing
  - `lift_to_stream()` - Lift regular morphisms to streams
  - Stream utilities: `take()`, `drop()`, `filter_stream()`
  - Enables compositional feedback loops, state management, and streaming
  - Mathematical foundation: traced monoidal categories (same as partial trace in quantum mechanics)
  - Full test coverage: 18 tests covering traced laws and functionality
  - Comprehensive example: `03_traced_categories.py`
- Cache system (ported from categorical_db)
  - `CacheBackend` abstract base class
  - `NullCache` - No-op cache for testing
  - `InMemoryCache` - Fast in-process cache with TTL support
  - `SQLiteCache` - Persistent cache with statistics tracking
  - Automatic integration with `ExecutionFunctor`
  - Cache statistics and cleanup operations
- Morphism type library (ported from categorical_db)
  - Pure morphisms: `Transform`, `Filter`, `Join`
  - Effectful morphisms: `APICall`, `DatabaseQuery`, `MLModel`, `LLMPrompt`
  - Semantic morphisms: `SemanticMorphism`, `OntologyAlignment`
  - `APIMorphism` base class with retry logic and error handling
- Utility functions (ported from categorical_db)
  - `get_total_cost()` - Calculate total cost of composed morphisms
  - `get_max_latency()` - Calculate critical path latency
  - `is_pure_query()` - Check if entire composition is pure
- Plugin system with auto-discovery and version checking
- Category Theorist and Plugin Architect Claude Code agents
- `/test` and `/plugin-new` slash commands
- GitHub Actions CI/CD workflows
- New example: `02_morphism_types_and_caching.py`

## [0.1.0] - 2025-01-XX

### Added
- Initial release of Quiver categorical database framework
- Core categorical abstractions (Layer 1: Base Category)
  - `DataType` - Objects in our category with optional Pydantic validation
  - `Morphism` - Arrows between types with composition via `>>`
  - `IdentityMorphism` - Identity morphisms for categorical laws
  - `ExecutionFunctor` - Interprets morphisms as executable functions
- Monoidal structure (Layer 2: Parallel Composition)
  - Parallel composition via `@` operator
  - Tensor products of types
  - `ParallelExecutor` with optional concurrent execution
- Effect tracking (Layer 3)
  - `is_pure` flag for pure vs effectful operations
  - Effect-aware optimization capabilities
- Resource tracking (Layer 4)
  - Cost annotations for budgeting
  - Latency annotations for performance optimization
  - Execution statistics tracking
- Plugin system architecture
  - `QuiverPlugin` abstract base class
  - `PluginRegistry` with entry point discovery
  - Version compatibility checking
  - Dependency validation
  - Auto-discovery on import (opt-out via environment variable)
- Comprehensive test suite
  - 82 passing tests
  - 75% code coverage
  - Tests for core, monoidal, plugin, cache, and morphism type systems
- Documentation
  - README with quick start guide
  - Plugin development guide
  - Contributing guidelines
  - Example: `01_hello_quiver.py`
- Development tooling
  - Python 3.10+ support
  - uv package management
  - Black code formatting
  - Ruff linting
  - MyPy type checking
  - Pytest with coverage

### Dependencies
- discopy>=1.1.0 - Categorical computing
- pydantic>=2.0.0 - Schema validation
- requests>=2.31.0 - HTTP client
- packaging>=21.0 - Version parsing

### Notes
- This is an alpha release (0.x.x)
- Plugin API may change in minor versions during 0.x
- Layers 5-6 (Traced, Bicategorical) are planned but not yet implemented

[Unreleased]: https://github.com/yourusername/quiver/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/yourusername/quiver/releases/tag/v0.1.0
