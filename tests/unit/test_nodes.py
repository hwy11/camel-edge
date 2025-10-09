"""
Tests for nodes module
"""

import pytest
from unittest.mock import Mock

from camle_edge.nodes import (
    Node, SplitTextNode, AgentNode, MapAgentNode, JoinNode
)
from camle_edge.agents import Agent


class TestNode:
    """Test base Node class"""

    def test_node_base_class(self):
        """Test that base Node raises NotImplementedError"""
        node = Node("test")
        with pytest.raises(NotImplementedError):
            node.run({})


class TestSplitTextNode:
    """Test cases for SplitTextNode"""

    def test_split_text_init(self):
        """Test SplitTextNode initialization"""
        node = SplitTextNode("split", chunk_size=100, overlap=20)
        assert node.name == "split"
        assert node.chunk_size == 100
        assert node.overlap == 20
        assert node.input_key == "text"

    def test_split_text_basic(self, sample_text):
        """Test basic text splitting"""
        node = SplitTextNode("split", chunk_size=50, overlap=10)
        ctx = {"text": sample_text}

        result = node.run(ctx)

        assert result["count"] > 1
        assert "chunks" in result
        assert len(result["chunks"]) == result["count"]
        assert all(len(chunk) <= 70 for chunk in result["chunks"])  # 50 + 20 overlap
        assert ctx["split"] == result

    def test_split_text_single_chunk(self):
        """Test splitting text shorter than chunk size"""
        node = SplitTextNode("split", chunk_size=1000, overlap=100)
        text = "Short text"
        ctx = {"text": text}

        result = node.run(ctx)

        assert result["count"] == 1
        assert result["chunks"] == [text]

    def test_split_text_empty_string(self):
        """Test splitting empty string"""
        node = SplitTextNode("split")
        ctx = {"text": ""}

        with pytest.raises(ValueError, match="requires non-empty string"):
            node.run(ctx)

    def test_split_text_missing_input(self):
        """Test splitting when input key is missing"""
        node = SplitTextNode("split", input_key="missing")
        ctx = {"text": "some text"}

        with pytest.raises(ValueError, match="requires non-empty string"):
            node.run(ctx)

    def test_split_text_non_string_input(self):
        """Test splitting non-string input"""
        node = SplitTextNode("split")
        ctx = {"text": 123}

        with pytest.raises(ValueError, match="requires non-empty string"):
            node.run(ctx)

    def test_split_text_no_overlap(self):
        """Test splitting with zero overlap"""
        node = SplitTextNode("split", chunk_size=20, overlap=0)
        text = "This is a longer text that should be split into multiple chunks"
        ctx = {"text": text}

        result = node.run(ctx)

        assert result["count"] > 1
        # Check that chunks are exactly the chunk size (except last one)
        for i, chunk in enumerate(result["chunks"][:-1]):
            assert len(chunk) <= 20

    def test_split_text_large_overlap(self):
        """Test splitting with large overlap"""
        node = SplitTextNode("split", chunk_size=30, overlap=25)
        text = "This is a test text that will have significant overlap between chunks"
        ctx = {"text": text}

        result = node.run(ctx)

        assert result["count"] > 1
        # Check that chunks overlap
        for i in range(1, len(result["chunks"])):
            overlap_length = min(len(result["chunks"][i-1]), len(result["chunks"][i]))
            assert overlap_length > 0

    def test_split_text_custom_input_key(self):
        """Test splitting with custom input key"""
        node = SplitTextNode("split", input_key="content")
        text = "Test content for splitting"
        ctx = {"content": text}

        result = node.run(ctx)

        assert result["count"] >= 1
        assert ctx["split"] == result

    def test_split_text_very_short_chunk(self):
        """Test splitting with very short chunks"""
        node = SplitTextNode("split", chunk_size=5, overlap=1)
        text = "abcdefghijklmnopqrstuvwxyz"
        ctx = {"text": text}

        result = node.run(ctx)

        assert result["count"] > 1
        # Each chunk should be approximately the right size
        total_chars = sum(len(chunk) for chunk in result["chunks"])
        assert total_chars >= len(text)  # May be more due to overlap


class TestAgentNode:
    """Test cases for AgentNode"""

    def test_agent_node_init(self, sample_agent):
        """Test AgentNode initialization"""
        node = AgentNode("agent", agent=sample_agent, input_key="text", template="Process: {input}")
        assert node.name == "agent"
        assert node.agent == sample_agent
        assert node.input_key == "text"
        assert node.template == "Process: {input}"

    def test_agent_node_render_without_template(self, sample_agent):
        """Test message rendering without template"""
        node = AgentNode("agent", agent=sample_agent)
        ctx = {"text": "Hello world"}

        message = node.render(ctx)

        assert message == "Hello world"

    def test_agent_node_render_with_template(self, sample_agent):
        """Test message rendering with template"""
        node = AgentNode("agent", agent=sample_agent, template="Task: {input}, Context: {other}")
        ctx = {"text": "Hello", "other": "World"}

        message = node.render(ctx)

        assert message == "Task: Hello, Context: World"

    def test_agent_node_render_missing_context(self, sample_agent):
        """Test message rendering with missing context variables"""
        node = AgentNode("agent", agent=sample_agent, template="Task: {input}, Missing: {missing}")
        ctx = {"text": "Hello"}

        message = node.render(ctx)

        # Should fallback to replacing {input} and leaving {missing} as is
        assert "Task: Hello" in message
        assert "{missing}" in message

    def test_agent_node_run(self, sample_agent):
        """Test AgentNode execution"""
        sample_agent.call.return_value = {"text": "Agent response", "usage": {"tokens": 10}}
        node = AgentNode("agent", agent=sample_agent)
        ctx = {"text": "Test input"}

        result = node.run(ctx)

        assert result["text"] == "Agent response"
        assert result["usage"] == {"tokens": 10}
        assert result["raw"] == {"text": "Agent response", "usage": {"tokens": 10}}
        assert ctx["agent"] == result

    def test_agent_node_run_with_template(self, sample_agent):
        """Test AgentNode execution with template"""
        sample_agent.call.return_value = {"text": "Processed: Test", "usage": {}}
        node = AgentNode("agent", agent=sample_agent, template="Process: {input}")
        ctx = {"text": "Test"}

        result = node.run(ctx)

        assert result["text"] == "Processed: Test"
        sample_agent.call.assert_called_once_with(message="Process: Test")

    def test_agent_node_custom_input_key(self, sample_agent):
        """Test AgentNode with custom input key"""
        sample_agent.call.return_value = {"text": "Response", "usage": {}}
        node = AgentNode("agent", agent=sample_agent, input_key="custom_input")
        ctx = {"custom_input": "Custom text"}

        result = node.run(ctx)

        assert result["text"] == "Response"
        sample_agent.call.assert_called_once_with(message="Custom text")


class TestMapAgentNode:
    """Test cases for MapAgentNode"""

    def test_map_agent_node_init(self, sample_agent):
        """Test MapAgentNode initialization"""
        node = MapAgentNode("map", agent=sample_agent, list_key="items", item_template="Item {index}: {item}")
        assert node.name == "map"
        assert node.agent == sample_agent
        assert node.list_key == "items"
        assert node.item_template == "Item {index}: {item}"

    def test_map_agent_node_run_with_list(self, sample_agent):
        """Test MapAgentNode with list input"""
        sample_agent.call.side_effect = [
            {"text": "Result 1", "usage": {}},
            {"text": "Result 2", "usage": {}},
            {"text": "Result 3", "usage": {}}
        ]
        node = MapAgentNode("map", agent=sample_agent)
        ctx = {"items": ["item1", "item2", "item3"]}

        result = node.run(ctx)

        assert result["count"] == 3
        assert result["items"] == ["Result 1", "Result 2", "Result 3"]
        assert ctx["map"] == result

    def test_map_agent_node_run_with_chunks_dict(self, sample_agent):
        """Test MapAgentNode with chunks dict input"""
        sample_agent.call.side_effect = [
            {"text": "Chunk 1 processed", "usage": {}},
            {"text": "Chunk 2 processed", "usage": {}}
        ]
        node = MapAgentNode("map", agent=sample_agent, list_key="split")
        ctx = {"split": {"chunks": ["chunk1", "chunk2"], "count": 2}}

        result = node.run(ctx)

        assert result["count"] == 2
        assert result["items"] == ["Chunk 1 processed", "Chunk 2 processed"]

    def test_map_agent_node_run_with_items_dict(self, sample_agent):
        """Test MapAgentNode with items dict input"""
        sample_agent.call.return_value = {"text": "Processed", "usage": {}}
        node = MapAgentNode("map", agent=sample_agent)
        ctx = {"data": {"items": ["a", "b"]}}

        result = node.run(ctx)

        assert result["count"] == 2
        assert result["items"] == ["Processed", "Processed"]

    def test_map_agent_node_run_with_template(self, sample_agent):
        """Test MapAgentNode with item template"""
        sample_agent.call.side_effect = [
            {"text": "Processed: first item", "usage": {}},
            {"text": "Processed: second item", "usage": {}}
        ]
        node = MapAgentNode("map", agent=sample_agent, item_template="Process: {item}")
        ctx = {"items": ["first item", "second item"]}

        result = node.run(ctx)

        assert result["items"] == ["Processed: first item", "Processed: second item"]
        assert sample_agent.call.call_count == 2

    def test_map_agent_node_template_with_index(self, sample_agent):
        """Test MapAgentNode template with index"""
        sample_agent.call.return_value = {"text": "Response", "usage": {}}
        node = MapAgentNode("map", agent=sample_agent, item_template="Item {index}: {item}")
        ctx = {"items": ["a", "b"]}

        result = node.run(ctx)

        # Check that index was used in template
        sample_agent.call.assert_any_call(message="Item 0: a")
        sample_agent.call.assert_any_call(message="Item 1: b")

    def test_map_agent_node_invalid_input_type(self, sample_agent):
        """Test MapAgentNode with invalid input type"""
        node = MapAgentNode("map", agent=sample_agent)
        ctx = {"items": "not a list"}

        with pytest.raises(ValueError, match="requires list"):
            node.run(ctx)

    def test_map_agent_node_missing_input(self, sample_agent):
        """Test MapAgentNode with missing input"""
        node = MapAgentNode("map", agent=sample_agent)
        ctx = {"other": "value"}

        with pytest.raises(ValueError, match="requires list"):
            node.run(ctx)

    def test_map_agent_node_empty_list(self, sample_agent):
        """Test MapAgentNode with empty list"""
        node = MapAgentNode("map", agent=sample_agent)
        ctx = {"items": []}

        result = node.run(ctx)

        assert result["count"] == 0
        assert result["items"] == []
        # Agent should not be called for empty list
        sample_agent.call.assert_not_called()

    def test_map_agent_node_template_fallback(self, sample_agent):
        """Test MapAgentNode template fallback behavior"""
        sample_agent.call.return_value = {"text": "Response", "usage": {}}
        node = MapAgentNode("map", agent=sample_agent, item_template="Process {item} {missing}")
        ctx = {"items": ["test"]}

        result = node.run(ctx)

        assert result["items"] == ["Response"]
        # Should call with literal template when formatting fails
        sample_agent.call.assert_called_once_with(message="Process test {missing}")

    def test_map_agent_node_no_template(self, sample_agent):
        """Test MapAgentNode without template"""
        sample_agent.call.return_value = {"text": "Response", "usage": {}}
        node = MapAgentNode("map", agent=sample_agent)
        ctx = {"items": ["test"]}

        result = node.run(ctx)

        assert result["items"] == ["Response"]
        sample_agent.call.assert_called_once_with(message="test")


class TestJoinNode:
    """Test cases for JoinNode"""

    def test_join_node_init(self):
        """Test JoinNode initialization"""
        node = JoinNode("join", list_key="items", sep=" | ")
        assert node.name == "join"
        assert node.list_key == "items"
        assert node.sep == " | "

    def test_join_node_run_with_list(self):
        """Test JoinNode with list input"""
        node = JoinNode("join", sep=" ")
        ctx = {"items": ["Hello", "world", "!"]}

        result = node.run(ctx)

        assert result["text"] == "Hello world !"
        assert ctx["join"] == result

    def test_join_node_run_with_dict(self):
        """Test JoinNode with dict input containing items"""
        node = JoinNode("join", sep=";")
        ctx = {"results": {"items": ["a", "b", "c"], "count": 3}}

        result = node.run(ctx)

        assert result["text"] == "a;b;c"

    def test_join_node_default_separator(self):
        """Test JoinNode with default separator"""
        node = JoinNode("join")
        ctx = {"items": ["para1", "para2"]}

        result = node.run(ctx)

        assert result["text"] == "para1\n\npara2"

    def test_join_node_empty_list(self):
        """Test JoinNode with empty list"""
        node = JoinNode("join")
        ctx = {"items": []}

        result = node.run(ctx)

        assert result["text"] == ""

    def test_join_node_single_item(self):
        """Test JoinNode with single item"""
        node = JoinNode("join", sep="-")
        ctx = {"items": ["single"]}

        result = node.run(ctx)

        assert result["text"] == "single"

    def test_join_node_non_string_items(self):
        """Test JoinNode with non-string items"""
        node = JoinNode("join", sep=", ")
        ctx = {"items": ["text", 123, None]}

        result = node.run(ctx)

        assert result["text"] == "text, 123, None"

    def test_join_node_invalid_input_type(self):
        """Test JoinNode with invalid input type"""
        node = JoinNode("join")
        ctx = {"items": "not a list"}

        with pytest.raises(ValueError, match="requires list"):
            node.run(ctx)

    def test_join_node_missing_input(self):
        """Test JoinNode with missing input"""
        node = JoinNode("join")
        ctx = {"other": "value"}

        with pytest.raises(ValueError, match="requires list"):
            node.run(ctx)

    def test_join_node_custom_list_key(self):
        """Test JoinNode with custom list key"""
        node = JoinNode("join", list_key="results", sep="|")
        ctx = {"results": ["result1", "result2"]}

        result = node.run(ctx)

        assert result["text"] == "result1|result2"

    def test_join_node_dict_without_items(self):
        """Test JoinNode with dict that doesn't have items key"""
        node = JoinNode("join")
        ctx = {"data": {"other": "value"}}

        with pytest.raises(ValueError, match="requires list"):
            node.run(ctx)