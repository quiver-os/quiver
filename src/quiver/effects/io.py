"""
IO Monad for Quiver.

Provides a pure, composable way to describe computations with side effects.
The IO monad defers execution, allowing effects to be:
- Composed without executing
- Tested without side effects
- Optimized before running
- Tracked at the type level

Based on Haskell's IO monad and inspired by Scala's ZIO/Cats Effect.

Category Theory Foundation:
The IO monad is a strong monad in the category of Python types.
It satisfies the monad laws:
1. Left identity:  IO.pure(x).flat_map(f) == f(x)
2. Right identity: m.flat_map(IO.pure) == m
3. Associativity:  m.flat_map(f).flat_map(g) == m.flat_map(lambda x: f(x).flat_map(g))

These laws ensure composition is well-behaved and predictable.
"""

from __future__ import annotations

from typing import Any, Callable, Generic, TypeVar, cast

# Type variables
T = TypeVar("T")
U = TypeVar("U")
V = TypeVar("V")


class IO(Generic[T]):
    """
    IO monad: a description of a computation that may have side effects.

    An IO[T] is a deferred computation that, when executed, produces a value of type T.
    The computation is not run until explicitly requested via `run()`.

    This separation of description (pure) and execution (impure) allows:
    - Pure composition of effectful operations
    - Effect tracking at type level
    - Testability (mock the action, not the side effects)
    - Optimization before execution

    Examples:
        >>> # Pure - builds description
        >>> action = IO(lambda: print("Hello"))
        >>> # Nothing printed yet!
        >>>
        >>> # Impure - executes
        >>> action.run()
        Hello

        >>> # Composition (still pure)
        >>> action2 = IO.pure(5).map(lambda x: x * 2)
        >>> action2.run()  # Returns 10

        >>> # Monadic composition
        >>> def read_file(path: str) -> IO[str]:
        ...     return IO(lambda: open(path).read())
        >>>
        >>> def process(content: str) -> IO[int]:
        ...     return IO.pure(len(content))
        >>>
        >>> pipeline = read_file("data.txt").flat_map(process)
        >>> result = pipeline.run()  # Returns length of file

    Category Theory:
        IO is a functor:  fmap :: (a -> b) -> IO a -> IO b
        IO is applicative: pure :: a -> IO a, (<*>) :: IO (a -> b) -> IO a -> IO b
        IO is a monad: (>>=) :: IO a -> (a -> IO b) -> IO b

    Purity Guarantee:
        All methods except `run()` are pure - they build descriptions without executing.
        Only `run()` crosses the purity boundary and performs side effects.
    """

    def __init__(self, action: Callable[[], T]) -> None:
        """
        Create an IO action from a thunk (zero-argument function).

        Args:
            action: A function that takes no arguments and returns T.
                    This function may have side effects.

        Note:
            The action is NOT executed during __init__.
            It's stored for later execution via run().

        Examples:
            >>> io = IO(lambda: 42)  # Pure - nothing executed
            >>> io.run()             # Impure - returns 42
        """
        self._action = action

    @classmethod
    def pure(cls, value: T) -> IO[T]:
        """
        Lift a pure value into the IO monad.

        This is the monadic 'return' or 'pure' operation.
        Creates an IO action that, when run, simply returns the value.

        Args:
            value: A pure value of type T

        Returns:
            IO[T] that returns the value when executed

        Monad Law (Left Identity):
            IO.pure(x).flat_map(f) == f(x)

        Examples:
            >>> io = IO.pure(42)
            >>> io.run()  # Returns 42

            >>> # Useful for lifting pure values into IO context
            >>> def process(x: int) -> IO[str]:
            ...     return IO.pure(str(x))
        """
        return IO(lambda: value)

    def map(self, f: Callable[[T], U]) -> IO[U]:
        """
        Functor map: transform the value inside the IO.

        Applies a pure function to the result of this IO action,
        without executing either action.

        Args:
            f: A pure function from T to U

        Returns:
            IO[U] that applies f to the result of this IO

        Functor Laws:
            1. Identity: io.map(lambda x: x) == io
            2. Composition: io.map(f).map(g) == io.map(lambda x: g(f(x)))

        Examples:
            >>> io = IO.pure(5)
            >>> io2 = io.map(lambda x: x * 2)
            >>> io2.run()  # Returns 10

            >>> # Composition
            >>> io3 = io.map(lambda x: x + 1).map(lambda x: x * 2)
            >>> io3.run()  # Returns 12
        """
        return IO(lambda: f(self._action()))

    def apply(self, io_f: IO[Callable[[T], U]]) -> IO[U]:
        """
        Applicative apply: apply a function inside an IO to a value inside an IO.

        Args:
            io_f: An IO containing a function from T to U

        Returns:
            IO[U] that applies the function to this value

        Applicative Laws:
            1. Identity: IO.pure(lambda x: x).apply(v) == v
            2. Composition: IO.pure(compose).apply(u).apply(v).apply(w) == u.apply(v.apply(w))
            3. Homomorphism: IO.pure(f).apply(IO.pure(x)) == IO.pure(f(x))
            4. Interchange: u.apply(IO.pure(y)) == IO.pure(lambda f: f(y)).apply(u)

        Examples:
            >>> io_f = IO.pure(lambda x: x * 2)
            >>> io_v = IO.pure(5)
            >>> io_f.apply(io_v).run()  # Returns 10
        """
        return IO(lambda: io_f._action()(self._action()))

    def flat_map(self, f: Callable[[T], IO[U]]) -> IO[U]:
        """
        Monadic bind (>>=): sequence two IO actions.

        Runs this IO, passes its result to f, then runs the resulting IO.
        This is the fundamental operation for sequencing effectful computations.

        Args:
            f: A function from T to IO[U]

        Returns:
            IO[U] that sequences this IO with the result of f

        Monad Laws:
            1. Left identity:  IO.pure(x).flat_map(f) == f(x)
            2. Right identity: m.flat_map(IO.pure) == m
            3. Associativity:  m.flat_map(f).flat_map(g) == m.flat_map(lambda x: f(x).flat_map(g))

        Examples:
            >>> def read_file(path: str) -> IO[str]:
            ...     return IO(lambda: open(path).read())
            >>>
            >>> def word_count(content: str) -> IO[int]:
            ...     return IO.pure(len(content.split()))
            >>>
            >>> pipeline = read_file("data.txt").flat_map(word_count)
            >>> pipeline.run()  # Returns word count

            >>> # Monadic composition is associative
            >>> m.flat_map(f).flat_map(g) == m.flat_map(lambda x: f(x).flat_map(g))
        """
        return IO(lambda: f(self._action()).run())

    def then(self, io_next: IO[U]) -> IO[U]:
        """
        Sequence two IO actions, discarding the result of the first.

        Equivalent to: self.flat_map(lambda _: io_next)

        Args:
            io_next: The IO action to run after this one

        Returns:
            IO[U] that runs both actions but returns only the second result

        Examples:
            >>> log = IO(lambda: print("Starting..."))
            >>> compute = IO.pure(42)
            >>> log.then(compute).run()
            Starting...
            42
        """
        return self.flat_map(lambda _: io_next)

    def and_then(self, f: Callable[[T], IO[U]]) -> IO[U]:
        """
        Alias for flat_map (more readable for some use cases).

        Args:
            f: A function from T to IO[U]

        Returns:
            IO[U] that sequences this IO with the result of f

        Examples:
            >>> IO.pure(5).and_then(lambda x: IO.pure(x * 2)).run()
            10
        """
        return self.flat_map(f)

    def run(self) -> T:
        """
        Execute the IO action and return its result.

        This is the only impure operation on IO - it crosses the boundary
        from pure description to actual execution.

        Returns:
            The result of executing the action

        Side Effects:
            May perform arbitrary side effects as defined by the action.

        Examples:
            >>> io = IO(lambda: print("Hello"))
            >>> io.run()  # Prints "Hello" and returns None

            >>> io2 = IO.pure(42)
            >>> io2.run()  # Returns 42

        Category Theory Note:
            `run()` is the counit of the IO monad adjunction.
            It extracts the value from the computational context.
        """
        return self._action()

    def __repr__(self) -> str:
        """String representation of IO (for debugging)."""
        return f"IO(<deferred computation>)"

    def __eq__(self, other: object) -> bool:
        """
        Equality for IO is based on observational equivalence.

        Two IO actions are equal if they produce the same results when executed.
        However, since we can't compare functions directly, we consider
        IO actions equal only if they're the same object.

        Note:
            True observational equivalence would require running both actions
            and comparing results, which defeats the purpose of purity.
            For property testing, we use semantic equality instead.
        """
        if not isinstance(other, IO):
            return NotImplemented
        # Referential equality (same object)
        # For testing, we'll verify monad laws semantically via run()
        return self is other


# Utility functions for working with IO


def sequence(ios: list[IO[T]]) -> IO[list[T]]:
    """
    Execute a list of IO actions in sequence and collect results.

    Args:
        ios: A list of IO actions

    Returns:
        IO[list[T]] that runs all actions and returns their results

    Examples:
        >>> actions = [IO.pure(1), IO.pure(2), IO.pure(3)]
        >>> sequence(actions).run()  # Returns [1, 2, 3]

    Category Theory:
        This is the sequence operation from Traversable.
        sequence :: [IO a] -> IO [a]
    """
    if not ios:
        return IO.pure([])

    def go() -> list[T]:
        results: list[T] = []
        for io in ios:
            results.append(io.run())
        return results

    return IO(go)


def traverse(f: Callable[[T], IO[U]], xs: list[T]) -> IO[list[U]]:
    """
    Map each element to an IO action, then sequence the results.

    Equivalent to: sequence([f(x) for x in xs])

    Args:
        f: A function from T to IO[U]
        xs: A list of values

    Returns:
        IO[list[U]] that maps f over xs and sequences the results

    Examples:
        >>> def fetch(id: int) -> IO[str]:
        ...     return IO.pure(f"data_{id}")
        >>>
        >>> traverse(fetch, [1, 2, 3]).run()
        ['data_1', 'data_2', 'data_3']

    Category Theory:
        This is the traverse operation from Traversable.
        traverse :: (a -> IO b) -> [a] -> IO [b]
    """
    return sequence([f(x) for x in xs])


def forever(io: IO[Any]) -> IO[None]:
    """
    Run an IO action forever (infinite loop).

    Warning: This will never return unless the action raises an exception.

    Args:
        io: The IO action to repeat

    Returns:
        IO[None] that loops forever

    Examples:
        >>> poll = IO(lambda: check_for_updates())
        >>> forever(poll).run()  # Polls forever
    """

    def loop() -> None:
        while True:
            io.run()

    return IO(loop)


def when(condition: bool, io: IO[None]) -> IO[None]:
    """
    Conditionally execute an IO action.

    If condition is True, run the IO. Otherwise, do nothing.

    Args:
        condition: Whether to run the action
        io: The IO action to conditionally run

    Returns:
        IO[None] that runs the action if condition is True

    Examples:
        >>> debug = IO(lambda: print("Debug info"))
        >>> when(DEBUG_MODE, debug).run()
    """
    if condition:
        return io
    else:
        return IO.pure(None)


def unless(condition: bool, io: IO[None]) -> IO[None]:
    """
    Conditionally execute an IO action (inverted logic).

    If condition is False, run the IO. Otherwise, do nothing.

    Args:
        condition: Whether to skip the action
        io: The IO action to conditionally run

    Returns:
        IO[None] that runs the action if condition is False

    Examples:
        >>> cleanup = IO(lambda: delete_temp_files())
        >>> unless(KEEP_TEMP, cleanup).run()
    """
    return when(not condition, io)
