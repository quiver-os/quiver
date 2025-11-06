"""
Tests for type-driven parameter validation.

Verifies that morphisms validate input based on domain type.
"""

import pytest
from quiver import DataType, Morphism, execute
from quiver.effects import Effect


class DummyMorphism(Morphism):
    """Test morphism that echoes input."""

    effects = Effect.PURE

    def execute_impl(self, data):
        return data


class TestParameterValidation:
    """Test input validation based on domain type."""

    def test_dict_domain_expects_dict_input(self):
        """Morphism with dict domain should accept dict."""
        Params = DataType("Params", dict)
        Result = DataType("Result", dict)

        morph = DummyMorphism("test", Params, Result)

        # Should work with dict
        result = execute(morph, {"key": "value"})
        assert result == {"key": "value"}

    def test_dict_domain_rejects_non_dict(self):
        """Morphism with dict domain should reject non-dict input."""
        Params = DataType("Params", dict)
        Result = DataType("Result", dict)

        morph = DummyMorphism("test", Params, Result)

        # Should raise TypeError for int
        with pytest.raises(TypeError) as exc_info:
            execute(morph, 123)

        error_msg = str(exc_info.value)
        assert "Input type mismatch" in error_msg
        assert "Expected: Params (Python type: dict)" in error_msg
        assert "Got:      int" in error_msg
        assert "pass dict with named parameters" in error_msg

    def test_int_domain_expects_int_input(self):
        """Morphism with int domain should accept int."""
        Number = DataType("Number", int)

        morph = DummyMorphism("test", Number, Number)

        # Should work with int
        result = execute(morph, 42)
        assert result == 42

    def test_int_domain_rejects_non_int(self):
        """Morphism with int domain should reject non-int input."""
        Number = DataType("Number", int)

        morph = DummyMorphism("test", Number, Number)

        # Should raise TypeError for string
        with pytest.raises(TypeError) as exc_info:
            execute(morph, "not an int")

        error_msg = str(exc_info.value)
        assert "Input type mismatch" in error_msg
        assert "Expected: Number (Python type: int)" in error_msg
        assert "Got:      str" in error_msg

    def test_str_domain_expects_str_input(self):
        """Morphism with str domain should accept str."""
        Text = DataType("Text", str)

        morph = DummyMorphism("test", Text, Text)

        # Should work with str
        result = execute(morph, "hello")
        assert result == "hello"

    def test_list_domain_expects_list_input(self):
        """Morphism with list domain should accept list."""
        Items = DataType("Items", list)

        morph = DummyMorphism("test", Items, Items)

        # Should work with list
        result = execute(morph, [1, 2, 3])
        assert result == [1, 2, 3]

    def test_tuple_domain_expects_tuple_input(self):
        """Morphism with tuple domain should accept tuple."""
        Pair = DataType("Pair", tuple)

        morph = DummyMorphism("test", Pair, Pair)

        # Should work with tuple
        result = execute(morph, (1, 2))
        assert result == (1, 2)

    def test_tuple_domain_rejects_list(self):
        """Morphism with tuple domain should reject list."""
        Pair = DataType("Pair", tuple)

        morph = DummyMorphism("test", Pair, Pair)

        # Should raise TypeError for list
        with pytest.raises(TypeError) as exc_info:
            execute(morph, [1, 2])

        error_msg = str(exc_info.value)
        assert "Expected: Pair (Python type: tuple)" in error_msg
        assert "Got:      list" in error_msg

    def test_no_py_type_skips_validation(self):
        """Morphism without py_type should skip validation."""
        Untyped = DataType("Untyped")  # No py_type

        morph = DummyMorphism("test", Untyped, Untyped)

        # Should accept anything when no py_type specified
        result1 = execute(morph, 42)
        result2 = execute(morph, "string")
        result3 = execute(morph, {"key": "value"})

        assert result1 == 42
        assert result2 == "string"
        assert result3 == {"key": "value"}


class TestErrorMessageQuality:
    """Test that error messages are helpful and actionable."""

    def test_error_shows_morphism_name(self):
        """Error message should include morphism name."""
        Number = DataType("Number", int)
        morph = DummyMorphism("my_special_morphism", Number, Number)

        with pytest.raises(TypeError) as exc_info:
            execute(morph, "wrong")

        assert "my_special_morphism" in str(exc_info.value)

    def test_error_shows_domain_name(self):
        """Error message should include domain type name."""
        UserId = DataType("UserId", int)
        morph = DummyMorphism("test", UserId, UserId)

        with pytest.raises(TypeError) as exc_info:
            execute(morph, "wrong")

        assert "UserId" in str(exc_info.value)

    def test_error_includes_input_format_guide(self):
        """Error message should explain input format rules."""
        Params = DataType("Params", dict)
        morph = DummyMorphism("test", Params, Params)

        with pytest.raises(TypeError) as exc_info:
            execute(morph, 123)

        error_msg = str(exc_info.value)
        assert "Input format guide" in error_msg
        assert "dict type → pass dict" in error_msg
        assert "tuple type → pass tuple" in error_msg

    def test_error_includes_example(self):
        """Error message should include usage example."""
        Params = DataType("Params", dict)
        morph = DummyMorphism("test", Params, Params)

        with pytest.raises(TypeError) as exc_info:
            execute(morph, 123)

        error_msg = str(exc_info.value)
        assert "Example:" in error_msg
        assert "test.execute" in error_msg


class TestPipelineValidation:
    """Test validation in composed pipelines."""

    def test_pipeline_validates_initial_input(self):
        """First morphism in pipeline should validate input."""
        Number = DataType("Number", int)

        double = DummyMorphism("double", Number, Number)
        triple = DummyMorphism("triple", Number, Number)

        pipeline = double >> triple

        # Should validate input for first morphism
        with pytest.raises(TypeError) as exc_info:
            execute(pipeline, "not a number")

        error_msg = str(exc_info.value)
        assert "Input type mismatch" in error_msg
        assert "Number" in error_msg

    def test_pipeline_passes_correct_types_through(self):
        """Pipeline should pass types through correctly."""
        Number = DataType("Number", int)
        String = DataType("String", str)

        class IntToStr(Morphism):
            effects = Effect.PURE

            def __init__(self):
                super().__init__("int_to_str", Number, String)

            def execute_impl(self, data):
                return str(data)

        class StrToInt(Morphism):
            effects = Effect.PURE

            def __init__(self):
                super().__init__("str_to_int", String, Number)

            def execute_impl(self, data):
                return int(data)

        to_str = IntToStr()
        to_int = StrToInt()

        # int → str → int
        pipeline = to_str >> to_int

        # Should work with initial int
        result = execute(pipeline, 42)
        assert result == 42


class TestBackwardCompatibility:
    """Test that existing code still works."""

    def test_morphisms_without_explicit_py_type_work(self):
        """Morphisms created before validation still work."""
        # Old style: DataType without py_type
        OldType = DataType("OldType")

        morph = DummyMorphism("test", OldType, OldType)

        # Should accept any input (no validation)
        result = execute(morph, "anything")
        assert result == "anything"

    def test_execute_still_accepts_kwargs(self):
        """Execute should still work with positional args."""
        Number = DataType("Number", int)
        morph = DummyMorphism("test", Number, Number)

        # Both should work
        result1 = execute(morph, 42)
        result2 = morph.execute(42)

        assert result1 == 42
        assert result2 == 42
