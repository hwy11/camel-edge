# Tests Directory

This directory contains the test suite for the camel-edge project.

## Test Structure

```
tests/
├── unit/                   # Unit tests
│   ├── test_workflow.py    # Workflow engine tests
│   ├── test_nodes.py       # Node system tests
│   ├── test_agents.py      # Agent module tests
│   ├── test_backends.py    # Backend adapter tests
│   ├── test_other_backends.py # Optional backend tests
│   ├── test_cli.py         # CLI module tests
│   └── test_runtime.py     # Runtime module tests
├── integration/            # Integration tests
│   ├── test_end_to_end.py  # End-to-end workflow tests
│   └── test_performance_edge_cases.py # Performance and edge cases
├── helpers/                # Test helpers and utilities
├── conftest.py             # Pytest configuration and fixtures
└── README.md               # This file
```

## Running Tests

### Quick Start

```bash
# Run all tests
python3 -m pytest

# Run with our test runner script
./run_tests.py

# Run only unit tests
./run_tests.py --unit

# Run only integration tests
./run_tests.py --integration
```

### Advanced Options

```bash
# Run with coverage
./run_tests.py --coverage

# Run with coverage and HTML report
./run_tests.py --coverage --report

# Run in parallel (faster)
./run_tests.py --parallel 4

# Skip slow tests
./run_tests.py --quick

# Verbose output
./run_tests.py --verbose
```

### Using pytest directly

```bash
# Run all tests with coverage
pytest --cov=camle_edge --cov-report=html

# Run specific test file
pytest tests/unit/test_workflow.py

# Run specific test class
pytest tests/unit/test_workflow.py::TestWorkflow

# Run specific test method
pytest tests/unit/test_workflow.py::TestWorkflow::test_workflow_init

# Run with markers
pytest -m unit
pytest -m integration
pytest -m "not slow"
```

## Test Categories

### Unit Tests (`tests/unit/`)
- Test individual modules and functions in isolation
- Use mocks to avoid external dependencies
- Fast execution
- High coverage of core functionality

### Integration Tests (`tests/integration/`)
- Test multiple components working together
- End-to-end workflow testing
- Performance and edge case testing
- Real-world scenario validation

## Test Fixtures

Common test fixtures are defined in `conftest.py`:

- `mock_backend` - Mock LLM backend for testing
- `sample_agent` - Sample agent with mock backend
- `sample_text` - Sample text for testing text processing
- `temp_dir` - Temporary directory for file operations
- `sample_workflow_yaml` - Sample YAML workflow definition

## Writing New Tests

1. **Unit Tests**: Add to `tests/unit/test_<module>.py`
2. **Integration Tests**: Add to `tests/integration/`
3. **Fixtures**: Add to `conftest.py` if reusable

### Example Unit Test

```python
def test_my_function():
    """Test my function with basic input"""
    result = my_function("input")
    assert result == "expected_output"

def test_my_function_with_mock(mock_backend):
    """Test my function with mocked dependencies"""
    mock_backend.return_value = "mocked"
    result = my_function("input")
    assert result == "mocked"
```

### Example Integration Test

```python
def test_complete_workflow(temp_dir):
    """Test a complete workflow end-to-end"""
    wf = Workflow("test")
    # ... setup workflow ...

    result = wf.run(params={"text": "test"})

    assert result.run_id is not None
    assert "output.txt" in result.artifacts
```

## Coverage

The project aims for high test coverage. To check coverage:

```bash
# Generate coverage report
pytest --cov=camle_edge --cov-report=html

# View in browser
open htmlcov/index.html
```

## Continuous Integration

Tests are configured to run in CI/CD environments:

- GitHub Actions (`.github/workflows/test.yml`)
- All tests must pass before merging
- Coverage thresholds are enforced

## Debugging Tests

```bash
# Run with pdb debugger
pytest --pdb

# Stop on first failure
pytest -x

# Show local variables on failure
pytest -l

# Run only failed tests from last run
pytest --lf
```

## Performance Testing

Some tests are marked as `slow` and can be skipped:

```bash
# Skip slow tests
pytest -m "not slow"

# Run only slow tests
pytest -m slow
```

## Network Tests

Tests that require network access are marked with `network` marker:

```bash
# Skip network tests
pytest -m "not network"

# Run only network tests (requires API keys)
pytest -m network
```

## Troubleshooting

### Import Errors
Ensure you're running from the project root:
```bash
cd /path/to/camel-edge
pytest
```

### Missing Dependencies
Install test dependencies:
```bash
pip install -e ".[test]"
```

### Permission Issues
Make sure test runner is executable:
```bash
chmod +x run_tests.py
```

### Environment Variables
Some tests may require environment variables. See `.env.example` for reference.