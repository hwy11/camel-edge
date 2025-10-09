"""
pytest configuration and fixtures
"""

import os
import sys
import tempfile
import shutil
from unittest.mock import Mock, MagicMock

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import pytest
from camle_edge.backends.null import NullBackend
from camle_edge.agents import Agent


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests"""
    temp_path = tempfile.mkdtemp()
    yield temp_path
    shutil.rmtree(temp_path)


@pytest.fixture
def mock_backend():
    """Create a mock backend that returns predictable responses"""
    backend = Mock(spec=NullBackend)
    backend.chat.return_value = {
        "text": "Mock response",
        "usage": {"prompt_tokens": 10, "completion_tokens": 5},
        "raw": {"mock": True}
    }
    return backend


@pytest.fixture
def sample_agent(mock_backend):
    """Create a sample agent with mock backend"""
    return Agent(
        model="test-model",
        system="You are a test assistant",
        backend=mock_backend,
        temperature=0.1,
        max_tokens=100
    )


@pytest.fixture
def sample_text():
    """Sample text for testing"""
    return """
    这是一个测试文档。它包含了多个段落，用于测试文本分割功能。

    第一段介绍了测试的目的。我们需要确保文本分割算法能够正确处理中文内容。

    第二段包含了更多的测试内容。我们需要验证分割后的文本块大小是否正确，以及重叠部分是否符合预期。

    第三段是最后的内容。通过这个测试用例，我们可以验证整个文本处理流程的正确性。
    """.strip()


@pytest.fixture
def sample_workflow_yaml():
    """Sample workflow YAML content"""
    return """
name: test_workflow
default_model: test-model
system: "You are a helpful assistant"

nodes:
  split:
    type: split
    input_key: text
    chunk_size: 100
    overlap: 20

  process:
    type: map_agent
    list_key: split
    item_template: "Process: {item}"

  join:
    type: join
    list_key: process
    sep: "\\n\\n"

pipeline: [split, process, join]
    """.strip()