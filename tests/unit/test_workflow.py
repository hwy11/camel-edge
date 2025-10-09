"""
Tests for workflow module
"""

import pytest
import tempfile
import os
from unittest.mock import Mock, patch, MagicMock

from camle_edge.workflow import Workflow, WorkflowResult
from camle_edge.nodes import SplitTextNode, AgentNode, MapAgentNode, JoinNode
from camle_edge.agents import Agent
from camle_edge.backends.null import NullBackend


class TestWorkflow:
    """Test cases for Workflow class"""

    def test_workflow_init(self):
        """Test workflow initialization"""
        wf = Workflow("test_workflow")
        assert wf.name == "test_workflow"
        assert isinstance(wf.backend, NullBackend)
        assert wf.nodes == []

    def test_workflow_init_with_backend(self):
        """Test workflow initialization with custom backend"""
        backend = Mock()
        wf = Workflow("test_workflow", backend=backend)
        assert wf.backend == backend

    def test_add_node(self):
        """Test adding nodes to workflow"""
        wf = Workflow("test")
        node = SplitTextNode("split")

        result = wf.add(node)
        assert result is wf  # Should return self for chaining
        assert len(wf.nodes) == 1
        assert wf.nodes[0] == node

    def test_add_multiple_nodes(self):
        """Test adding multiple nodes"""
        wf = Workflow("test")
        split = SplitTextNode("split")
        join = JoinNode("join")

        wf.add(split).add(join)
        assert len(wf.nodes) == 2
        assert wf.nodes[0] == split
        assert wf.nodes[1] == join

    def test_run_simple_workflow(self, sample_text):
        """Test running a simple workflow"""
        # Create mock agent
        mock_agent = Mock()
        mock_agent.call.return_value = {"text": "Processed text", "usage": {}}

        wf = Workflow("test")
        wf.add(SplitTextNode("split", chunk_size=100))
        wf.add(AgentNode("process", agent=mock_agent, input_key="split"))

        result = wf.run(params={"text": sample_text})

        assert isinstance(result, WorkflowResult)
        assert result.run_id is not None
        assert "split" in result.outputs
        assert "process" in result.outputs
        assert result.outputs["split"]["count"] > 0

    def test_run_with_artifacts(self, temp_dir):
        """Test running workflow with artifact generation"""
        mock_agent = Mock()
        mock_agent.call.return_value = {"text": "Final result", "usage": {}}

        wf = Workflow("test")
        wf.add(AgentNode("process", agent=mock_agent))

        result = wf.run(
            params={"text": "input"},
            artifacts={"output.txt": "{result}", "summary.txt": "Summary: {process.text}"}
        )

        assert isinstance(result, WorkflowResult)
        assert "output.txt" in result.artifacts
        assert "summary.txt" in result.artifacts
        assert os.path.exists(result.artifacts["output.txt"])

    def test_run_with_params(self):
        """Test running workflow with custom parameters"""
        mock_agent = Mock()
        mock_agent.call.return_value = {"text": "Result", "usage": {}}

        wf = Workflow("test")
        wf.add(SplitTextNode("split", chunk_size=50))

        result = wf.run(params={"text": "short text", "chunk_size": 10})

        # The chunk_size parameter should be used by SplitTextNode
        assert "split" in result.outputs

    def test_result_extraction(self):
        """Test extraction of result from last node"""
        mock_agent = Mock()
        mock_agent.call.return_value = {"text": "Final answer", "usage": {}}

        wf = Workflow("test")
        wf.add(AgentNode("final", agent=mock_agent))

        result = wf.run(params={"text": "input"})

        assert "result" in result.outputs
        assert result.outputs["result"] == "Final answer"

    def test_empty_workflow(self):
        """Test running empty workflow"""
        wf = Workflow("empty")
        result = wf.run()

        assert isinstance(result, WorkflowResult)
        assert result.outputs == {}
        assert result.artifacts == {}

    def test_workflow_with_context_interpolation(self, temp_dir):
        """Test context interpolation in artifacts"""
        mock_agent = Mock()
        mock_agent.call.return_value = {"text": "Hello World", "usage": {}}

        wf = Workflow("test")
        wf.add(AgentNode("greeting", agent=mock_agent))

        result = wf.run(
            params={"name": "Alice"},
            artifacts={"greeting.txt": "Hello {name}! {greeting.text}"}
        )

        with open(result.artifacts["greeting.txt"], "r") as f:
            content = f.read()
        assert "Hello Alice!" in content
        assert "Hello World" in content

    def test_artifact_invalid_template(self, temp_dir):
        """Test artifact generation with invalid template"""
        mock_agent = Mock()
        mock_agent.call.return_value = {"text": "Result", "usage": {}}

        wf = Workflow("test")
        wf.add(AgentNode("process", agent=mock_agent))

        # Invalid template should not crash
        result = wf.run(
            params={"text": "input"},
            artifacts={"output.txt": "Invalid {missing_var}"}
        )

        assert "output.txt" in result.artifacts
        with open(result.artifacts["output.txt"], "r") as f:
            content = f.read()
        # Should fallback to literal template
        assert "Invalid {missing_var}" in content


class TestWorkflowYAML:
    """Test cases for YAML workflow loading"""

    def test_from_yaml_basic(self, sample_workflow_yaml, mock_backend):
        """Test loading basic workflow from YAML"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(sample_workflow_yaml)
            f.flush()

            try:
                wf = Workflow.from_yaml(f.name, backend=mock_backend)

                assert wf.name == "test_workflow"
                assert len(wf.nodes) == 3
                assert wf.nodes[0].name == "split"
                assert wf.nodes[1].name == "process"
                assert wf.nodes[2].name == "join"

            finally:
                os.unlink(f.name)

    def test_from_yaml_missing_yaml(self):
        """Test error when PyYAML is not available"""
        with patch('camle_edge.workflow.yaml', None):
            with pytest.raises(RuntimeError, match="PyYAML is required"):
                Workflow.from_yaml("test.yaml")

    def test_from_yaml_invalid_file(self):
        """Test loading from non-existent file"""
        with pytest.raises(FileNotFoundError):
            Workflow.from_yaml("non_existent.yaml")

    def test_from_yaml_invalid_yaml(self, temp_dir):
        """Test loading invalid YAML"""
        invalid_yaml = "invalid: yaml: content: ["

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(invalid_yaml)
            f.flush()

            try:
                with pytest.raises(Exception):  # Should raise YAML parsing error
                    Workflow.from_yaml(f.name)
            finally:
                os.unlink(f.name)

    def test_from_yaml_split_node(self, mock_backend):
        """Test YAML loading of split node"""
        yaml_content = """
name: test
nodes:
  split:
    type: split
    input_key: content
    chunk_size: 500
    overlap: 50
pipeline: [split]
        """.strip()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            f.flush()

            try:
                wf = Workflow.from_yaml(f.name, backend=mock_backend)
                split_node = wf.nodes[0]

                assert isinstance(split_node, SplitTextNode)
                assert split_node.input_key == "content"
                assert split_node.chunk_size == 500
                assert split_node.overlap == 50

            finally:
                os.unlink(f.name)

    def test_from_yaml_agent_node(self, mock_backend):
        """Test YAML loading of agent node"""
        yaml_content = """
name: test
default_model: gpt-4
system: "You are helpful"
nodes:
  process:
    type: agent
    input_key: text
    template: "Process: {input}"
    model: gpt-3.5-turbo
pipeline: [process]
        """.strip()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            f.flush()

            try:
                wf = Workflow.from_yaml(f.name, backend=mock_backend)
                agent_node = wf.nodes[0]

                assert isinstance(agent_node, AgentNode)
                assert agent_node.input_key == "text"
                assert agent_node.template == "Process: {input}"
                assert agent_node.agent.model == "gpt-3.5-turbo"
                assert agent_node.agent.system == "You are helpful"

            finally:
                os.unlink(f.name)

    def test_from_yaml_map_agent_node(self, mock_backend):
        """Test YAML loading of map agent node"""
        yaml_content = """
name: test
nodes:
  process:
    type: map_agent
    list_key: items
    item_template: "Item: {item}"
pipeline: [process]
        """.strip()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            f.flush()

            try:
                wf = Workflow.from_yaml(f.name, backend=mock_backend)
                map_node = wf.nodes[0]

                assert isinstance(map_node, MapAgentNode)
                assert map_node.list_key == "items"
                assert map_node.item_template == "Item: {item}"

            finally:
                os.unlink(f.name)

    def test_from_yaml_join_node(self, mock_backend):
        """Test YAML loading of join node"""
        yaml_content = """
name: test
nodes:
  join:
    type: join
    list_key: results
    sep: " | "
pipeline: [join]
        """.strip()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            f.flush()

            try:
                wf = Workflow.from_yaml(f.name, backend=mock_backend)
                join_node = wf.nodes[0]

                assert isinstance(join_node, JoinNode)
                assert join_node.list_key == "results"
                assert join_node.sep == " | "

            finally:
                os.unlink(f.name)

    def test_from_yaml_agent_caching(self, mock_backend):
        """Test that agents with same config are cached"""
        yaml_content = """
name: test
default_model: gpt-4
system: "Same system"
nodes:
  agent1:
    type: agent
  agent2:
    type: agent
  agent3:
    type: agent
    model: different-model
pipeline: [agent1, agent2, agent3]
        """.strip()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            f.flush()

            try:
                wf = Workflow.from_yaml(f.name, backend=mock_backend)

                # agent1 and agent2 should share the same agent instance
                assert wf.nodes[0].agent is wf.nodes[1].agent
                # agent3 should have a different agent instance
                assert wf.nodes[2].agent is not wf.nodes[0].agent

            finally:
                os.unlink(f.name)

    def test_from_yaml_unsupported_node_type(self, mock_backend):
        """Test error on unsupported node type"""
        yaml_content = """
name: test
nodes:
  invalid:
    type: unsupported_type
pipeline: [invalid]
        """.strip()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            f.flush()

            try:
                with pytest.raises(ValueError, match="Unsupported node type"):
                    Workflow.from_yaml(f.name, backend=mock_backend)
            finally:
                os.unlink(f.name)

    def test_from_yaml_default_pipeline(self, mock_backend):
        """Test using nodes order as default pipeline"""
        yaml_content = """
name: test
nodes:
  first:
    type: agent
  second:
    type: agent
  third:
    type: agent
        """.strip()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            f.flush()

            try:
                wf = Workflow.from_yaml(f.name, backend=mock_backend)

                assert len(wf.nodes) == 3
                assert wf.nodes[0].name == "first"
                assert wf.nodes[1].name == "second"
                assert wf.nodes[2].name == "third"

            finally:
                os.unlink(f.name)