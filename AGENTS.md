# AGENTS.md

Guidelines for agentic coding agents working in this stock quotation and quantitative trading backtest repository.

## Build/Lint/Test Commands

### Essential Commands

- **Run all tests**: `pytest` or `nox -s tests`
- **Run single test**: `pytest tests/test_strategies/test_td_sequential.py::test_function_name -v`
- **Run specific test file**: `pytest tests/test_strategies/test_rsi_expert.py -v`
- **Run with coverage**: `pytest --cov=backend --cov-report=term-missing`
- **Run linting**: `flake8 --config .flake8` or `nox -s lint`
- **Run type checking**: `mypy --no-strict-optional --ignore-missing-imports`
- **Format code**: `black .`
- **Reorder imports**: `reorder-python-imports --py3-plus .`
- **Run all checks**: `tox` or `pre-commit run --all-files`

### Tox Environments

- `tox -e py38`: Python 3.8 tests
- `tox -e py310`: Python 3.10 tests
- `tox -e py311`: Python 3.11 tests
- `tox -e py312`: Python 3.12 tests
- `tox -e py313`: Python 3.13 tests
- `tox -e lint`: Run linting only

### Pre-commit Hooks

- **Install**: `pre-commit install`
- **Run all**: `pre-commit run --all-files`

## Code Style Guidelines

### Import Style

- Use `reorder-python-imports --py3-plus` for import organization
- Order: standard library → third-party → local imports
- Use absolute imports when possible

### Formatting (from `.flake8`)

- **Line length**: Maximum 160 characters
- **Indentation**: 4 spaces
- **String quotes**: Prefer double quotes for consistency
- Run `black .` before committing
- **Ignored flake8 rules**: E402, E203, E722, F541, C901, W503, F401, E226, F841

### Type Hints

- Use type hints for function parameters and return values
- Use `# type: ignore` when necessary
- Run `mypy --no-strict-optional --ignore-missing-imports`

### Naming Conventions (from `.pylintrc`)

- **Variables/Functions**: `snake_case` (e.g., `get_all_stocks_today`)
- **Constants**: `UPPER_SNAKE_CASE` (e.g., `DATABASE_NAME`)
- **Classes**: `PascalCase` (e.g., `StockDataProcessor`)
- **Private members**: Prefix with `_` (e.g., `_internal_method`)
- **Good names**: `i, j, k, ex, Run, _`
- **Avoid**: `foo, bar, baz, toto, tutu, tata`

### Code Structure Limits

- **Max complexity**: 10 (flake8)
- **Max arguments**: 20 per function
- **Max statements**: 50 per function
- **Max branches**: 12 per function
- **Max locals**: 20 per function
- **Max nested blocks**: 5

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
├── backend/
│   ├── api/                    # Flask API server
│   ├── data_collection/        # Data fetching scripts
│   │   ├── collectors/         # Data source collectors
│   │   ├── processors/         # Data processors
│   │   └── baostock_lib/      # Baostock async download
│   ├── strategies/             # Quantitative strategies
│   └── visualization/         # Visualization tools
├── frontend/                   # React + Vite frontend
├── tests/test_strategies/      # Strategy tests
├── config/                     # Configuration files
├── data/                       # Data storage (git-ignored)
├── scripts/                    # Utility scripts
├── tools/                      # Development tools
└── examples/                   # Example files
```

## Testing Guidelines

- Use `pytest` for testing
- Mock external APIs (tushare, easyquotation, baostock) in unit tests
- Test naming: `test_*.py` files with `test_*` functions
- Test location: `tests/test_strategies/`
- Run with coverage: `pytest --cov=backend`

## Security

- No hardcoded credentials in code
- Use environment variables for sensitive data (`.env` file)
- Private keys detected by pre-commit hooks

## Git Workflow

### Branch Naming

- Feature branches: `feature/strategy-name`
- Bug fixes: `fix/issue-description`
- Documentation: `docs/update-description`

### Before Committing

1. Run tests: `pytest`
2. Run linting: `nox -s lint`
3. Format code: `black .`
4. Review changes: `git diff`

## Development Setup

```bash
pip install -r requirements.txt
pre-commit install
pip install nox tox pytest
pip install types-PyMySQL
```

## Flask API (if applicable)

- **Start API**: `./start_api.sh --kill` (port 5000)
- **Start frontend**: `./start_frontend.sh --kill` (port 5173)
- **Start all**: `./start_all.sh --kill`
- **API docs**: http://localhost:5000/docs/

## Data Collection Commands

```bash
# EasyQuotation - real-time stock quotes
python backend/data_collection/collectors/easyquotation.py

# Tushare - historical data (requires TUSHARE_TOKEN)
export TUSHARE_TOKEN="your_token_here"
python backend/data_collection/collectors/tushare.py

# Baostock - historical K-line data
python backend/data_collection/collectors/baostock.py
```
