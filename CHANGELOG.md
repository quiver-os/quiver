# Changelog

All notable changes to Quiver will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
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
