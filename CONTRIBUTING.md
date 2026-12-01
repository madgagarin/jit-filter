# Contributing to JIT-Filter

Contributions, bug reports, and feature requests are welcome!

## Local Development Setup

```bash
git clone https://github.com/madgagarin/jit-filter.git
cd jit-filter
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Running Checks

Before opening a pull request, please make sure all checks pass:

```bash
ruff check jit_filter tests benchmarks
ruff format --check jit_filter tests benchmarks
mypy jit_filter
pytest -q
```

To run optional ecosystem benchmarks (`jmespath`, `glom`, `magic-filter`):

```bash
pip install -e ".[bench]"
python benchmarks/vs_native_python.py
python benchmarks/vs_ecosystem.py
```

## License

By contributing to JIT-Filter, you agree that your contributions will be licensed under the [Mozilla Public License 2.0 (MPL 2.0)](https://github.com/madgagarin/jit-filter/blob/main/LICENSE).
