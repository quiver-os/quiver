"""
Tests for improved type error messages.

Verifies that composition errors provide helpful, actionable feedback.
"""

import pytest
from quiver import DataType, Morphism, execute
from quiver.effects import Effect


class DummyMorphism(Morphism):
    """Simple test morphism."""

    effects = Effect.PURE

    def execute_impl(self, data):
        return data


class TestTypeCompositionErrors:
    """Test that type mismatches produce helpful error messages."""

    def test_type_mismatch_provides_helpful_error(self):
        """Type mismatch should show both morphisms and highlight the problem."""
        UserId = DataType("UserId", int)
        User = DataType("User", dict)
        String = DataType("String", str)
        Number = DataType("Number", int)

        fetch_user = DummyMorphism("fetch_user", UserId, User)
        parse_int = DummyMorphism("parse_int", String, Number)

        # These types don't match: User → String
        with pytest.raises(TypeError) as exc_info:
            pipeline = fetch_user >> parse_int

        error_msg = str(exc_info.value)

        # Verify error message contains key information
        assert "type mismatch" in error_msg.lower()
        assert "fetch_user" in error_msg
        assert "parse_int" in error_msg
        assert "UserId → User" in error_msg
        assert "String → Number" in error_msg
        assert "Expected: User" in error_msg
        assert "Got:      String" in error_msg
        assert "Hint" in error_msg
        assert "transform" in error_msg.lower()

    def test_compatible_types_compose_successfully(self):
        """Compatible types should compose without error."""
        Number = DataType("Number", int)

        double = DummyMorphism("double", Number, Number)
        triple = DummyMorphism("triple", Number, Number)

        # Should not raise
        pipeline = double >> triple
        assert pipeline is not None

    def test_three_morphism_chain_error_shows_problematic_pair(self):
        """When composing A >> B >> C, error should identify which pair fails."""
        A = DataType("A", int)
        B = DataType("B", str)
        C = DataType("C", dict)
        D = DataType("D", list)

        morph_ab = DummyMorphism("ab", A, B)
        morph_cd = DummyMorphism("cd", C, D)  # Note: expects C, not B
        morph_de = DummyMorphism("de", D, DataType("E", int))

        # First composition should fail: B ≠ C
        with pytest.raises(TypeError) as exc_info:
            pipeline = morph_ab >> morph_cd

        error_msg = str(exc_info.value)
        assert "ab" in error_msg
        assert "cd" in error_msg
        assert "Expected: B" in error_msg
        assert "Got:      C" in error_msg

    def test_identity_composition_works(self):
        """Identity morphisms should compose correctly."""
        from quiver import identity

        Number = DataType("Number", int)
        String = DataType("String", str)

        double = DummyMorphism("double", Number, Number)

        # Identity with matching type should work
        id_number = identity(Number)
        pipeline1 = double >> id_number
        pipeline2 = id_number >> double

        assert pipeline1 is not None
        assert pipeline2 is not None

    def test_error_message_with_long_type_names(self):
        """Error message should handle long type names gracefully."""
        VeryLongInputTypeName = DataType("VeryLongInputTypeName", dict)
        VeryLongOutputTypeName = DataType("VeryLongOutputTypeName", list)
        IncompatibleType = DataType("IncompatibleType", str)

        morph1 = DummyMorphism("first", VeryLongInputTypeName, VeryLongOutputTypeName)
        morph2 = DummyMorphism("second", IncompatibleType, VeryLongInputTypeName)

        with pytest.raises(TypeError) as exc_info:
            pipeline = morph1 >> morph2

        error_msg = str(exc_info.value)
        assert "VeryLongInputTypeName" in error_msg
        assert "VeryLongOutputTypeName" in error_msg
        assert "IncompatibleType" in error_msg
        assert "Expected: VeryLongOutputTypeName" in error_msg
        assert "Got:      IncompatibleType" in error_msg


class TestTypeErrorIntegration:
    """Test type errors in realistic scenarios."""

    def test_pipeline_construction_validates_early(self):
        """Type errors should be caught at pipeline construction, not execution."""
        UserId = DataType("UserId", int)
        User = DataType("User", dict)
        BillId = DataType("BillId", str)

        fetch_user = DummyMorphism("fetch_user", UserId, User)
        fetch_bill = DummyMorphism("fetch_bill", BillId, DataType("Bill", dict))

        # Error at composition time (not execution time)
        with pytest.raises(TypeError):
            pipeline = fetch_user >> fetch_bill  # User → BillId mismatch

    def test_correct_fix_suggested_in_hint(self):
        """Hint should suggest inserting a transform morphism."""
        Source = DataType("Source", int)
        Target = DataType("Target", str)
        Incompatible = DataType("Incompatible", dict)

        morph1 = DummyMorphism("source_op", Source, Target)
        morph2 = DummyMorphism("target_op", Incompatible, Source)

        with pytest.raises(TypeError) as exc_info:
            pipeline = morph1 >> morph2

        error_msg = str(exc_info.value)
        # Should suggest a transform with lowercased type names
        assert "transform_target_to_incompatible" in error_msg.lower()
