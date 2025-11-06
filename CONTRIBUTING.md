# Contributing to Quiver

Thank you for your interest in contributing to Quiver! This guide will help you get started.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Workflow](#development-workflow)
- [Testing](#testing)
- [Code Style](#code-style)
- [Submitting Changes](#submitting-changes)
- [Plugin Development](#plugin-development)

## Code of Conduct

Be respectful, inclusive, and constructive. We're building something amazing together.

## Getting Started

### Prerequisites

- Python 3.10 or later
- [uv](https://docs.astral.sh/uv/) for package management
- Git

### Clone and Setup

```bash
# Clone the repository
git clone https://github.com/yourusername/quiver.git
cd quiver

# Install dependencies
uv sync --extra dev

# Run tests to verify setup
uv run pytest
```

## Development Workflow

### 1. Create a Branch

```bash
git checkout -b feature/your-feature-name
# or
git checkout -b fix/your-bug-fix
```

### 2. Make Changes

- Write code following our style guide
- Add tests for new functionality
- Update documentation as needed

### 3. Run Tests

```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=src/quiver --cov-report=html

# Run specific test file
uv run pytest tests/unit/test_plugins.py -v
```

### 4. Format and Lint

```bash
# Format code
uv run black src/ tests/

# Lint
uv run ruff check src/ tests/

# Type check
uv run mypy src/quiver
```

### 5. Commit Changes

```bash
git add .
git commit -m "feat: add new feature"
# or
git commit -m "fix: resolve bug"
# or
git commit -m "docs: update documentation"
```

We use conventional commit messages:
- `feat:` - New feature
- `fix:` - Bug fix
- `docs:` - Documentation changes
- `test:` - Test changes
- `refactor:` - Code refactoring
- `chore:` - Maintenance tasks

## Testing

### Running Tests

```bash
# All tests
uv run pytest

# Unit tests only
uv run pytest tests/unit/

# Integration tests only
uv run pytest tests/integration/

# With coverage
uv run pytest --cov=src/quiver --cov-report=term-missing
```

### Writing Tests

- Place unit tests in `tests/unit/`
- Place integration tests in `tests/integration/`
- Use descriptive test names
- Test both success and failure cases
- Aim for high coverage (target: >80%)

Example test:
```python
def test_morphism_composition():
    """Test that morphism composition works correctly."""
    Number = Ty("Number")

    double = Double("double", Number, Number)
    add_one = AddOne("addOne", Number, Number)

    pipeline = double >> add_one

    result = execute(pipeline, 5)
    assert result == 11  # (5 * 2) + 1
```

## Code Style

### Python Style Guide

- Follow PEP 8
- Use type hints for all functions
- Maximum line length: 100 characters
- Use docstrings for all public APIs

### Naming Conventions

- **Classes**: PascalCase (`DataType`, `Morphism`)
- **Functions**: snake_case (`execute`, `get_plugin`)
- **Constants**: UPPER_SNAKE_CASE (`DEFAULT_COST`)
- **Private**: Leading underscore (`_internal_method`)

### Docstring Format

```python
def execute(morphism: Morphism, input_data: Any, cache: Any | None = None) -> Any:
    """
    Execute a morphism with input data.

    Args:
        morphism: The morphism to execute
        input_data: Input data matching morphism domain
        cache: Optional cache backend

    Returns:
        Execution result matching morphism codomain

    Raises:
        TypeError: If types don't match
        ExecutionError: If execution fails

    Examples:
        >>> result = execute(fetch >> transform, {"query": "..."})
    """
```

## Submitting Changes

### Pull Request Process

1. **Ensure tests pass**:
   ```bash
   uv run pytest
   ```

2. **Update documentation** if needed

3. **Create pull request**:
   - Clear title describing the change
   - Description explaining what and why
   - Link to any related issues

4. **Address review feedback**:
   - Respond to comments
   - Make requested changes
   - Re-request review

### Pull Request Template

```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
- [ ] Tests pass locally
- [ ] Added new tests
- [ ] Updated documentation

## Checklist
- [ ] Code follows style guidelines
- [ ] Self-reviewed code
- [ ] Commented complex sections
- [ ] Updated documentation
- [ ] No breaking changes (or documented if necessary)
```

## Plugin Development

### Creating a New Plugin

If you're creating a plugin, see [Plugin Development Guide](docs/plugin_development.md).

Quick start:
```bash
# Use the plugin generator (coming soon)
# /plugin-new your-plugin-name

# Or manually create plugin structure
mkdir -p quiver-yourplugin/src/quiver_yourplugin
cd quiver-yourplugin
uv init --lib
```

### Plugin Guidelines

- Keep plugins focused (one responsibility)
- Declare dependencies properly
- Follow core versioning guidelines
- Include tests and documentation
- Use descriptive morphism names

## Architecture Decisions

### When to Add to Core vs Plugin

**Add to Core if:**
- Fundamental to categorical structure
- Used by most users
- Has minimal dependencies
- Part of base abstraction

**Make a Plugin if:**
- Domain-specific functionality
- Requires specialized dependencies
- Not needed by all users
- Can evolve independently

### Category Theory Guidelines

When implementing categorical structures:

1. **Validate Laws**: Ensure identity and associativity
2. **Type Safety**: Use DisCoPy's type system
3. **Functors**: Preserve structure correctly
4. **Documentation**: Explain categorical meaning

Get help from the Category Theorist agent!

## Getting Help

- **Questions**: Open a GitHub Discussion
- **Bugs**: File an issue with reproduction steps
- **Ideas**: Open an issue with "Feature Request" label
- **Chat**: Join our Discord (coming soon)

## Recognition

Contributors are recognized in:
- CONTRIBUTORS.md file
- Release notes
- Project documentation

Thank you for contributing to Quiver! 🎯
