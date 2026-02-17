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

### Tox Environments

- `tox -e py38`: Python 3.8 tests
- `tox -e py311`: Python 3.11 tests
- `tox -e py312`: Python 3.12 tests
- `tox -e py313`: Python 3.13 tests
- `tox -e lint`: Run linting only
- `tox -e docs`: Build documentation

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

- Docstrings encouraged but not strictly required (min-length: -1)
- Comments in Chinese acceptable (README uses Chinese)
- Use TODO/FIXME/XXX tags sparingly

## Project Structure

```
stocks_quotation_quant_backtest/
├── backend/                     # Backend source code
│   ├── data_collection/      # Data fetching scripts
│   │   ├── collectors/       # Data source collectors
│   │   └── processors/       # Data processors
│   ├── strategies/           # Quantitative strategies
│   │   ├── __init__.py       # Strategy module exports
│   │   ├── td_sequential_strategy.py      # 神奇九转策略 (TD Sequential)
│   │   ├── td_backtester.py               # 九转策略回测
│   │   ├── td_strategy_examples.py        # 九转策略示例
│   │   ├── td_visualization.py            # 九转策略可视化
│   │   ├── rsi_expert_strategy.py         # RSI专家系统
│   │   ├── rsi_backtester.py              # RSI回测框架
│   │   ├── rsi_examples.py                # RSI使用示例
│   │   ├── rsi_visualization.py           # RSI可视化
│   │   ├── magic_five_lines_strategy.py   # 神奇五线谱
│   │   ├── magic_five_lines_backtester.py # 五线谱回测
│   │   ├── magic_five_lines_examples.py   # 五线谱示例
│   │   └── magic_five_lines_visualization.py # 五线谱可视化
│   └── visualization/        # Visualization tools
├── frontend/                   # Frontend (TODO: to be developed)
├── tests/                    # Test files
│   └── test_strategies/      # Strategy tests
│       ├── test_td_sequential.py
│       ├── test_rsi_expert.py
│       └── test_magic_five_lines.py
├── config/                   # Configuration files
├── data/                     # Data storage (ignored)
└── docs/                     # Documentation
```

## Implemented Strategies

### 1. 神奇九转 (TD Sequential)

- **文件**: `td_sequential_strategy.py`
- **原理**: 汤姆·迪马克 TD 序列，连续 9 天价格比较
- **信号**: 买入结构（9 天低于 4 天前），卖出结构（9 天高于 4 天前）
- **用法**: `from strategies import TDSequentialStrategy`

### 2. RSI 专家系统

- **文件**: `rsi_expert_strategy.py`
- **原理**: 多周期 RSI 分析（6/12/24 日）
- **信号**:
  - 超买超卖（RSI > 70 或<30）
  - 金叉死叉（短周期 RSI 交叉）
  - 背离检测（价格与 RSI 背离）
- **用法**: `from strategies import RSIExpertStrategy`

### 3. 神奇五线谱

- **文件**: `magic_five_lines_strategy.py`
- **原理**: 五条移动平均线（MA5/10/20/30/60）
- **信号**:
  - 多头排列（5>10>20>30>60）
  - 空头排列（5<10<20<30<60）
  - 金叉死叉（MA5 交叉 MA10/MA20 等）
  - 价格突破/跌破所有均线
- **用法**: `from strategies import MagicFiveLinesStrategy`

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

## Development Setup

```bash
pip install -r requirements.txt
pre-commit install
pip install nox tox
```
