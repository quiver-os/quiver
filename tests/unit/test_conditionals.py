"""
Tests for conditional morphisms: Branch and Switch.

Verifies:
- Type safety (both branches must have same type)
- Effect tracking (union of branch effects)
- Execution correctness
- Integration with IO monad
- Composition with other morphisms
"""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from quiver import Branch, Effect, Morphism, Switch, Ty, branch, execute, identity, switch


# =================================================================
# Test Fixtures
# =================================================================


# Simple integers for testing
small_ints = st.integers(min_value=-100, max_value=100)
tiny_ints = st.integers(min_value=-10, max_value=10)


# Helper morphisms for testing
class AddN(Morphism):
    """Pure morphism: add n to input."""

    effects = Effect.PURE

    def __init__(self, name: str, n: int):
        Int = Ty("Int")
        super().__init__(name, Int, Int, n=n)
        self.n = n

    def execute_impl(self, data: int) -> int:
        return data + self.n


class MultiplyN(Morphism):
    """Pure morphism: multiply input by n."""

    effects = Effect.PURE

    def __init__(self, name: str, n: int):
        Int = Ty("Int")
        super().__init__(name, Int, Int, n=n)
        self.n = n

    def execute_impl(self, data: int) -> int:
        return data * self.n


class FakeNetworkCall(Morphism):
    """Effectful morphism: simulates network call."""

    effects = Effect.NETWORK | Effect.TIME

    def __init__(self, name: str):
        Int = Ty("Int")
        super().__init__(name, Int, Int)

    def execute_impl(self, data: int) -> int:
        # Simulates fetching data over network
        return data + 100


# =================================================================
# Branch: Type Safety Tests
# =================================================================


class TestBranchTypeSafety:
    """Test that Branch enforces type safety."""

    def test_branch_requires_same_domain(self) -> None:
        """Branch should reject morphisms with different domains."""
        Int = Ty("Int")
        Str = Ty("Str")

        class IntToInt(Morphism):
            effects = Effect.PURE
            def __init__(self):
                super().__init__("int_to_int", Int, Int)
            def execute_impl(self, data: int) -> int:
                return data

        class StrToStr(Morphism):
            effects = Effect.PURE
            def __init__(self):
                super().__init__("str_to_str", Str, Str)
            def execute_impl(self, data: str) -> str:
                return data

        with pytest.raises(ValueError, match="same domain"):
            Branch(
                condition=lambda x: True,
                then_morphism=IntToInt(),
                else_morphism=StrToStr(),
            )

    def test_branch_requires_same_codomain(self) -> None:
        """Branch should reject morphisms with different codomains."""
        Int = Ty("Int")
        Str = Ty("Str")

        class IntToInt(Morphism):
            effects = Effect.PURE
            def __init__(self):
                super().__init__("int_to_int", Int, Int)
            def execute_impl(self, data: int) -> int:
                return data

        class IntToStr(Morphism):
            effects = Effect.PURE
            def __init__(self):
                super().__init__("int_to_str", Int, Str)
            def execute_impl(self, data: int) -> str:
                return str(data)

        with pytest.raises(ValueError, match="same codomain"):
            Branch(
                condition=lambda x: True,
                then_morphism=IntToInt(),
                else_morphism=IntToStr(),
            )

    def test_branch_accepts_compatible_morphisms(self) -> None:
        """Branch should accept morphisms with same domain and codomain."""
        route = Branch(
            condition=lambda x: x > 0,
            then_morphism=AddN("add_1", 1),
            else_morphism=MultiplyN("mult_2", 2),
        )

        assert route.dom == Ty("Int")
        assert route.cod == Ty("Int")


# =================================================================
# Branch: Effect Tracking Tests
# =================================================================


class TestBranchEffectTracking:
    """Test that Branch correctly tracks effects."""

    def test_branch_with_pure_branches(self) -> None:
        """Branch of two pure morphisms should be pure."""
        route = Branch(
            condition=lambda x: x > 0,
            then_morphism=AddN("add_1", 1),
            else_morphism=AddN("add_2", 2),
        )

        assert route.effects == Effect.PURE
        assert route.is_pure

    def test_branch_with_one_effectful_branch(self) -> None:
        """Branch with one effectful branch should inherit that effect."""
        route = Branch(
            condition=lambda x: x > 0,
            then_morphism=FakeNetworkCall("network"),
            else_morphism=AddN("add_1", 1),
        )

        # Should have NETWORK | TIME from the network call branch
        assert Effect.NETWORK in route.effects
        assert Effect.TIME in route.effects
        assert not route.is_pure

    def test_branch_effects_are_union(self) -> None:
        """Branch effects should be union of both branches."""
        Int = Ty("Int")

        class Pure(Morphism):
            effects = Effect.PURE
            def __init__(self):
                super().__init__("pure", Int, Int)
            def execute_impl(self, data: int) -> int:
                return data

        class NetworkOnly(Morphism):
            effects = Effect.NETWORK
            def __init__(self):
                super().__init__("network", Int, Int)
            def execute_impl(self, data: int) -> int:
                return data

        class TimeOnly(Morphism):
            effects = Effect.TIME
            def __init__(self):
                super().__init__("time", Int, Int)
            def execute_impl(self, data: int) -> int:
                return data

        route = Branch(
            condition=lambda x: x > 0,
            then_morphism=NetworkOnly(),
            else_morphism=TimeOnly(),
        )

        # Should have both NETWORK and TIME
        assert Effect.NETWORK in route.effects
        assert Effect.TIME in route.effects


# =================================================================
# Branch: Execution Tests
# =================================================================


class TestBranchExecution:
    """Test that Branch executes correctly."""

    @given(small_ints, tiny_ints, tiny_ints)
    @settings(max_examples=50)
    def test_branch_then_path(self, x: int, a: int, b: int) -> None:
        """Branch should execute then_morphism when condition is True."""
        route = Branch(
            condition=lambda n: n > 0,
            then_morphism=AddN("add", a),
            else_morphism=MultiplyN("mult", b),
        )

        if x > 0:
            result = route.execute(x)
            expected = x + a
            assert result == expected

    @given(small_ints, tiny_ints, tiny_ints)
    @settings(max_examples=50)
    def test_branch_else_path(self, x: int, a: int, b: int) -> None:
        """Branch should execute else_morphism when condition is False."""
        route = Branch(
            condition=lambda n: n > 0,
            then_morphism=AddN("add", a),
            else_morphism=MultiplyN("mult", b),
        )

        if x <= 0:
            result = route.execute(x)
            expected = x * b
            assert result == expected

    def test_branch_with_identity(self) -> None:
        """Branch with identity morphism should work correctly."""
        Int = Ty("Int")

        route = Branch(
            condition=lambda x: x > 10,
            then_morphism=AddN("add_100", 100),
            else_morphism=identity(Int),
        )

        assert route.execute(15) == 115  # > 10, so add 100
        assert route.execute(5) == 5     # <= 10, so identity


# =================================================================
# Branch: IO Monad Integration
# =================================================================


class TestBranchIOIntegration:
    """Test Branch integration with IO monad."""

    def test_branch_execute_io_returns_io(self) -> None:
        """execute_io should return an IO action."""
        from quiver import IO

        route = Branch(
            condition=lambda x: x > 0,
            then_morphism=AddN("add_1", 1),
            else_morphism=AddN("add_2", 2),
        )

        io_action = route.execute_io(5)
        assert isinstance(io_action, IO)

    def test_branch_execute_io_is_lazy(self) -> None:
        """execute_io should not execute immediately."""
        executed = []

        Int = Ty("Int")

        class SideEffect(Morphism):
            effects = Effect.IO
            def __init__(self, name: str):
                super().__init__(name, Int, Int)
            def execute_impl(self, data: int) -> int:
                executed.append(self.name)
                return data

        route = Branch(
            condition=lambda x: x > 0,
            then_morphism=SideEffect("then"),
            else_morphism=SideEffect("else"),
        )

        # Creating IO should not execute
        io_action = route.execute_io(5)
        assert len(executed) == 0

        # Running IO should execute
        result = io_action.run()
        assert len(executed) == 1
        assert executed[0] == "then"  # condition was True

    @given(small_ints)
    @settings(max_examples=30)
    def test_branch_execute_io_composes(self, x: int) -> None:
        """execute_io should compose with other IO actions."""
        route = Branch(
            condition=lambda n: n > 0,
            then_morphism=AddN("add_10", 10),
            else_morphism=MultiplyN("mult_2", 2),
        )

        # Compose with map
        io_doubled = route.execute_io(x).map(lambda n: n * 2)

        if x > 0:
            expected = (x + 10) * 2
        else:
            expected = (x * 2) * 2

        result = io_doubled.run()
        assert result == expected


# =================================================================
# Branch: Composition Tests
# =================================================================


class TestBranchComposition:
    """Test Branch composition with other morphisms."""

    @given(small_ints)
    @settings(max_examples=30)
    def test_branch_composes_sequentially(self, x: int) -> None:
        """Branch should compose with >> operator."""
        route = Branch(
            condition=lambda n: n > 0,
            then_morphism=AddN("add_10", 10),
            else_morphism=MultiplyN("mult_2", 2),
        )

        # Compose: route >> add_5
        pipeline = route >> AddN("add_5", 5)

        # Execute using execute function (pipeline is a Diagram)
        result = execute(pipeline, x)

        if x > 0:
            expected = (x + 10) + 5
        else:
            expected = (x * 2) + 5

        assert result == expected


# =================================================================
# Switch: Type Safety Tests
# =================================================================


class TestSwitchTypeSafety:
    """Test that Switch enforces type safety."""

    def test_switch_requires_compatible_morphisms(self) -> None:
        """Switch should reject morphisms with incompatible types."""
        Int = Ty("Int")
        Str = Ty("Str")

        class IntToInt(Morphism):
            effects = Effect.PURE
            def __init__(self):
                super().__init__("int_to_int", Int, Int)
            def execute_impl(self, data: int) -> int:
                return data

        class StrToStr(Morphism):
            effects = Effect.PURE
            def __init__(self):
                super().__init__("str_to_str", Str, Str)
            def execute_impl(self, data: str) -> str:
                return data

        with pytest.raises(ValueError, match="same types"):
            Switch(
                selector=lambda x: "key",
                cases={"key": IntToInt()},
                default=StrToStr(),
            )


# =================================================================
# Switch: Execution Tests
# =================================================================


class TestSwitchExecution:
    """Test that Switch executes correctly."""

    def test_switch_executes_correct_case(self) -> None:
        """Switch should execute the case corresponding to selector result."""
        route = Switch(
            selector=lambda x: "positive" if x > 0 else "negative",
            cases={
                "positive": AddN("add_100", 100),
                "negative": MultiplyN("mult_2", 2),
            },
            default=identity(Ty("Int")),
        )

        assert route.execute(5) == 105    # positive case
        assert route.execute(-5) == -10   # negative case
        assert route.execute(0) == 0      # default case (not in dict)

    def test_switch_with_multiple_cases(self) -> None:
        """Switch should handle multiple cases correctly."""
        route = Switch(
            selector=lambda x: str(x % 3),  # "0", "1", or "2"
            cases={
                "0": AddN("add_0", 0),
                "1": AddN("add_10", 10),
                "2": AddN("add_20", 20),
            },
            default=AddN("add_100", 100),
        )

        assert route.execute(9) == 9     # 9 % 3 = 0
        assert route.execute(10) == 20   # 10 % 3 = 1
        assert route.execute(11) == 31   # 11 % 3 = 2


# =================================================================
# Switch: Effect Tracking Tests
# =================================================================


class TestSwitchEffectTracking:
    """Test that Switch correctly tracks effects."""

    def test_switch_effects_are_union(self) -> None:
        """Switch effects should be union of all branches."""
        Int = Ty("Int")

        class Pure(Morphism):
            effects = Effect.PURE
            def __init__(self, name: str):
                super().__init__(name, Int, Int)
            def execute_impl(self, data: int) -> int:
                return data

        class Network(Morphism):
            effects = Effect.NETWORK
            def __init__(self, name: str):
                super().__init__(name, Int, Int)
            def execute_impl(self, data: int) -> int:
                return data

        route = Switch(
            selector=lambda x: "network" if x > 0 else "pure",
            cases={"network": Network("net")},
            default=Pure("pure"),
        )

        # Should have NETWORK effect from one of the cases
        assert Effect.NETWORK in route.effects


# =================================================================
# Convenience Functions
# =================================================================


class TestConvenienceFunctions:
    """Test branch() and switch() convenience functions."""

    def test_branch_function(self) -> None:
        """branch() should create a Branch morphism."""
        route = branch(
            condition=lambda x: x > 0,
            then_morphism=AddN("add_1", 1),
            else_morphism=AddN("add_2", 2),
        )

        assert isinstance(route, Branch)
        assert route.execute(5) == 6   # 5 > 0, so add 1: 5 + 1 = 6
        assert route.execute(-5) == -3  # -5 <= 0, so add 2: -5 + 2 = -3

    def test_switch_function(self) -> None:
        """switch() should create a Switch morphism."""
        route = switch(
            selector=lambda x: "pos" if x > 0 else "neg",
            cases={"pos": AddN("add_10", 10)},
            default=AddN("add_20", 20),
        )

        assert isinstance(route, Switch)
        assert route.execute(5) == 15
        assert route.execute(-5) == 15
