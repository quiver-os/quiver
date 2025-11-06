Run Quiver tests with various options.

Usage:
  /test [scope] [options]

Examples:
  /test                    # Run all tests
  /test unit               # Run only unit tests
  /test integration        # Run only integration tests
  /test coverage           # Run with coverage report
  /test test_plugins.py    # Run specific test file
  /test -v                 # Verbose output
  /test unit -v            # Unit tests with verbose output

Available scopes:
  (none)       - Run all tests
  unit         - Run tests/unit/ only
  integration  - Run tests/integration/ only
  coverage     - Run with coverage report and show missing lines

Options:
  -v, --verbose  - Show detailed test output
  -x             - Stop on first failure
  -k <pattern>   - Run tests matching pattern
  --pdb          - Drop into debugger on failure

The command will:
1. Set QUIVER_NO_AUTO_DISCOVER=1 to disable plugin auto-discovery during tests
2. Run pytest with appropriate flags
3. Show test results and coverage if requested
4. Highlight any failures

Note: Tests are run with uv to ensure proper environment isolation.
