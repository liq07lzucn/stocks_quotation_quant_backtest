# AGENTS.md

This file contains guidelines and commands for agentic coding agents working in this stock quotation and quantitative trading backtest repository.

## Build/Lint/Test Commands

### Primary Development Commands

- **Run tests**: `nox -s tests` or `pytest`
- **Run linting**: `nox -s lint` or `flake8 --config .flake8`
- **Run type checking**: `mypy --no-strict-optional --ignore-missing-imports`
- **Run all quality checks**: `pipx run tox`
- **Format code**: `black .`
- **Reorder imports**: `reorder-python-imports --py3-plus .`

### Running Individual Tests

Since there are no dedicated test files in repository, tests are run through pytest:

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific file (if test files exist)
pytest path/to/test_file.py

# Run with coverage
pytest --cov=

# Run with specific Python version via tox
tox -e py311
tox -e py312
tox -e py313
```

### Nox Sessions

- `nox -s tests`: Run the test session
- `nox -s lint`: Run the linting session with flake8 and import order checks

### Tox Environments

- `tox -e py311`: Run tests with Python 3.11
- `tox -e py312`: Run tests with Python 3.12
- `tox -e py313`: Run tests with Python 3.13
- `tox -e lint`: Run linting environment
- `tox -e docs`: Build documentation
- `tox`: Run all environments sequentially

## Code Style Guidelines

### Import Style

- Use `reorder-python-imports` for import organization
- Imports should follow PEP8 style: standard library → third-party → local imports
- Use absolute imports when possible
- Type hints should be imported from `typing` module

### Formatting

- **Line length**: Maximum 160 characters (configured in .flake8)
- **Indentation**: 4 spaces
- **String quotes**: Prefer double quotes for consistency
- **Trailing whitespace**: Not allowed (enforced by pre-commit hooks)

### Type Hints

- Use type hints for function parameters and return values
- Import types from `typing` module
- Use `# type: ignore` for type checking issues when necessary
- Install type stub packages: `types-PyMySQL`, etc.

### Naming Conventions

Based on .pylintrc configuration:

- **Variables/Functions**: `snake_case` with lowercase letters and underscores (e.g., `get_all_stocks_today`)
- **Constants**: `UPPER_SNAKE_CASE` (e.g., `DATABASE_NAME`)
- **Classes**: `PascalCase` (e.g., `StockDataProcessor`)
- **Private members**: Prefix with underscore (e.g., `_internal_method`)
- **Good names**: `i, j, k, ex, Run, _` (allowed short names)
- **Bad names**: Avoid `foo, bar, baz, toto, tutu, tata`

### Error Handling

- Use specific exception handling instead of catching `Exception`
- Logging should use the `logging` module
- Database connections should be properly closed using context managers or try-finally blocks
- Environment variables should be loaded using `python-dotenv`

### Code Structure

- **Maximum complexity**: 10 (configured in flake8)
- **Maximum arguments per function**: 20 (pylint configuration)
- **Maximum statements per function**: 50
- **Maximum branches per function**: 12
- **Maximum locals per function**: 20

### Documentation

- Use docstrings for functions and classes (min length: -1, so not strictly required)
- Comments should be in Chinese where appropriate (README and some files use Chinese)
- TODO/FIXME/XXX tags are recognized and should be used sparingly

### Database and Environment

- Use environment variables for database credentials
- MongoDB is the primary database (migrated from MySQL)
- Use `pymongo` for MongoDB connections
- Use `pymysql` for MySQL connections (legacy)

### Pre-commit Hooks

The project uses extensive pre-commit hooks:

- Black for code formatting (v25.1.0)
- Flake8 for linting (v7.0.0) with .flake8 config
- MyPy for type checking (v0.910-1) with --no-strict-optional
- Prettier for file formatting (v2.5.0)
- Shell script linting and formatting (shfmt v0.0.2, shell-lint v1.0.5)
- YAML linting with --strict mode (v1.26.3)
- Import reordering (--py3-plus)
- pyupgrade for Python 3.6+ syntax upgrades
- check-merge-conflict, trailing-whitespace, end-of-file-fixer
- detect-private-key for security
- check-added-large-files for performance

### Testing Strategy

- Use pytest for testing
- No specific test files currently exist in the repository
- Integration tests may be needed for database operations
- Mock external APIs (tushare, easyquotation, baostock) in unit tests

### Python Version Support

- Supports Python 3.6, 3.7, 3.8, 3.10, 3.11, 3.12, 3.13
- Use `--py36-plus` or newer syntax as appropriate

### Frontend Development Guidelines

#### JavaScript/Vue.js Debugging

- **DOM Element Access**: Always check if elements exist before calling DOM methods
- **getComputedStyle Errors**: This error occurs when passing null/undefined to getComputedStyle
  - **Common Causes**: Element not found in DOM, timing issues, incorrect CSS selectors
  - **Debug Steps**:
    1. Check browser DevTools Network tab for 404 errors (missing assets)
    2. Verify DOM elements exist before accessing them
    3. Use defensive programming: `if (element && typeof element === 'object')`
    4. Ensure proper Vue lifecycle hook usage (mounted, updated)
- **Error Location**: The error is occurring in minified JavaScript at `ho` function
  - Check source maps in DevTools for unminified code
  - Look for DOM manipulation code in Vue components

#### Frontend Build Commands

- **Development server**: `npm run dev` or `yarn dev`
- **Build for production**: `npm run build` or `yarn build`
- **Lint JavaScript/TypeScript**: `npm run lint` or `eslint --ext .js,.vue,.ts`
- **Run frontend tests**: `npm run test` or `yarn test`
- **Type checking**: `npm run type-check` or `vue-tsc --noEmit`

#### Frontend Code Style

- **Vue.js**: Use Vue 3 Composition API where possible
- **TypeScript**: Enable strict mode and proper type definitions
- **CSS/SCSS**: Use scoped styles in Vue components
- **Naming**: Use PascalCase for component names, kebab-case for files
- **Error Handling**: Add proper null checks before DOM manipulation

#### Frontend File Structure

- `src/visualization/`: Frontend visualization scripts
- `examples/kline.html`: Static HTML files for charts
- Assets are typically served from `dist/` or `assets/` directories
- Vue components should be organized by feature

#### Browser Debugging Tips

- Use browser DevTools to inspect elements and debug JavaScript
- Check Network tab for failed asset loads (404 errors)
- Console errors often indicate missing DOM elements or timing issues
- Vue DevTools extension recommended for Vue.js debugging
- Use `console.log` and `debugger` statements for debugging minified code
- Check source maps to map minified code back to original source files

### Python Version Support

- Supports Python 3.6, 3.7, 3.8, 3.10, 3.11, 3.12, 3.13
- Use `--py36-plus` or newer syntax as appropriate

### Dependencies

Key external libraries from requirements.txt:

- `easyquotation`: Real-time stock quotes
- `tushare`: Financial data
- `baostock`: Stock data
- `pyecharts`: Data visualization
- `pymongo`: MongoDB client
- `pymysql`: MySQL client
- `pandas`: Data manipulation
- `python-dotenv`: Environment variable management
- `akshare`: Alternative financial data source
- `dotenv`: Environment variable loading

### File Organization

- `src/data_collection/`: Data fetching scripts
- `src/visualization/`: Frontend visualization scripts
- `config/database/`: Database-related files
- `config/docker/`: Docker configuration
- Configuration files in root directory (.flake8, .pylintrc, etc.)

### Security

- No hardcoded credentials in code
- Use environment variables for sensitive data
- Private keys are detected by pre-commit hooks
- Database connections should use SSL when possible

### Performance Considerations

- Use async operations where applicable (see main_download_async.py)
- Consider caching for expensive API calls
- Database connections should be pooled or reused
- Large file operations should be handled efficiently

### Development Environment Setup

- Install dependencies: `pip install -r requirements.txt`
- Install pre-commit hooks: `pre-commit install`
- Install nox: `pip install nox` for session management
- Install tox: `pip install tox` for multi-environment testing

### Debugging and Troubleshooting

- For JavaScript errors in frontend, use browser DevTools Console
- Run linting with `nox -s lint` to catch code style issues
- Use `tox -e lint` to run flake8 with project configuration
- Check MongoDB connections if database operations fail
- Verify API keys and environment variables for external services

### Development Environment Setup

- Install dependencies: `pip install -r requirements.txt`
- Install pre-commit hooks: `pre-commit install`
- Install nox: `pip install nox` for session management
- Install tox: `pip install tox` for multi-environment testing

### Debugging and Troubleshooting

- For JavaScript errors in frontend, use browser DevTools Console
- Run linting with `nox -s lint` to catch code style issues
- Use `tox -e lint` to run flake8 with project configuration
- Check MongoDB connections if database operations fail
- Verify API keys and environment variables for external services

## Flask API Server

### Starting the API Server

The project includes a Flask API server with AkShare integration for stock data.

```bash
# Start API server only (port 5000)
./start_api.sh --kill

# Start frontend only (port 5173)
./start_frontend.sh --kill

# Start both services
./start_all.sh --kill
```

The `--kill` flag stops any existing processes on the respective ports before starting.

### API Endpoints

- `GET /api/stocks/search?q=<query>` - Search for stocks
- `GET /api/stocks/<symbol>/kline?period=<period>` - Get K-line data
- `GET /api/cache/clear` - Clear the data cache
- `GET /api/cache/status` - Get cache status
- `GET /docs/` - Swagger API documentation

### Swagger Documentation

API documentation is available at http://localhost:5000/docs/ when the server is running.

### Environment Variables

- `PYTHONPATH`: Set automatically by start_api.sh to the project root
- `FLASK_DEBUG`: Set to false by default

### Python Version Support

- Supports Python 3.6, 3.7, 3.8, 3.10, 3.11, 3.12, 3.13
- Use `--py36-plus` or newer syntax as appropriate
