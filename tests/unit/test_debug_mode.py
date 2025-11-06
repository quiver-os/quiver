"""
Tests for debug mode execution tracing.

Verifies that debug=True shows execution steps and helps identify failures.
"""

import pytest
from quiver import DataType, execute, transform


class TestDebugMode:
    """Test debug mode execution tracing."""

    def test_debug_mode_single_morphism(self, capsys):
        """Test debug output for single morphism."""
        Number = DataType("Number", int)
        double = transform(lambda x: x * 2, name="double", dom=Number, cod=Number)

        result = execute(double, 5, debug=True)
        assert result == 10

        # Check debug output
        captured = capsys.readouterr()
        assert "[DEBUG] Step 1: double (Number → Number)" in captured.out
        assert "[DEBUG]   Input: 5" in captured.out
        assert "[DEBUG]   Output: 10" in captured.out

    def test_debug_mode_composition(self, capsys):
        """Test debug output for composed morphisms."""
        Number = DataType("Number", int)

        double = transform(lambda x: x * 2, name="double", dom=Number, cod=Number)
        add_one = transform(lambda x: x + 1, name="add_one", dom=Number, cod=Number)

        pipeline = double >> add_one

        result = execute(pipeline, 5, debug=True)
        assert result == 11

        # Check debug output
        captured = capsys.readouterr()
        assert "[DEBUG] Step 1: double (Number → Number)" in captured.out
        assert "[DEBUG]   Input: 5" in captured.out
        assert "[DEBUG]   Output: 10" in captured.out
        assert "[DEBUG] Step 2: add_one (Number → Number)" in captured.out
        assert "[DEBUG]   Input: 10" in captured.out
        assert "[DEBUG]   Output: 11" in captured.out

    def test_debug_mode_with_error(self, capsys):
        """Test debug output when error occurs."""
        Number = DataType("Number", int)

        def divide_by_zero(x):
            return x / 0

        bad_morphism = transform(divide_by_zero, name="bad", dom=Number, cod=Number)

        with pytest.raises(ZeroDivisionError):
            execute(bad_morphism, 5, debug=True)

        # Check debug output shows error
        captured = capsys.readouterr()
        assert "[DEBUG] Step 1: bad (Number → Number)" in captured.out
        assert "[DEBUG]   Input: 5" in captured.out
        assert "[DEBUG]   ❌ Error: ZeroDivisionError" in captured.out

    def test_debug_mode_shows_error_location_in_pipeline(self, capsys):
        """Test that debug mode helps identify where error occurs in pipeline."""
        Number = DataType("Number", int)

        step1 = transform(lambda x: x * 2, name="step1", dom=Number, cod=Number)
        step2 = transform(lambda x: x / 0, name="step2_fails", dom=Number, cod=Number)
        step3 = transform(lambda x: x + 1, name="step3", dom=Number, cod=Number)

        pipeline = step1 >> step2 >> step3

        with pytest.raises(ZeroDivisionError):
            execute(pipeline, 5, debug=True)

        # Check debug output shows exactly where it failed
        captured = capsys.readouterr()
        assert "[DEBUG] Step 1: step1" in captured.out  # Succeeded
        assert "[DEBUG]   Output: 10" in captured.out
        assert "[DEBUG] Step 2: step2_fails" in captured.out  # Failed here
        assert "[DEBUG]   ❌ Error: ZeroDivisionError" in captured.out
        # Step 3 should not appear in output
        assert "step3" not in captured.out

    def test_debug_mode_truncates_long_values(self, capsys):
        """Test that debug mode truncates long values."""
        Text = DataType("Text", str)

        long_string = "x" * 200
        identity = transform(lambda x: x, name="identity", dom=Text, cod=Text)

        result = execute(identity, long_string, debug=True)
        assert result == long_string

        # Check that output is truncated
        captured = capsys.readouterr()
        assert "[DEBUG]   Input:" in captured.out
        assert "..." in captured.out  # Truncation indicator

    def test_debug_mode_with_dict_data(self, capsys):
        """Test debug output with dictionary data."""
        Params = DataType("Params", dict)

        extract = transform(
            lambda d: d["value"], name="extract", dom=Params, cod=DataType("Any")
        )

        result = execute(extract, {"value": 42, "other": "data"}, debug=True)
        assert result == 42

        # Check debug output
        captured = capsys.readouterr()
        assert "[DEBUG] Step 1: extract" in captured.out
        assert "[DEBUG]   Input: {'value': 42" in captured.out
        assert "[DEBUG]   Output: 42" in captured.out

    def test_debug_mode_disabled_by_default(self, capsys):
        """Test that debug mode is off by default."""
        Number = DataType("Number", int)
        double = transform(lambda x: x * 2, name="double", dom=Number, cod=Number)

        result = execute(double, 5)  # No debug=True
        assert result == 10

        # No debug output should appear
        captured = capsys.readouterr()
        assert "[DEBUG]" not in captured.out

    def test_debug_mode_with_list_processing(self, capsys):
        """Test debug mode with list data."""
        from quiver import map_over

        process_all = map_over(lambda x: x * 2, name="double_all")

        result = execute(process_all, [1, 2, 3], debug=True)
        assert result == [2, 4, 6]

        # Check debug output
        captured = capsys.readouterr()
        assert "[DEBUG] Step 1:" in captured.out
        assert "[DEBUG]   Input: [1, 2, 3]" in captured.out
        assert "[DEBUG]   Output: [2, 4, 6]" in captured.out


class TestDebugModeWithCache:
    """Test debug mode with caching enabled."""

    def test_debug_mode_shows_cache_hits(self, capsys):
        """Test that debug mode shows cache hits."""
        from quiver import InMemoryCache

        Number = DataType("Number", int)
        double = transform(lambda x: x * 2, name="double", dom=Number, cod=Number)

        cache = InMemoryCache()

        # First execution - cache miss
        result1 = execute(double, 5, cache=cache, debug=True)
        assert result1 == 10

        captured = capsys.readouterr()
        assert "[DEBUG] Step 1: double" in captured.out
        assert "Cache hit" not in captured.out

        # Second execution - cache hit
        result2 = execute(double, 5, cache=cache, debug=True)
        assert result2 == 10

        captured = capsys.readouterr()
        assert "[DEBUG] Step 1: double" in captured.out
        assert "[DEBUG]   💾 Cache hit" in captured.out


class TestDebugModeRealWorld:
    """Test debug mode with realistic scenarios."""

    def test_debug_data_processing_pipeline(self, capsys):
        """Test debug mode with realistic data processing."""
        from quiver import filter_by

        Text = DataType("Text", str)

        pipeline = (
            transform(lambda x: x.strip(), name="strip", dom=Text, cod=Text)
            >> filter_by(lambda x: len(x) > 0, name="non_empty", type=Text)
            >> transform(lambda x: x.upper(), name="uppercase", dom=Text, cod=Text)
        )

        result = execute(pipeline, "  hello  ", debug=True)
        assert result == "HELLO"

        captured = capsys.readouterr()
        # All three steps should appear
        assert "[DEBUG] Step 1: strip" in captured.out
        assert "[DEBUG] Step 2: non_empty" in captured.out
        assert "[DEBUG] Step 3: uppercase" in captured.out
        # Show transformations
        assert "  hello  " in captured.out
        assert "hello" in captured.out
        assert "HELLO" in captured.out
