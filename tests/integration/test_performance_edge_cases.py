"""
Performance and edge case integration tests
"""

import pytest
import time
import tempfile
import os
from unittest.mock import Mock

from camle_edge.workflow import Workflow
from camle_edge.nodes import SplitTextNode, MapAgentNode, JoinNode
from camle_edge.agents import Agent
from camle_edge.backends.null import NullBackend


class TestPerformanceCases:
    """Performance-related tests"""

    def test_large_text_splitting_performance(self):
        """Test performance with large text splitting"""
        # Create very large text (100KB)
        large_text = "This is a test sentence with multiple words. " * 2000

        wf = Workflow("performance_test")
        wf.add(SplitTextNode("split", chunk_size=1000, overlap=100))

        start_time = time.time()
        result = wf.run(params={"text": large_text})
        end_time = time.time()

        # Should complete within reasonable time (less than 1 second)
        assert end_time - start_time < 1.0
        assert result.outputs["split"]["count"] > 10

    def test_many_small_chunks_performance(self):
        """Test performance with many small chunks"""
        # Create text that will be split into many chunks
        text = ". ".join([f"Sentence {i}" for i in range(1000)])

        wf = Workflow("many_chunks_test")
        wf.add(SplitTextNode("split", chunk_size=50, overlap=5))

        start_time = time.time()
        result = wf.run(params={"text": text})
        end_time = time.time()

        # Should handle many chunks efficiently
        assert end_time - start_time < 2.0
        assert result.outputs["split"]["count"] > 100

    def test_deep_context_passing(self):
        """Test performance with deep context passing"""
        mock_backend = Mock()
        mock_backend.chat.return_value = {"text": "Response", "usage": {}}

        agent = Agent("test-model", backend=mock_backend)

        wf = Workflow("deep_context")

        # Create many nodes that pass context
        prev_output = "input"
        for i in range(20):
            node_name = f"step_{i}"
            wf.add(MapAgentNode(node_name, agent=agent,
                              list_key=prev_output if i == 0 else f"step_{i-1}",
                              item_template=f"Step {i}: {{item}}"))
            prev_output = node_name

        start_time = time.time()
        result = wf.run(params={"input": ["test"]})
        end_time = time.time()

        # Should complete within reasonable time
        assert end_time - start_time < 1.0
        assert len(result.outputs) == 20

    def test_memory_usage_large_workflow(self):
        """Test memory usage with large workflow definitions"""
        import psutil
        import os

        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss

        # Create workflow with many nodes
        wf = Workflow("large_workflow")
        mock_backend = Mock()
        mock_backend.chat.return_value = {"text": "Response", "usage": {}}
        agent = Agent("test-model", backend=mock_backend)

        for i in range(100):
            wf.add(MapAgentNode(f"node_{i}", agent=agent, list_key="input"))

        # Check memory usage didn't grow excessively
        current_memory = process.memory_info().rss
        memory_growth = current_memory - initial_memory

        # Should use less than 50MB additional memory
        assert memory_growth < 50 * 1024 * 1024


class TestEdgeCases:
    """Edge case tests"""

    def test_empty_workflow(self):
        """Test empty workflow"""
        wf = Workflow("empty")
        result = wf.run()

        assert result.run_id is not None
        assert result.outputs == {}
        assert result.artifacts == {}

    def test_single_character_input(self):
        """Test workflow with single character input"""
        mock_backend = Mock()
        mock_backend.chat.return_value = {"text": "Single char response", "usage": {}}

        wf = Workflow("single_char", backend=mock_backend)
        wf.add(MapAgentNode("process", agent=Agent("test", backend=mock_backend)))

        result = wf.run(params={"input": ["a"]})

        assert result.outputs["process"]["items"] == ["Single char response"]
        assert result.outputs["process"]["count"] == 1

    def test_very_long_single_word(self):
        """Test text splitting with very long single word"""
        # Create a very long word without spaces
        long_word = "a" * 10000

        wf = Workflow("long_word")
        wf.add(SplitTextNode("split", chunk_size=1000))

        result = wf.run(params={"text": long_word})

        # Should handle long words gracefully
        assert result.outputs["split"]["count"] >= 1
        total_length = sum(len(chunk) for chunk in result.outputs["split"]["chunks"])
        assert total_length >= len(long_word)

    def test_text_with_only_whitespace(self):
        """Test workflow with text that only contains whitespace"""
        whitespace_text = "   \n\t   \n   \t\n   "

        wf = Workflow("whitespace")
        wf.add(SplitTextNode("split"))

        # Should handle whitespace gracefully
        result = wf.run(params={"text": whitespace_text})
        assert result.outputs["split"]["count"] >= 1

    def test_mixed_newline_formats(self):
        """Test text with different newline formats"""
        mixed_newlines = "Line1\r\nLine2\nLine3\rLine4\n\nLine5\r\rLine6"

        wf = Workflow("mixed_newlines")
        wf.add(SplitTextNode("split", chunk_size=50))

        result = wf.run(params={"text": mixed_newlines})

        # Should handle different newline formats
        assert result.outputs["split"]["count"] >= 1
        assert all(isinstance(chunk, str) for chunk in result.outputs["split"]["chunks"])

    def test_unicode_edge_cases(self):
        """Test various unicode edge cases"""
        unicode_text = (
            "🔥🔥🔥 Fire emojis\n"
            "😀😁😂🤣😃😄😅 Many emojis\n"
            "亚洲文字测试\n"
            "العربية النص\n"
            "Текст на русском\n"
            "Mix of 正常 text and 🌍 symbols"
        )

        mock_backend = Mock()
        mock_backend.chat.return_value = {"text": "Unicode response", "usage": {}}

        wf = Workflow("unicode_edge", backend=mock_backend)
        wf.add(SplitTextNode("split", chunk_size=100))
        wf.add(MapAgentNode("process", agent=Agent("test", backend=mock_backend)))

        result = wf.run(params={"text": unicode_text})

        # Should handle unicode without errors
        assert result.outputs["split"]["count"] >= 1
        assert result.outputs["process"]["count"] == result.outputs["split"]["count"]

    def test_special_characters_in_templates(self):
        """Test templates with special characters"""
        mock_backend = Mock()
        mock_backend.chat.return_value = {"text": "Special response", "usage": {}}

        special_template = "Process {{item}} with {braces} and $symbols and %percent%"

        wf = Workflow("special_template", backend=mock_backend)
        wf.add(MapAgentNode("process",
                          agent=Agent("test", backend=mock_backend),
                          item_template=special_template))

        result = wf.run(params={"input": ["test"]})

        # Should handle special characters in templates
        assert result.outputs["process"]["items"] == ["Special response"]

    def test_nested_template_interpolation(self):
        """Test nested template interpolation"""
        mock_backend = Mock()
        mock_backend.chat.return_value = {"text": "Nested response", "usage": {}}

        wf = Workflow("nested_template", backend=mock_backend)
        wf.add(MapAgentNode("process",
                          agent=Agent("test", backend=mock_backend),
                          item_template="Process: {item}"))

        result = wf.run(
            params={"input": ["test"]},
            artifacts={"output.txt": "Final: {process.items[0]}"}
        )

        # Should handle nested interpolation
        assert "output.txt" in result.artifacts

    def test_extreme_parameter_values(self):
        """Test workflow with extreme parameter values"""
        mock_backend = Mock()
        mock_backend.chat.return_value = {"text": "Extreme response", "usage": {}}

        wf = Workflow("extreme_params", backend=mock_backend)
        wf.add(SplitTextNode("split"))

        extreme_params = {
            "text": "test",
            "chunk_size": 1,  # Very small chunks
            "overlap": 100,   # Larger than chunk size
        }

        result = wf.run(params=extreme_params)

        # Should handle extreme parameter values gracefully
        assert result.outputs["split"]["count"] >= 1

    def test_zero_and_negative_values(self):
        """Test workflow with zero and negative values"""
        mock_backend = Mock()
        mock_backend.chat.return_value = {"text": "Zero/negative response", "usage": {}}

        wf = Workflow("zero_negative", backend=mock_backend)
        wf.add(SplitTextNode("split", chunk_size=0, overlap=-10))

        result = wf.run(params={"text": "test"})

        # Should handle zero/negative values
        assert result.outputs["split"]["count"] >= 1

    def test_concurrent_execution_simulation(self):
        """Test workflow that simulates concurrent execution"""
        mock_backend = Mock()
        responses = [f"Response {i}" for i in range(50)]
        mock_backend.chat.side_effect = [{"text": r, "usage": {}} for r in responses]

        agent = Agent("test-model", backend=mock_backend)

        wf = Workflow("concurrent_sim")
        wf.add(SplitTextNode("split", chunk_size=10))
        wf.add(MapAgentNode("process", agent=agent))

        start_time = time.time()
        result = wf.run(params={"text": "word " * 100})
        end_time = time.time()

        # Should complete in reasonable time (simulating concurrent processing)
        assert end_time - start_time < 2.0
        assert result.outputs["process"]["count"] == 50

    def test_recursive_context_references(self):
        """Test workflows with recursive context references"""
        mock_backend = Mock()
        mock_backend.chat.return_value = {"text": "Recursive response", "usage": {}}

        wf = Workflow("recursive", backend=mock_backend)

        # Create nodes that reference each other
        wf.add(MapAgentNode("node1", agent=Agent("test", backend=mock_backend)))
        wf.add(MapAgentNode("node2", agent=Agent("test", backend=mock_backend)))
        wf.add(MapAgentNode("node3", agent=Agent("test", backend=mock_backend)))

        result = wf.run(
            params={"input": ["test"]},
            artifacts={"recursive.txt": "{node1} -> {node2} -> {node3}"}
        )

        # Should handle recursive references in artifacts
        assert "recursive.txt" in result.artifacts
        assert len(result.outputs) == 3

    def test_max_depth_context_chain(self):
        """Test very deep context chain"""
        mock_backend = Mock()
        mock_backend.chat.return_value = {"text": "Deep response", "usage": {}}

        wf = Workflow("deep_chain")

        # Create very deep chain
        for i in range(100):
            wf.add(MapAgentNode(f"node_{i}",
                              agent=Agent("test", backend=mock_backend),
                              list_key="input" if i == 0 else f"node_{i-1}",
                              item_template=f"Step {i}: {{item}}"))

        start_time = time.time()
        result = wf.run(params={"input": ["start"]})
        end_time = time.time()

        # Should handle deep chains efficiently
        assert end_time - start_time < 1.0
        assert len(result.outputs) == 100
        assert result.outputs["node_99"]["count"] == 1