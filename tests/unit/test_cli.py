"""
Tests for CLI module
"""

import pytest
import argparse
import json
import tempfile
import os
from unittest.mock import Mock, patch, MagicMock

from camle_edge.cli import create_backend, parse_kv_params, cmd_run, cmd_plan, main


class TestCreateBackend:
    """Test cases for create_backend function"""

    def test_create_backend_openai(self):
        """Test creating OpenAI backend"""
        with patch('camle_edge.cli.OpenAICompatBackend') as mock_class:
            mock_backend = Mock()
            mock_class.return_value = mock_backend

            result = create_backend("openai")

            mock_class.assert_called_once()
            assert result == mock_backend

    def test_create_backend_gemini(self):
        """Test creating Gemini backend"""
        with patch('camle_edge.cli.GeminiBackend') as mock_class:
            mock_backend = Mock()
            mock_class.return_value = mock_backend

            result = create_backend("gemini")

            mock_class.assert_called_once()
            assert result == mock_backend

    def test_create_backend_zhipu(self):
        """Test creating Zhipu backend"""
        with patch('camle_edge.cli.ZhipuBackend') as mock_class:
            mock_backend = Mock()
            mock_class.return_value = mock_backend

            result = create_backend("zhipu")

            mock_class.assert_called_once()
            assert result == mock_backend

    def test_create_backend_kimi(self):
        """Test creating Kimi backend"""
        with patch('camle_edge.cli.KimiBackend') as mock_class:
            mock_backend = Mock()
            mock_class.return_value = mock_backend

            result = create_backend("kimi")

            mock_class.assert_called_once()
            assert result == mock_backend

    def test_create_backend_null(self):
        """Test creating Null backend"""
        with patch('camle_edge.cli.NullBackend') as mock_class:
            mock_backend = Mock()
            mock_class.return_value = mock_backend

            result = create_backend("null")

            mock_class.assert_called_once()
            assert result == mock_backend

    def test_create_backend_unknown(self):
        """Test creating unknown backend defaults to Null"""
        with patch('camle_edge.cli.NullBackend') as mock_class:
            mock_backend = Mock()
            mock_class.return_value = mock_backend

            result = create_backend("unknown")

            mock_class.assert_called_once()
            assert result == mock_backend


class TestParseKVParams:
    """Test cases for parse_kv_params function"""

    def test_parse_kv_params_basic(self):
        """Test parsing basic key=value parameters"""
        params = ["model=gpt-4", "temperature=0.5", "max_tokens=100"]
        result = parse_kv_params(params)

        expected = {
            "model": "gpt-4",
            "temperature": 0.5,
            "max_tokens": 100
        }
        assert result == expected

    def test_parse_kv_params_json_values(self):
        """Test parsing JSON values"""
        params = ['array=["a", "b", "c"]', 'object={"key": "value"}', 'number=42']
        result = parse_kv_params(params)

        expected = {
            "array": ["a", "b", "c"],
            "object": {"key": "value"},
            "number": 42
        }
        assert result == expected

    def test_parse_kv_params_invalid_json_fallback(self):
        """Test fallback for invalid JSON"""
        params = ["invalid=[not json", "normal=value"]
        result = parse_kv_params(params)

        expected = {
            "invalid": "[not json",
            "normal": "value"
        }
        assert result == expected

    def test_parse_kv_params_no_equals(self):
        """Test handling parameters without equals sign"""
        params = ["invalid", "valid=key=value"]
        result = parse_kv_params(params)

        expected = {
            "valid": "key=value"
        }
        assert result == expected

    def test_parse_kv_params_empty(self):
        """Test parsing empty parameter list"""
        result = parse_kv_params([])
        assert result == {}

    def test_parse_kv_params_multiple_equals(self):
        """Test parameters with multiple equals signs"""
        params = ["text=a=b=c", "simple=value"]
        result = parse_kv_params(params)

        expected = {
            "text": "a=b=c",
            "simple": "value"
        }
        assert result == expected

    def test_parse_kv_params_special_characters(self):
        """Test parameters with special characters"""
        params = ["path=/home/user", "url=https://example.com?param=value"]
        result = parse_kv_params(params)

        expected = {
            "path": "/home/user",
            "url": "https://example.com?param=value"
        }
        assert result == expected


class TestCmdRun:
    """Test cases for cmd_run function"""

    @patch('camle_edge.cli.Workflow')
    @patch('camle_edge.cli.create_backend')
    def test_cmd_run_basic(self, mock_create_backend, mock_workflow_class):
        """Test basic run command"""
        # Setup mocks
        mock_backend = Mock()
        mock_create_backend.return_value = mock_backend

        mock_workflow = Mock()
        mock_workflow.run.return_value = Mock(
            run_id="test-run-id",
            artifacts={"output.txt": "/path/to/output.txt"}
        )
        mock_workflow_class.from_yaml.return_value = mock_workflow

        # Create mock args
        args = Mock()
        args.backend = "openai"
        args.file = "test.yaml"
        args.param = None
        args.input = None

        result = cmd_run(args)

        assert result == 0
        mock_create_backend.assert_called_once_with("openai")
        mock_workflow_class.from_yaml.assert_called_once_with("test.yaml", backend=mock_backend)
        mock_workflow.run.assert_called_once()

    @patch('camle_edge.cli.Workflow')
    @patch('camle_edge.cli.create_backend')
    def test_cmd_run_with_params(self, mock_create_backend, mock_workflow_class):
        """Test run command with parameters"""
        mock_backend = Mock()
        mock_create_backend.return_value = mock_backend

        mock_workflow = Mock()
        mock_workflow.run.return_value = Mock(run_id="test", artifacts={})
        mock_workflow_class.from_yaml.return_value = mock_workflow

        args = Mock()
        args.backend = "gemini"
        args.file = "test.yaml"
        args.param = ["temperature=0.8", "max_tokens=200"]
        args.input = None

        result = cmd_run(args)

        assert result == 0
        # Check that parameters were parsed and passed
        mock_workflow.run.assert_called_once()
        call_kwargs = mock_workflow.run.call_args[1]
        assert "params" in call_kwargs
        assert call_kwargs["params"]["temperature"] == 0.8
        assert call_kwargs["params"]["max_tokens"] == 200

    @patch('camle_edge.cli.Workflow')
    @patch('camle_edge.cli.create_backend')
    @patch('builtins.open')
    @patch('os.path.exists')
    def test_cmd_run_with_input_file(self, mock_exists, mock_open, mock_create_backend, mock_workflow_class):
        """Test run command with input file"""
        mock_exists.return_value = True
        mock_file = Mock()
        mock_file.read.return_value = "input text content"
        mock_open.return_value.__enter__.return_value = mock_file

        mock_backend = Mock()
        mock_create_backend.return_value = mock_backend

        mock_workflow = Mock()
        mock_workflow.run.return_value = Mock(run_id="test", artifacts={})
        mock_workflow_class.from_yaml.return_value = mock_workflow

        args = Mock()
        args.backend = "kimi"
        args.file = "test.yaml"
        args.param = None
        args.input = "input.txt"

        result = cmd_run(args)

        assert result == 0
        mock_exists.assert_called_once_with("input.txt")
        mock_open.assert_called_once_with("input.txt", "r", encoding="utf-8")

        # Check that input text was added to params
        call_kwargs = mock_workflow.run.call_args[1]
        assert call_kwargs["params"]["text"] == "input text content"

    @patch('camle_edge.cli.Workflow')
    @patch('camle_edge.cli.create_backend')
    @patch('os.path.exists')
    def test_cmd_run_input_file_not_exists(self, mock_exists, mock_create_backend, mock_workflow_class):
        """Test run command with non-existent input file"""
        mock_exists.return_value = False

        mock_backend = Mock()
        mock_create_backend.return_value = mock_backend

        mock_workflow = Mock()
        mock_workflow.run.return_value = Mock(run_id="test", artifacts={})
        mock_workflow_class.from_yaml.return_value = mock_workflow

        args = Mock()
        args.backend = "null"
        args.file = "test.yaml"
        args.param = None
        args.input = "nonexistent.txt"

        result = cmd_run(args)

        assert result == 0
        mock_exists.assert_called_once_with("nonexistent.txt")
        # Should not crash, just continue without input file
        call_kwargs = mock_workflow.run.call_args[1]
        assert "text" not in call_kwargs["params"]

    @patch('camle_edge.cli.Workflow')
    @patch('camle_edge.cli.create_backend')
    @patch('builtins.print')
    def test_cmd_run_output_format(self, mock_print, mock_create_backend, mock_workflow_class):
        """Test run command output format"""
        mock_backend = Mock()
        mock_create_backend.return_value = mock_backend

        mock_workflow = Mock()
        mock_workflow.run.return_value = Mock(
            run_id="test-run-123",
            artifacts={"output.txt": "/runs/test/output.txt", "summary.txt": "/runs/test/summary.txt"}
        )
        mock_workflow_class.from_yaml.return_value = mock_workflow

        args = Mock()
        args.backend = "zhipu"
        args.file = "test.yaml"
        args.param = None
        args.input = None

        result = cmd_run(args)

        assert result == 0
        # Check output format
        mock_print.assert_called_once()
        output_json = json.loads(mock_print.call_args[0][0])
        assert output_json["run_id"] == "test-run-123"
        assert "output.txt" in output_json["artifacts"]
        assert "summary.txt" in output_json["artifacts"]


class TestCmdPlan:
    """Test cases for cmd_plan function"""

    @patch('camle_edge.cli.Workflow')
    @patch('camle_edge.cli.create_backend')
    @patch('builtins.print')
    def test_cmd_plan_basic(self, mock_print, mock_create_backend, mock_workflow_class):
        """Test basic plan command"""
        mock_backend = Mock()
        mock_create_backend.return_value = mock_backend

        mock_node1 = Mock()
        mock_node1.name = "split"
        mock_node2 = Mock()
        mock_node2.name = "process"
        mock_node3 = Mock()
        mock_node3.name = "join"

        mock_workflow = Mock()
        mock_workflow.name = "test-workflow"
        mock_workflow.nodes = [mock_node1, mock_node2, mock_node3]
        mock_workflow_class.from_yaml.return_value = mock_workflow

        args = Mock()
        args.file = "test.yaml"
        args.backend = "openai"

        result = cmd_plan(args)

        assert result == 0
        mock_create_backend.assert_called_once_with("openai")
        mock_workflow_class.from_yaml.assert_called_once_with("test.yaml", backend=mock_backend)

        # Check output format
        mock_print.assert_called_once()
        output_json = json.loads(mock_print.call_args[0][0])
        assert output_json["workflow"] == "test-workflow"
        assert output_json["steps"] == ["split", "process", "join"]

    @patch('camle_edge.cli.Workflow')
    @patch('camle_edge.cli.create_backend')
    def test_cmd_plan_empty_workflow(self, mock_create_backend, mock_workflow_class):
        """Test plan command with empty workflow"""
        mock_backend = Mock()
        mock_create_backend.return_value = mock_backend

        mock_workflow = Mock()
        mock_workflow.name = "empty-workflow"
        mock_workflow.nodes = []
        mock_workflow_class.from_yaml.return_value = mock_workflow

        args = Mock()
        args.file = "empty.yaml"
        args.backend = "null"

        with patch('builtins.print') as mock_print:
            result = cmd_plan(args)

            assert result == 0
            output_json = json.loads(mock_print.call_args[0][0])
            assert output_json["workflow"] == "empty-workflow"
            assert output_json["steps"] == []


class TestMain:
    """Test cases for main function"""

    @patch('camle_edge.cli.cmd_run')
    def test_main_run_command(self, mock_cmd_run):
        """Test main function with run command"""
        mock_cmd_run.return_value = 0

        with patch('argparse.ArgumentParser.parse_args') as mock_parse:
            mock_args = Mock()
            mock_args.cmd = "run"
            mock_args.func = mock_cmd_run
            mock_parse.return_value = mock_args

            result = main()

            assert result == 0
            mock_cmd_run.assert_called_once_with(mock_args)

    @patch('camle_edge.cli.cmd_plan')
    def test_main_plan_command(self, mock_cmd_plan):
        """Test main function with plan command"""
        mock_cmd_plan.return_value = 0

        with patch('argparse.ArgumentParser.parse_args') as mock_parse:
            mock_args = Mock()
            mock_args.cmd = "plan"
            mock_args.func = mock_cmd_plan
            mock_parse.return_value = mock_args

            result = main()

            assert result == 0
            mock_cmd_plan.assert_called_once_with(mock_args)

    def test_main_command_fails(self):
        """Test main function when command fails"""
        with patch('argparse.ArgumentParser.parse_args') as mock_parse:
            mock_args = Mock()
            mock_args.cmd = "run"
            mock_args.func = Mock(return_value=1)  # Command fails
            mock_parse.return_value = mock_args

            result = main()

            assert result == 1

    def test_main_with_argv(self):
        """Test main function with custom argv"""
        with patch('argparse.ArgumentParser.parse_args') as mock_parse:
            mock_args = Mock()
            mock_args.cmd = "plan"
            mock_args.func = Mock(return_value=0)
            mock_parse.return_value = mock_args

            result = main(["plan", "test.yaml"])

            assert result == 0
            mock_parse.assert_called_once_with(["plan", "test.yaml"])

    def test_argument_parser_structure(self):
        """Test that argument parser is configured correctly"""
        # This tests the structure without actually parsing
        with patch('camle_edge.cli.cmd_run'), \
             patch('camle_edge.cli.cmd_plan'):

            # We can't easily test the full parser structure without
            # actually running it, but we can verify main() doesn't crash
            try:
                main([])
            except SystemExit:
                # Expected when no arguments provided
                pass

    @patch('camle_edge.cli.cmd_run')
    def test_main_exception_handling(self, mock_cmd_run):
        """Test main function exception handling"""
        mock_cmd_run.side_effect = Exception("Test error")

        with patch('argparse.ArgumentParser.parse_args') as mock_parse:
            mock_args = Mock()
            mock_args.cmd = "run"
            mock_args.func = mock_cmd_run
            mock_parse.return_value = mock_args

            with pytest.raises(Exception, match="Test error"):
                main()