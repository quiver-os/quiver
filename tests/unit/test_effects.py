"""
Tests for Quiver's effect system: Effect enum and IO monad.

Verifies:
- Functor laws (identity, composition)
- Applicative laws (identity, composition, homomorphism, interchange)
- Monad laws (left identity, right identity, associativity)
- Effect enum properties
- IO utility functions

Uses property-based testing with Hypothesis to verify laws hold for
arbitrary pure functions and values.
"""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from quiver.effects import IO, Effect, sequence, traverse, when, unless


# =================================================================
# Hypothesis Strategies
# =================================================================


# Simple integers for testing
small_ints = st.integers(min_value=-100, max_value=100)
tiny_ints = st.integers(min_value=-10, max_value=10)


# =================================================================
# Effect Enum Tests
# =================================================================


class TestEffectEnum:
    """Test the Effect enum and its properties."""

    def test_effect_pure_is_zero(self) -> None:
        """PURE should be zero (identity for bitwise OR)."""
        assert Effect.PURE.value == 0
        # Effect.PURE behaves like 0 in bitwise operations
        assert (Effect.PURE | Effect.IO) == Effect.IO

    def test_effect_pure_is_identity(self) -> None:
        """PURE is identity for effect combination (|)."""
        assert Effect.PURE | Effect.IO == Effect.IO
        assert Effect.IO | Effect.PURE == Effect.IO
        assert Effect.PURE | Effect.NETWORK == Effect.NETWORK

    def test_effect_combination(self) -> None:
        """Effects combine with bitwise OR."""
        combined = Effect.NETWORK | Effect.DATABASE
        assert Effect.NETWORK in combined
        assert Effect.DATABASE in combined
        assert Effect.IO not in combined

    def test_effect_is_pure(self) -> None:
        """is_pure property works correctly."""
        assert Effect.PURE.is_pure
        assert not Effect.IO.is_pure
        assert not Effect.NETWORK.is_pure
        assert not (Effect.IO | Effect.NETWORK).is_pure

    def test_effect_is_effectful(self) -> None:
        """is_effectful property works correctly."""
        assert not Effect.PURE.is_effectful
        assert Effect.IO.is_effectful
        assert Effect.NETWORK.is_effectful
        assert (Effect.IO | Effect.NETWORK).is_effectful

    def test_effect_repr(self) -> None:
        """Effect repr is human-readable."""
        assert repr(Effect.PURE) == "Effect.PURE"
        assert repr(Effect.IO) == "Effect.IO"
        assert "IO" in repr(Effect.IO | Effect.NETWORK)
        assert "NETWORK" in repr(Effect.IO | Effect.NETWORK)


# =================================================================
# IO Monad: Functor Laws
# =================================================================


class TestIOFunctor:
    """Verify IO is a valid functor."""

    @given(small_ints)
    @settings(max_examples=50)
    def test_functor_identity_law(self, x: int) -> None:
        """
        Functor identity law: io.map(lambda x: x) == io

        Mapping the identity function should not change the IO.
        """
        io = IO.pure(x)

        # map identity should be identity
        result1 = io.map(lambda a: a).run()
        result2 = io.run()

        assert result1 == result2, f"Functor identity violated: {result1} != {result2}"

    @given(small_ints, tiny_ints, tiny_ints)
    @settings(max_examples=50)
    def test_functor_composition_law(self, x: int, a: int, b: int) -> None:
        """
        Functor composition law: io.map(f).map(g) == io.map(g ∘ f)

        Mapping two functions in sequence should be the same as mapping
        their composition.
        """
        io = IO.pure(x)

        # Two functions
        f = lambda n: n + a
        g = lambda n: n * b

        # Method 1: map twice
        result1 = io.map(f).map(g).run()

        # Method 2: map composition
        result2 = io.map(lambda n: g(f(n))).run()

        assert result1 == result2, (
            f"Functor composition violated: {result1} != {result2}"
        )


# =================================================================
# IO Monad: Applicative Laws
# =================================================================


class TestIOApplicative:
    """Verify IO is a valid applicative functor."""

    @given(small_ints)
    @settings(max_examples=50)
    def test_applicative_identity_law(self, x: int) -> None:
        """
        Applicative identity: IO.pure(id).apply(v) == v

        Applying the identity function should not change the value.
        """
        v = IO.pure(x)
        id_func = IO.pure(lambda a: a)

        result1 = v.apply(id_func).run()
        result2 = v.run()

        assert result1 == result2, (
            f"Applicative identity violated: {result1} != {result2}"
        )

    @given(small_ints, tiny_ints)
    @settings(max_examples=50)
    def test_applicative_homomorphism_law(self, x: int, a: int) -> None:
        """
        Applicative homomorphism: IO.pure(f).apply(IO.pure(x)) == IO.pure(f(x))

        Applying a pure function to a pure value should be the same as
        applying the function directly and then lifting the result.
        """
        f = lambda n: n + a

        # Method 1: lift function, lift value, apply
        result1 = IO.pure(x).apply(IO.pure(f)).run()

        # Method 2: apply function directly, then lift
        result2 = IO.pure(f(x)).run()

        assert result1 == result2, (
            f"Applicative homomorphism violated: {result1} != {result2}"
        )

    @given(small_ints, tiny_ints)
    @settings(max_examples=50)
    def test_applicative_interchange_law(self, x: int, a: int) -> None:
        """
        Applicative interchange: u.apply(IO.pure(y)) == IO.pure(lambda f: f(y)).apply(u)

        The order of applying functions doesn't matter.
        """
        f = lambda n: n + a
        u = IO.pure(f)
        y = x

        # Method 1: apply lifted value to function
        result1 = IO.pure(y).apply(u).run()

        # Method 2: apply function to lifted value-applier
        result2 = u.apply(IO.pure(lambda g: g(y))).run()

        assert result1 == result2, (
            f"Applicative interchange violated: {result1} != {result2}"
        )


# =================================================================
# IO Monad: Monad Laws
# =================================================================


class TestIOMonad:
    """Verify IO satisfies the monad laws."""

    @given(small_ints, tiny_ints)
    @settings(max_examples=50)
    def test_monad_left_identity_law(self, x: int, a: int) -> None:
        """
        Monad left identity: IO.pure(x).flat_map(f) == f(x)

        Lifting a value and binding a function should be the same as
        just applying the function.
        """
        f = lambda n: IO.pure(n + a)

        # Method 1: lift then bind
        result1 = IO.pure(x).flat_map(f).run()

        # Method 2: apply function directly
        result2 = f(x).run()

        assert result1 == result2, (
            f"Monad left identity violated: {result1} != {result2}"
        )

    @given(small_ints)
    @settings(max_examples=50)
    def test_monad_right_identity_law(self, x: int) -> None:
        """
        Monad right identity: m.flat_map(IO.pure) == m

        Binding with pure (return) should not change the monad.
        """
        m = IO.pure(x)

        result1 = m.flat_map(IO.pure).run()
        result2 = m.run()

        assert result1 == result2, (
            f"Monad right identity violated: {result1} != {result2}"
        )

    @given(small_ints, tiny_ints, tiny_ints)
    @settings(max_examples=50)
    def test_monad_associativity_law(self, x: int, a: int, b: int) -> None:
        """
        Monad associativity: m.flat_map(f).flat_map(g) == m.flat_map(lambda x: f(x).flat_map(g))

        The order of binding operations doesn't matter.
        """
        m = IO.pure(x)
        f = lambda n: IO.pure(n + a)
        g = lambda n: IO.pure(n * b)

        # Method 1: bind twice sequentially
        result1 = m.flat_map(f).flat_map(g).run()

        # Method 2: bind with nested bind
        result2 = m.flat_map(lambda n: f(n).flat_map(g)).run()

        assert result1 == result2, (
            f"Monad associativity violated: {result1} != {result2}"
        )


# =================================================================
# IO Monad: Basic Operations
# =================================================================


class TestIOBasics:
    """Test basic IO operations."""

    def test_io_pure_returns_value(self) -> None:
        """IO.pure should wrap a value."""
        io = IO.pure(42)
        assert io.run() == 42

    def test_io_thunk_executes(self) -> None:
        """IO from thunk should execute the function."""
        side_effect = []

        def action() -> int:
            side_effect.append(1)
            return 42

        io = IO(action)

        # Not executed yet
        assert len(side_effect) == 0

        # Execute
        result = io.run()

        # Now executed
        assert result == 42
        assert len(side_effect) == 1

    def test_io_thunk_executes_multiple_times(self) -> None:
        """Each call to run() executes the action."""
        counter = [0]

        def action() -> int:
            counter[0] += 1
            return counter[0]

        io = IO(action)

        assert io.run() == 1
        assert io.run() == 2
        assert io.run() == 3

    def test_io_map_is_lazy(self) -> None:
        """map should not execute the action."""
        side_effect = []

        io = IO(lambda: side_effect.append(1))
        mapped = io.map(lambda _: 42)

        # Not executed yet
        assert len(side_effect) == 0

        # Execute
        mapped.run()

        # Now executed
        assert len(side_effect) == 1

    def test_io_flat_map_is_lazy(self) -> None:
        """flat_map should not execute the action."""
        side_effect = []

        io = IO.pure(1)
        bound = io.flat_map(lambda x: IO(lambda: side_effect.append(x)))

        # Not executed yet
        assert len(side_effect) == 0

        # Execute
        bound.run()

        # Now executed
        assert len(side_effect) == 1

    def test_io_then_discards_first_result(self) -> None:
        """then should run both actions but return only second result."""
        io1 = IO.pure(10)
        io2 = IO.pure(20)

        result = io1.then(io2).run()
        assert result == 20

    def test_io_and_then_is_alias_for_flat_map(self) -> None:
        """and_then should behave like flat_map."""
        io = IO.pure(5)
        f = lambda x: IO.pure(x * 2)

        result1 = io.flat_map(f).run()
        result2 = io.and_then(f).run()

        assert result1 == result2 == 10


# =================================================================
# IO Utility Functions
# =================================================================


class TestIOUtilities:
    """Test IO utility functions."""

    def test_sequence_empty_list(self) -> None:
        """sequence of empty list should return empty list."""
        result = sequence([]).run()
        assert result == []

    @given(st.lists(small_ints, max_size=10))
    @settings(max_examples=30)
    def test_sequence_pure_values(self, xs: list[int]) -> None:
        """sequence should collect all results."""
        ios = [IO.pure(x) for x in xs]
        result = sequence(ios).run()
        assert result == xs

    def test_sequence_executes_in_order(self) -> None:
        """sequence should execute actions in order."""
        order = []

        def make_action(n: int) -> IO[int]:
            return IO(lambda: order.append(n) or n)

        ios = [make_action(1), make_action(2), make_action(3)]
        sequence(ios).run()

        assert order == [1, 2, 3]

    @given(st.lists(small_ints, max_size=10), tiny_ints)
    @settings(max_examples=30)
    def test_traverse_maps_and_sequences(self, xs: list[int], a: int) -> None:
        """traverse should map f over xs and sequence."""
        f = lambda x: IO.pure(x + a)

        result = traverse(f, xs).run()
        expected = [x + a for x in xs]

        assert result == expected

    def test_when_true_executes(self) -> None:
        """when with True should execute the action."""
        side_effect = []
        io = IO(lambda: side_effect.append(1))

        when(True, io).run()
        assert len(side_effect) == 1

    def test_when_false_skips(self) -> None:
        """when with False should skip the action."""
        side_effect = []
        io = IO(lambda: side_effect.append(1))

        when(False, io).run()
        assert len(side_effect) == 0

    def test_unless_false_executes(self) -> None:
        """unless with False should execute the action."""
        side_effect = []
        io = IO(lambda: side_effect.append(1))

        unless(False, io).run()
        assert len(side_effect) == 1

    def test_unless_true_skips(self) -> None:
        """unless with True should skip the action."""
        side_effect = []
        io = IO(lambda: side_effect.append(1))

        unless(True, io).run()
        assert len(side_effect) == 0


# =================================================================
# IO Monad: Composition Properties
# =================================================================


class TestIOComposition:
    """Test that IO composition works correctly."""

    @given(small_ints, tiny_ints, tiny_ints, tiny_ints)
    @settings(max_examples=30)
    def test_map_composition_equivalence(
        self, x: int, a: int, b: int, c: int
    ) -> None:
        """
        Multiple maps should be equivalent to a single map with composed functions.
        """
        io = IO.pure(x)

        f = lambda n: n + a
        g = lambda n: n * b
        h = lambda n: n - c

        # Multiple maps
        result1 = io.map(f).map(g).map(h).run()

        # Single composed map
        result2 = io.map(lambda n: h(g(f(n)))).run()

        assert result1 == result2

    @given(small_ints, tiny_ints, tiny_ints)
    @settings(max_examples=30)
    def test_flat_map_map_equivalence(self, x: int, a: int, b: int) -> None:
        """
        flat_map with pure should be equivalent to map.

        m.map(f) == m.flat_map(lambda x: IO.pure(f(x)))
        """
        m = IO.pure(x)
        f = lambda n: n + a

        result1 = m.map(f).run()
        result2 = m.flat_map(lambda n: IO.pure(f(n))).run()

        assert result1 == result2

    @given(small_ints, tiny_ints, tiny_ints)
    @settings(max_examples=30)
    def test_then_chains_correctly(self, x: int, a: int, b: int) -> None:
        """
        then should chain actions correctly.
        """
        io1 = IO.pure(x + a)
        io2 = IO.pure(b)

        # then discards first result
        result = io1.then(io2).run()
        assert result == b


# =================================================================
# Effect Integration (placeholder for future)
# =================================================================


class TestEffectIntegration:
    """Test integration between Effect enum and IO monad (future)."""

    def test_effect_enum_exists(self) -> None:
        """Effect enum should be importable."""
        assert Effect.PURE is not None
        assert Effect.IO is not None
        assert Effect.NETWORK is not None
        assert Effect.DATABASE is not None
        assert Effect.RANDOM is not None
        assert Effect.TIME is not None

    # Future: Test that morphisms track effects correctly
    # Future: Test that IO actions can be tagged with effects
    # Future: Test effect composition rules
