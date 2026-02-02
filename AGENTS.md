# AGENTS.md

This file contains guidelines for agentic coding agents working in this stock quotation and quantitative trading backtest repository.

## Build/Lint/Test Commands

### Primary Commands

- **Run all tests**: `pytest` or `nox -s tests`
- **Run single test**: `pytest tests/test_file.py::test_function_name -v`
- **Run linting**: `flake8 --config .flake8` or `nox -s lint`
- **Run type checking**: `mypy --no-strict-optional --ignore-missing-imports`
- **Format code**: `black .`
- **Reorder imports**: `reorder-python-imports --py3-plus .`
- **Run all quality checks**: `tox` or `pipx run tox`

### Tox Environments

- `tox -e py311`: Python 3.11 tests
- `tox -e py312`: Python 3.12 tests
- `tox -e py313`: Python 3.13 tests
- `tox -e lint`: Run linting only
- `tox -e docs`: Build documentation

### Pre-commit Hooks

- **Install hooks**: `pre-commit install`
- **Run all hooks**: `pre-commit run --all-files`

## Code Style Guidelines

### Import Style

- Use `reorder-python-imports --py3-plus` for import organization
- Order: standard library → third-party → local imports
- Use absolute imports when possible

### Formatting

- **Line length**: Maximum 160 characters (`.flake8`)
- **Indentation**: 4 spaces
- **String quotes**: Prefer double quotes for consistency
- Run `black .` before committing

### Type Hints

- Use type hints for function parameters and return values
- Use `# type: ignore` when necessary
- Run `mypy --no-strict-optional --ignore-missing-imports`

### Naming Conventions

Based on `.pylintrc`:

- **Variables/Functions**: `snake_case` (e.g., `get_all_stocks_today`)
- **Constants**: `UPPER_SNAKE_CASE` (e.g., `DATABASE_NAME`)
- **Classes**: `PascalCase` (e.g., `StockDataProcessor`)
- **Private members**: Prefix with `_` (e.g., `_internal_method`)
- **Good names**: `i, j, k, ex, Run, _`
- **Avoid**: `foo, bar, baz, toto, tutu, tata`

### Code Structure

- **Max complexity**: 10 (flake8)
- **Max arguments**: 20 per function
- **Max statements**: 50 per function
- **Max branches**: 12 per function
- **Max locals**: 20 per function

### Error Handling

- Use specific exceptions (avoid bare `except:` or `Exception`)
- Use `logging` module for logging
- Close database connections with context managers
- Load environment variables via `python-dotenv`

### Documentation

- Docstrings encouraged but not strictly required (min-length: -1)
- Comments in Chinese acceptable (README uses Chinese)
- Use TODO/FIXME/XXX tags sparingly

## Project Structure

```
stocks_quotation_quant_backtest/
├── src/                      # Source code
│   ├── data_collection/      # Data fetching scripts
│   │   ├── collectors/       # Data source collectors
│   │   └── processors/       # Data processors
│   ├── strategies/           # Quantitative strategies
│   └── visualization/        # Visualization tools
├── tests/                    # Test files
├── config/                   # Configuration files
├── data/                     # Data storage
├── docs/                     # Documentation
└── tools/                    # Utility tools
```

## Database

- **Primary**: MongoDB (recommended)
- **Legacy**: MySQL (deprecated)
- Use environment variables for credentials (`.env` file)
- Connection libraries: `pymongo`, `pymysql`

## Key Dependencies

- `easyquotation`: Real-time stock quotes
- `tushare`: Financial data API
- `baostock`: Historical stock data
- `akshare`: Alternative financial data
- `pyecharts`: Data visualization
- `pymongo`: MongoDB client
- `pandas`: Data manipulation
- `python-dotenv`: Environment management

## Security

- No hardcoded credentials in code
- Use environment variables for sensitive data
- Private keys detected by pre-commit hooks
- Database connections use SSL when possible

## Python Version Support

- Python 3.6, 3.7, 3.8, 3.10, 3.11, 3.12, 3.13
- Use `--py36-plus` or newer syntax

## Testing

- Use `pytest` for testing
- Mock external APIs (tushare, easyquotation, baostock) in unit tests
- Integration tests needed for database operations
- Run with coverage: `pytest --cov=src`

## Performance

- Use async operations where applicable
- Consider caching for expensive API calls
- Pool/reuse database connections
- Handle large file operations efficiently

## Development Setup

```bash
pip install -r requirements.txt
pre-commit install
pip install nox tox
```
