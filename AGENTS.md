# AGENTS.md

Guidelines for agentic coding agents working in this stock quotation and quantitative trading backtest repository.

## Build/Lint/Test Commands

### Essential Commands

- **Run all tests**: `pytest` or `nox -s tests`
- **Run single test**: `pytest tests/test_strategies/test_td_sequential.py::test_function_name -v`
- **Run specific test file**: `pytest tests/test_strategies/test_rsi_expert.py -v`
- **Run linting**: `flake8 --config .flake8` or `nox -s lint`
- **Run type checking**: `mypy --no-strict-optional --ignore-missing-imports`
- **Format code**: `black .`
- **Reorder imports**: `reorder-python-imports --py3-plus .`
- **Run all checks**: `tox` or `pre-commit run --all-files`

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

- Docstrings encouraged but not strictly required
- Comments in Chinese acceptable
- Use TODO/FIXME/XXX tags sparingly

## Project Structure

```
stocks_quotation_quant_backtest/
├── src/                      # Source code
│   ├── data_collection/      # Data fetching scripts
│   ├── strategies/           # Quantitative strategies
│   │   ├── td_sequential_strategy.py      # TD Sequential
│   │   ├── rsi_expert_strategy.py         # RSI Expert
│   │   └── magic_five_lines_strategy.py   # Five Lines
│   └── visualization/        # Visualization tools
├── tests/                    # Test files
│   └── test_strategies/      # Strategy tests
├── config/                   # Configuration files
├── data/                     # Data storage (ignored)
└── docs/                     # Documentation
```

## Key Technologies

- **Database**: MongoDB (primary), MySQL (deprecated)
- **Dependencies**: pandas, pymongo, pyecharts, easyquotation, tushare
- **Python**: 3.6, 3.7, 3.8, 3.10, 3.11, 3.12, 3.13

## Testing Guidelines

- Use `pytest` for testing
- Mock external APIs in unit tests
- Test naming: `test_*.py` files with `test_*` functions
- Test location: `tests/test_strategies/`
- Run with coverage: `pytest --cov=src`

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
