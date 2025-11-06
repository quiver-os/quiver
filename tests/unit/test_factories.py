"""
Tests for factory functions.

Tests that the factory functions provide a simple, user-friendly
interface for creating common morphism types.
"""

import pytest
from quiver import execute, filter_by, map_over, transform
from quiver.core import DataType


# =================================================================
# Transform Factory Tests
# =================================================================


class TestTransformFactory:
    """Test transform() factory function."""

    def test_transform_basic(self):
        """Test basic transform with lambda."""
        double = transform(lambda x: x * 2)
        result = execute(double, 5)
        assert result == 10

    def test_transform_auto_name(self):
        """Test that transform auto-generates name."""
        t = transform(lambda x: x + 1)
        assert t.name == "transform"

    def test_transform_named_function(self):
        """Test transform with named function."""

        def my_func(x):
            return x * 3

        triple = transform(my_func)
        assert triple.name == "my_func"
        result = execute(triple, 5)
        assert result == 15

    def test_transform_with_explicit_name(self):
        """Test transform with explicit name."""
        t = transform(lambda x: x * 2, name="double")
        assert t.name == "double"

    def test_transform_with_types(self):
        """Test transform with explicit types."""
        Number = DataType("Number", int)
        double = transform(lambda x: x * 2, dom=Number, cod=Number)

        assert double.dom == Number
        assert double.cod == Number
        result = execute(double, 5)
        assert result == 10

    def test_transform_composition(self):
        """Test composing transforms."""
        pipeline = (
            transform(lambda x: x.strip())
            >> transform(lambda x: x.upper())
            >> transform(lambda x: f"Hello, {x}!")
        )

        result = execute(pipeline, "  alice  ")
        assert result == "Hello, ALICE!"

    def test_transform_with_dict(self):
        """Test transform with dictionary data."""
        extract_name = transform(lambda user: user["name"])
        result = execute(extract_name, {"name": "Alice", "age": 30})
        assert result == "Alice"

    def test_transform_complex_operation(self):
        """Test transform with complex operation."""
        parse_and_format = transform(
            lambda text: {"words": text.split(), "length": len(text)},
            name="parse",
        )

        result = execute(parse_and_format, "hello world")
        assert result["words"] == ["hello", "world"]
        assert result["length"] == 11


# =================================================================
# Filter Factory Tests
# =================================================================


class TestFilterByFactory:
    """Test filter_by() factory function."""

    def test_filter_by_basic(self):
        """Test basic filter with predicate."""
        positive = filter_by(lambda x: x > 0)
        result = execute(positive, 5)
        assert result == 5

    def test_filter_by_rejects(self):
        """Test that filter raises on False."""
        positive = filter_by(lambda x: x > 0)

        with pytest.raises(ValueError):
            execute(positive, -3)

    def test_filter_by_auto_name(self):
        """Test that filter auto-generates name."""
        f = filter_by(lambda x: x > 0)
        assert f.name == "filter"

    def test_filter_by_named_function(self):
        """Test filter with named function."""

        def is_even(x):
            return x % 2 == 0

        even = filter_by(is_even)
        assert even.name == "is_even"
        result = execute(even, 4)
        assert result == 4

    def test_filter_by_with_explicit_name(self):
        """Test filter with explicit name."""
        f = filter_by(lambda x: x % 2 == 0, name="even_only")
        assert f.name == "even_only"

    def test_filter_by_with_type(self):
        """Test filter with explicit type."""
        Number = DataType("Number", int)
        positive = filter_by(lambda x: x > 0, type=Number)

        assert positive.dom == Number
        assert positive.cod == Number
        result = execute(positive, 5)
        assert result == 5

    def test_filter_by_composition(self):
        """Test composing filters with transforms."""
        pipeline = (
            transform(lambda x: int(x))
            >> filter_by(lambda x: x > 0)
            >> transform(lambda x: x * 2)
        )

        result = execute(pipeline, "5")
        assert result == 10

        with pytest.raises(ValueError):
            execute(pipeline, "-3")

    def test_filter_by_complex_predicate(self):
        """Test filter with complex predicate."""
        valid_user = filter_by(
            lambda user: user.get("age", 0) >= 18 and user.get("verified", False),
            name="adult_verified",
        )

        # Valid user passes
        result = execute(valid_user, {"age": 25, "verified": True})
        assert result["age"] == 25

        # Invalid user fails
        with pytest.raises(ValueError):
            execute(valid_user, {"age": 16, "verified": True})


# =================================================================
# Map Over Factory Tests
# =================================================================


class TestMapOverFactory:
    """Test map_over() factory function."""

    def test_map_over_basic(self):
        """Test basic map over list."""
        double_all = map_over(lambda x: x * 2)
        result = execute(double_all, [1, 2, 3, 4, 5])
        assert result == [2, 4, 6, 8, 10]

    def test_map_over_empty_list(self):
        """Test map over empty list."""
        double_all = map_over(lambda x: x * 2)
        result = execute(double_all, [])
        assert result == []

    def test_map_over_single_item(self):
        """Test map over single item."""
        double_all = map_over(lambda x: x * 2)
        result = execute(double_all, [5])
        assert result == [10]

    def test_map_over_auto_name(self):
        """Test that map_over auto-generates name."""
        m = map_over(lambda x: x * 2)
        assert m.name == "map"

    def test_map_over_named_function(self):
        """Test map_over with named function."""

        def double(x):
            return x * 2

        double_all = map_over(double)
        assert double_all.name == "map_double"

    def test_map_over_with_explicit_name(self):
        """Test map_over with explicit name."""
        m = map_over(lambda x: x * 2, name="double_all")
        assert m.name == "double_all"

    def test_map_over_strings(self):
        """Test map_over with strings."""
        uppercase_all = map_over(lambda s: s.upper())
        result = execute(uppercase_all, ["alice", "bob", "charlie"])
        assert result == ["ALICE", "BOB", "CHARLIE"]

    def test_map_over_composition(self):
        """Test composing map_over operations."""
        pipeline = (
            map_over(lambda x: x.strip())
            >> map_over(lambda x: x.upper())
            >> map_over(lambda x: f"Hello, {x}!")
        )

        result = execute(pipeline, ["  alice  ", "  bob  "])
        assert result == ["Hello, ALICE!", "Hello, BOB!"]

    def test_map_over_complex_data(self):
        """Test map_over with complex data structures."""
        process_users = map_over(
            lambda user: {"name": user["name"].upper(), "age": user["age"] + 1}
        )

        users = [
            {"name": "alice", "age": 25},
            {"name": "bob", "age": 30},
        ]

        result = execute(process_users, users)
        assert result[0]["name"] == "ALICE"
        assert result[0]["age"] == 26
        assert result[1]["name"] == "BOB"
        assert result[1]["age"] == 31

    def test_map_over_parallel_option(self):
        """Test map_over with explicit parallel option."""
        # Force sequential
        sequential = map_over(lambda x: x * 2, parallel=False)
        assert sequential.parallel is False

        # Force parallel
        parallel_map = map_over(lambda x: x * 2, parallel=True)
        assert parallel_map.parallel is True


# =================================================================
# Integration Tests
# =================================================================


class TestFactoryIntegration:
    """Test factory functions working together."""

    def test_transform_filter_map_pipeline(self):
        """Test complete pipeline with all factories."""
        # Test each factory independently
        parse = transform(lambda x: int(x))
        positive = filter_by(lambda x: x > 0)
        double_all = map_over(lambda x: x * 2)

        # These compose for single-item operations
        single_pipeline = parse >> positive
        assert execute(single_pipeline, "5") == 5

        # map_over operates on lists
        assert execute(double_all, [1, 2, 3]) == [2, 4, 6]

    def test_factories_with_explicit_types(self):
        """Test factories with type declarations."""
        Number = DataType("Number", int)
        Numbers = DataType("Numbers", list)

        double = transform(lambda x: x * 2, dom=Number, cod=Number)
        positive = filter_by(lambda x: x > 0, type=Number)
        double_all = map_over(lambda x: x * 2)

        # Single transforms
        assert execute(double, 5) == 10
        assert execute(positive, 5) == 5

        # Batch operation
        assert execute(double_all, [1, 2, 3]) == [2, 4, 6]

    def test_real_world_pipeline(self):
        """Test real-world data processing pipeline."""
        # Process user data: extract names, strip, uppercase, format
        process = (
            map_over(lambda user: user.get("name", ""))
            >> map_over(lambda name: name.strip())
            >> map_over(lambda name: name.upper())
            >> map_over(lambda name: f"User: {name}")
        )

        users = [
            {"name": "Alice"},
            {"name": " Bob "},
            {"name": "Charlie"},
        ]

        result = execute(process, users)
        assert result == ["User: ALICE", "User: BOB", "User: CHARLIE"]
