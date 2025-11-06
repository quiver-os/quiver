"""
Tests for core categorical abstractions.

Tests Layers 1-2:
- DataType creation and validation
- Morphism composition
- Identity morphisms
- Execution functor
- Parallel composition
"""

import pytest
from pydantic import BaseModel

from quiver import DataType, Morphism, Ty, execute, identity


# =================================================================
# Test Fixtures
# =================================================================


class UserModel(BaseModel):
    """Example Pydantic model for schema validation."""

    name: str
    age: int


class Double(Morphism[int, int]):
    """Example morphism: doubles a number."""

    is_pure = True

    def execute_impl(self, data: int) -> int:
        return data * 2


class ToString(Morphism[int, str]):
    """Example morphism: converts number to string."""

    is_pure = True

    def execute_impl(self, data: int) -> str:
        return str(data)


class AddOne(Morphism[int, int]):
    """Example morphism: adds one."""

    is_pure = True

    def execute_impl(self, data: int) -> int:
        return data + 1


# =================================================================
# Layer 1: Base Category Tests
# =================================================================


class TestDataType:
    """Test DataType (objects in category)."""

    def test_create_datatype(self) -> None:
        """Test creating a basic DataType."""
        User = DataType("User")
        assert User.name == "User"
        assert User.schema is None

    def test_create_datatype_with_schema(self) -> None:
        """Test creating DataType with Pydantic schema."""
        User = DataType("User", schema=UserModel)
        assert User.name == "User"
        assert User.schema is UserModel

    def test_datatype_validation(self) -> None:
        """Test schema validation works."""
        User = DataType("User", schema=UserModel)

        # Valid data
        user = User.validate({"name": "Alice", "age": 30})
        assert isinstance(user, UserModel)
        assert user.name == "Alice"
        assert user.age == 30

        # Invalid data
        with pytest.raises(Exception):  # Pydantic ValidationError
            User.validate({"name": "Bob"})  # missing age

    def test_datatype_equality(self) -> None:
        """Test DataType equality based on name."""
        User1 = DataType("User")
        User2 = DataType("User")
        User3 = DataType("Customer")

        assert User1 == User2
        assert User1 != User3

    def test_datatype_repr(self) -> None:
        """Test DataType string representation."""
        User = DataType("User")
        UserWithSchema = DataType("User", schema=UserModel)

        assert "User" in repr(User)
        assert "UserModel" in repr(UserWithSchema)

    def test_ty_alias(self) -> None:
        """Test Ty alias works."""
        User = Ty("User")
        assert isinstance(User, DataType)
        assert User.name == "User"


class TestMorphism:
    """Test Morphism (arrows in category)."""

    def test_create_morphism(self) -> None:
        """Test creating a morphism."""
        Int = Ty("Int")
        double = Double("double", Int, Int)

        assert double.name == "double"
        assert double.dom == Int
        assert double.cod == Int
        assert double.is_pure is True

    def test_morphism_execution(self) -> None:
        """Test morphism execution."""
        Int = Ty("Int")
        double = Double("double", Int, Int)

        result = double.execute(5)
        assert result == 10

    def test_morphism_callable(self) -> None:
        """Test morphisms are callable."""
        Int = Ty("Int")
        double = Double("double", Int, Int)

        result = double(5)
        assert result == 10

    def test_morphism_stats(self) -> None:
        """Test morphism statistics tracking."""
        Int = Ty("Int")
        double = Double("double", Int, Int)

        # Initial stats
        stats = double.stats()
        assert stats["executions"] == 0
        assert stats["is_pure"] is True

        # After execution
        double.execute(5)
        stats = double.stats()
        assert stats["executions"] == 1

    def test_morphism_composition(self) -> None:
        """Test sequential composition with >>."""
        Int = Ty("Int")
        Str = Ty("Str")

        double = Double("double", Int, Int)
        to_string = ToString("toString", Int, Str)

        # Compose: double then convert to string
        pipeline = double >> to_string

        # Execute composed morphism
        result = execute(pipeline, 5)
        assert result == "10"

    def test_composition_type_checking(self) -> None:
        """Test type checking in composition."""
        Int = Ty("Int")
        Str = Ty("Str")

        double = Double("double", Int, Int)
        to_string = ToString("toString", Int, Str)

        # This should work: Int -> Int -> Str
        pipeline = double >> to_string
        assert pipeline.dom.name == "Int"
        assert pipeline.cod.name == "Str"

        # This should fail: Str -> Int (type mismatch)
        with pytest.raises(Exception):
            to_string >> double  # type: ignore

    def test_identity_morphism(self) -> None:
        """Test identity morphism."""
        Int = Ty("Int")
        id_int = identity(Int)

        result = id_int.execute(42)
        assert result == 42

    def test_identity_composition_law(self) -> None:
        """Test that f >> id = id >> f = f."""
        Int = Ty("Int")
        double = Double("double", Int, Int)
        id_int = identity(Int)

        # Test: f >> id = f
        result1 = execute(double >> id_int, 5)
        result2 = execute(double, 5)
        assert result1 == result2

        # Test: id >> f = f
        result3 = execute(id_int >> double, 5)
        assert result3 == result2

    def test_morphism_cache_key(self) -> None:
        """Test cache key generation."""
        Int = Ty("Int")
        double = Double("double", Int, Int, param1="value")

        key1 = double.cache_key(5)
        key2 = double.cache_key(5)
        key3 = double.cache_key(10)

        # Same input -> same key
        assert key1 == key2

        # Different input -> different key
        assert key1 != key3


class TestExecutionFunctor:
    """Test execution functor."""

    def test_execute_simple_morphism(self) -> None:
        """Test executing a simple morphism."""
        Int = Ty("Int")
        double = Double("double", Int, Int)

        result = execute(double, 5)
        assert result == 10

    def test_execute_composed_morphism(self) -> None:
        """Test executing composed morphisms."""
        Int = Ty("Int")
        Str = Ty("Str")

        add_one = AddOne("addOne", Int, Int)
        double = Double("double", Int, Int)
        to_string = ToString("toString", Int, Str)

        # (5 + 1) * 2 -> "12"
        pipeline = add_one >> double >> to_string

        result = execute(pipeline, 5)
        assert result == "12"

    def test_execute_with_caching(self) -> None:
        """Test execution with caching."""
        # This is a basic test - we'll add proper cache tests later
        Int = Ty("Int")
        double = Double("double", Int, Int)

        # For now, just test it doesn't break with cache=None
        result = execute(double, 5, cache=None)
        assert result == 10


# =================================================================
# Layer 2: Monoidal Structure Tests
# =================================================================


class TestMonoidalComposition:
    """Test parallel composition with @."""

    def test_parallel_composition_syntax(self) -> None:
        """Test @ operator for parallel composition."""
        Int = Ty("Int")
        double1 = Double("double1", Int, Int)
        double2 = Double("double2", Int, Int)

        # Create parallel composition
        both = double1 @ double2

        # Should have tensor product types
        assert "@" in str(both.dom)
        assert "@" in str(both.cod)

    def test_tensor_product_types(self) -> None:
        """Test tensor products of types."""
        User = Ty("User")
        Order = Ty("Order")

        # Create tensor product
        both = User @ Order

        assert "@" in str(both)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
