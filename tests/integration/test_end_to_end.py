"""
End-to-end integration tests
"""

import pytest
import tempfile
import os
import json
import yaml
from unittest.mock import Mock, patch

from camle_edge.workflow import Workflow
from camle_edge.nodes import SplitTextNode, AgentNode, MapAgentNode, JoinNode
from camle_edge.agents import Agent
from camle_edge.backends.null import NullBackend
from camle_edge.runtime import RunStore


class TestWorkflowEndToEnd:
    """End-to-end tests for complete workflows"""

    def test_simple_text_processing_workflow(self, temp_dir):
        """Test a simple text processing workflow"""
        # Create mock agent
        mock_backend = Mock()
        mock_backend.chat.return_value = {
            "text": "Processed: Hello world",
            "usage": {"tokens": 10}
        }

        # Create workflow
        wf = Workflow("test_workflow", backend=mock_backend)
        wf.add(AgentNode("process", agent=Agent("test-model", backend=mock_backend)))

        # Run workflow
        result = wf.run(
            params={"text": "Hello world"},
            artifacts={"output.txt": "{result}"}
        )

        # Verify results
        assert result.run_id is not None
        assert "process" in result.outputs
        assert result.outputs["result"] == "Processed: Hello world"
        assert "output.txt" in result.artifacts
        assert os.path.exists(result.artifacts["output.txt"])

        # Verify artifact content
        with open(result.artifacts["output.txt"], "r") as f:
            content = f.read()
        assert content == "Processed: Hello world"

    def test_split_process_join_workflow(self, sample_text, temp_dir):
        """Test split -> process -> join workflow"""
        mock_backend = Mock()
        mock_backend.chat.side_effect = [
            {"text": "Processed chunk 1", "usage": {}},
            {"text": "Processed chunk 2", "usage": {}},
            {"text": "Processed chunk 3", "usage": {}}
        ]

        agent = Agent("test-model", backend=mock_backend)

        wf = Workflow("split_join_workflow", backend=mock_backend)
        wf.add(SplitTextNode("split", chunk_size=100, overlap=20))
        wf.add(MapAgentNode("process", agent=agent, item_template="Process: {item}"))
        wf.add(JoinNode("join", sep=" | "))

        result = wf.run(
            params={"text": sample_text},
            artifacts={"output.txt": "{result}", "metadata.json": '{"chunks": {split.count}}'}
        )

        # Verify workflow execution
        assert result.run_id is not None
        assert "split" in result.outputs
        assert "process" in result.outputs
        assert "join" in result.outputs
        assert result.outputs["split"]["count"] > 1
        assert result.outputs["process"]["count"] == result.outputs["split"]["count"]

        # Verify join result
        expected_result = "Processed chunk 1 | Processed chunk 2 | Processed chunk 3"
        assert result.outputs["result"] == expected_result

        # Verify artifacts
        assert "output.txt" in result.artifacts
        assert "metadata.json" in result.artifacts

        with open(result.artifacts["output.txt"], "r") as f:
            content = f.read()
        assert content == expected_result

        with open(result.artifacts["metadata.json"], "r") as f:
            metadata = json.load(f)
        assert metadata["chunks"] == result.outputs["split"]["count"]

    def test_workflow_from_yaml_complete(self, sample_workflow_yaml, temp_dir):
        """Test loading and running workflow from YAML"""
        # Create mock backend
        mock_backend = Mock()
        mock_backend.chat.side_effect = [
            {"text": "Split response 1", "usage": {}},
            {"text": "Split response 2", "usage": {}},
        ]

        # Create YAML file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(sample_workflow_yaml)
            yaml_path = f.name

        try:
            # Load and run workflow
            wf = Workflow.from_yaml(yaml_path, backend=mock_backend)
            result = wf.run(
                params={"text": "Test input for YAML workflow"},
                artifacts={"result.txt": "{result}"}
            )

            # Verify execution
            assert wf.name == "test_workflow"
            assert len(wf.nodes) == 3
            assert result.run_id is not None
            assert "result.txt" in result.artifacts

        finally:
            os.unlink(yaml_path)

    def test_workflow_error_handling(self, temp_dir):
        """Test workflow error handling"""
        mock_backend = Mock()
        mock_backend.chat.side_effect = RuntimeError("API error")

        wf = Workflow("error_workflow", backend=mock_backend)
        wf.add(AgentNode("error_node", agent=Agent("test-model", backend=mock_backend)))

        # Workflow should propagate the error
        with pytest.raises(RuntimeError, match="API error"):
            wf.run(params={"text": "test"})

    def test_complex_workflow_with_multiple_agents(self, temp_dir):
        """Test workflow with multiple different agents"""
        # Create two different mock backends
        mock_backend1 = Mock()
        mock_backend1.chat.return_value = {"text": "Agent 1 response", "usage": {}}

        mock_backend2 = Mock()
        mock_backend2.chat.return_value = {"text": "Agent 2 response", "usage": {}}

        agent1 = Agent("model1", system="You are agent 1", backend=mock_backend1)
        agent2 = Agent("model2", system="You are agent 2", backend=mock_backend2)

        wf = Workflow("multi_agent_workflow")
        wf.add(AgentNode("step1", agent=agent1, input_key="text"))
        wf.add(AgentNode("step2", agent=agent2, input_key="step1", template="Process: {input}"))

        result = wf.run(params={"text": "Input"})

        # Verify both agents were called
        mock_backend1.chat.assert_called_once()
        mock_backend2.chat.assert_called_once()

        assert result.outputs["step1"]["text"] == "Agent 1 response"
        assert result.outputs["step2"]["text"] == "Agent 2 response"
        assert result.outputs["result"] == "Agent 2 response"

    def test_workflow_with_large_input(self, temp_dir):
        """Test workflow with large input text"""
        # Generate large text
        large_text = "This is a test sentence. " * 1000

        mock_backend = Mock()
        mock_backend.chat.side_effect = [
            {"text": f"Processed chunk {i}", "usage": {}}
            for i in range(10)  # Assume it gets split into 10 chunks
        ]

        agent = Agent("test-model", backend=mock_backend)

        wf = Workflow("large_input_workflow")
        wf.add(SplitTextNode("split", chunk_size=500))
        wf.add(MapAgentNode("process", agent=agent))
        wf.add(JoinNode("join"))

        result = wf.run(params={"text": large_text})

        # Verify it processed correctly
        assert result.outputs["split"]["count"] > 1
        assert result.outputs["process"]["count"] == result.outputs["split"]["count"]
        assert result.outputs["result"] is not None

    def test_workflow_with_unicode_and_special_chars(self, temp_dir):
        """Test workflow with unicode and special characters"""
        unicode_text = "Hello 世界! 🌍 Testing special chars: àáâãäåæçèéêë"

        mock_backend = Mock()
        mock_backend.chat.return_value = {"text": f"Processed: {unicode_text}", "usage": {}}

        wf = Workflow("unicode_workflow", backend=mock_backend)
        wf.add(AgentNode("process", agent=Agent("test-model", backend=mock_backend)))

        result = wf.run(
            params={"text": unicode_text},
            artifacts={"unicode_output.txt": "{result}"}
        )

        # Verify unicode handling
        assert result.outputs["result"] == f"Processed: {unicode_text}"
        assert "unicode_output.txt" in result.artifacts

        with open(result.artifacts["unicode_output.txt"], "r", encoding="utf-8") as f:
            content = f.read()
        assert content == f"Processed: {unicode_text}"

    def test_run_persistence(self, temp_dir):
        """Test that run data is properly persisted"""
        # Use custom RunStore with temp directory
        run_store = RunStore(base_dir=temp_dir)

        mock_backend = Mock()
        mock_backend.chat.return_value = {"text": "Persisted response", "usage": {}}

        wf = Workflow("persistence_test", backend=mock_backend)
        wf.add(AgentNode("process", agent=Agent("test-model", backend=mock_backend)))

        with patch('camle_edge.workflow.RunStore', return_value=run_store):
            result = wf.run(
                params={"text": "test"},
                artifacts={"output.txt": "Content: {result}"}
            )

        # Verify run directory structure
        run_dir = os.path.join(temp_dir, result.run_id)
        assert os.path.exists(run_dir)

        # Check metadata
        meta_file = os.path.join(run_dir, "meta.json")
        assert os.path.exists(meta_file)
        with open(meta_file, "r") as f:
            meta = json.load(f)
        assert meta["workflow"] == "persistence_test"

        # Check artifacts
        artifacts_dir = os.path.join(run_dir, "artifacts")
        assert os.path.exists(artifacts_dir)
        assert os.path.exists(os.path.join(artifacts_dir, "output.txt"))

    def test_workflow_parameter_override(self, temp_dir):
        """Test workflow parameter override"""
        mock_backend = Mock()
        mock_backend.chat.return_value = {"text": "Response", "usage": {}}

        wf = Workflow("param_test")
        wf.add(SplitTextNode("split", chunk_size=100))

        # Test with custom chunk_size
        result = wf.run(params={"text": "A" * 200, "chunk_size": 50})

        # Should use custom chunk_size (50) instead of default (100)
        assert result.outputs["split"]["count"] == 4  # 200 / 50 = 4 chunks


class TestCLIIntegration:
    """Integration tests for CLI functionality"""

    def test_cli_run_command_integration(self, temp_dir):
        """Test CLI run command end-to-end"""
        # Create mock backend
        with patch('camle_edge.cli.create_backend') as mock_create_backend:
            mock_backend = Mock()
            mock_backend.chat.return_value = {"text": "CLI response", "usage": {}}
            mock_create_backend.return_value = mock_backend

            # Create workflow YAML
            workflow_content = {
                "name": "cli_test",
                "default_model": "test-model",
                "nodes": {
                    "process": {
                        "type": "agent",
                        "template": "CLI: {input}"
                    }
                },
                "pipeline": ["process"]
            }

            with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
                yaml.dump(workflow_content, f)
                workflow_path = f.name

            try:
                # Create input file
                input_text = "CLI input text"
                with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
                    f.write(input_text)
                    input_path = f.name

                try:
                    from camle_edge.cli import cmd_run
                    import argparse

                    args = argparse.Namespace()
                    args.backend = "null"
                    args.file = workflow_path
                    args.param = ["temperature=0.5"]
                    args.input = input_path

                    result = cmd_run(args)

                    assert result == 0

                finally:
                    os.unlink(input_path)

            finally:
                os.unlink(workflow_path)

    def test_cli_plan_command_integration(self, temp_dir):
        """Test CLI plan command end-to-end"""
        # Create workflow YAML
        workflow_content = {
            "name": "plan_test",
            "nodes": {
                "step1": {"type": "agent"},
                "step2": {"type": "agent"},
                "step3": {"type": "agent"}
            },
            "pipeline": ["step1", "step2", "step3"]
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(workflow_content, f)
            workflow_path = f.name

        try:
            with patch('camle_edge.cli.create_backend') as mock_create_backend:
                mock_create_backend.return_value = Mock()

                from camle_edge.cli import cmd_plan
                import argparse

                args = argparse.Namespace()
                args.backend = "null"
                args.file = workflow_path

                with patch('builtins.print') as mock_print:
                    result = cmd_plan(args)

                    assert result == 0
                    mock_print.assert_called_once()

                    # Check printed output
                    output_json = json.loads(mock_print.call_args[0][0])
                    assert output_json["workflow"] == "plan_test"
                    assert output_json["steps"] == ["step1", "step2", "step3"]

        finally:
            os.unlink(workflow_path)


class TestBackendIntegration:
    """Integration tests for backend compatibility"""

    def test_null_backend_integration(self):
        """Test NullBackend integration with full workflow"""
        backend = NullBackend()
        agent = Agent("test-model", backend=backend)

        wf = Workflow("null_test", backend=backend)
        wf.add(AgentNode("test", agent=agent))

        result = wf.run(params={"text": "test input"})

        assert result.run_id is not None
        assert "test" in result.outputs
        assert "Mock response" in result.outputs["test"]["text"]

    @patch('camle_edge.backends.openai_compat.request.urlopen')
    @patch('camle_edge.backends.openai_compat.request.Request')
    def test_openai_compat_backend_integration(self, mock_request, mock_urlopen):
        """Test OpenAICompatBackend integration with full workflow"""
        # Mock HTTP response
        mock_response = Mock()
        mock_response.read.return_value = json.dumps({
            "choices": [{"message": {"content": "OpenAI response"}}],
            "usage": {"total_tokens": 10}
        }).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        from camle_edge.backends.openai_compat import OpenAICompatBackend

        backend = OpenAICompatBackend(api_key="test-key")
        agent = Agent("gpt-4", backend=backend)

        wf = Workflow("openai_test", backend=backend)
        wf.add(AgentNode("test", agent=agent))

        result = wf.run(params={"text": "test input"})

        assert result.run_id is not None
        assert result.outputs["test"]["text"] == "OpenAI response"
        assert result.outputs["test"]["usage"]["total_tokens"] == 10