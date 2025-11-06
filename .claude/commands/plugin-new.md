Scaffold a new Quiver plugin with best practices built-in.

Usage:
  /plugin-new <plugin-name> [options]

Examples:
  /plugin-new postgres                   # Create quiver-postgres plugin
  /plugin-new my-custom-plugin           # Create quiver-my-custom-plugin
  /plugin-new rest --with-backend        # Include backend implementation
  /plugin-new polars --with-cache        # Include cache backend

The command will create a complete plugin structure:

quiver-<plugin-name>/
├── src/
│   └── quiver_<plugin_name>/
│       ├── __init__.py      # Plugin class + exports
│       ├── morphisms.py     # Morphism implementations
│       ├── backend.py       # Backend implementation (if --with-backend)
│       └── cache.py         # Cache backend (if --with-cache)
├── tests/
│   ├── __init__.py
│   ├── test_morphisms.py
│   └── test_integration.py
├── docs/
│   └── index.md
├── examples/
│   └── basic_usage.py
├── pyproject.toml           # Properly configured
├── README.md                # With usage examples
├── LICENSE                  # MIT by default
├── .gitignore              # Python gitignore
└── CHANGELOG.md            # Version history template

What gets generated:

1. **Plugin Class** with proper versioning:
   - min_quiver_version set correctly
   - max_quiver_version pinned appropriately
   - Placeholder morphism types
   - Dependency declarations

2. **Example Morphism** showing best practices:
   - Proper type annotations
   - Effect tracking (is_pure)
   - Resource tracking (cost, latency)
   - Clear docstrings

3. **Tests** ready to run:
   - Unit tests for morphisms
   - Integration tests
   - pytest configuration

4. **Documentation**:
   - README with installation and usage
   - API documentation template
   - Contributing guidelines

5. **Entry Point** configured in pyproject.toml:
   ```toml
   [project.entry-points."quiver.plugins"]
   <plugin-name> = "quiver_<plugin_name>:Plugin"
   ```

Options:
  --with-backend    Include backend implementation template
  --with-cache      Include cache backend template
  --description     Set plugin description (interactive prompt if not provided)
  --author          Set author name (uses git config by default)

After creation:
1. cd into the plugin directory
2. Review and customize the generated code
3. Run `uv sync` to install dependencies
4. Run tests with `uv run pytest`
5. Implement your morphisms
6. Publish to PyPI when ready

The generated plugin follows all Quiver best practices and is ready for development!
