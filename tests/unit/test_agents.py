"""
Tests for agents module
"""

import pytest
from unittest.mock import Mock, patch

from camle_edge.agents import Agent
from camle_edge.backends.base import LLMBackend


class TestAgent:
    """Test cases for Agent class"""

    def test_agent_init(self):
        """Test Agent initialization"""
        backend = Mock(spec=LLMBackend)
        agent = Agent(
            model="gpt-4",
            system="You are helpful",
            backend=backend,
            temperature=0.5,
            max_tokens=150
        )

        assert agent.model == "gpt-4"
        assert agent.system == "You are helpful"
        assert agent.backend == backend
        assert agent.temperature == 0.5
        assert agent.max_tokens == 150

    def test_agent_init_defaults(self):
        """Test Agent initialization with defaults"""
        agent = Agent(model="gpt-3.5-turbo")

        assert agent.model == "gpt-3.5-turbo"
        assert agent.system == ""
        assert agent.backend is None
        assert agent.temperature == 0.2
        assert agent.max_tokens is None

    def test_agent_call_with_message(self, mock_backend):
        """Test Agent.call with single message"""
        agent = Agent(
            model="gpt-4",
            system="You are helpful",
            backend=mock_backend
        )
        mock_backend.chat.return_value = {
            "text": "Hello!",
            "usage": {"prompt_tokens": 10, "completion_tokens": 5},
            "raw": {"response": "data"}
        }

        result = agent.call(message="Hello")

        # Check that backend was called correctly
        mock_backend.chat.assert_called_once_with(
            messages=[
                {"role": "system", "content": "You are helpful"},
                {"role": "user", "content": "Hello"}
            ],
            model="gpt-4",
            temperature=0.2,
            max_tokens=None
        )

        assert result["text"] == "Hello!"
        assert result["usage"] == {"prompt_tokens": 10, "completion_tokens": 5}
        assert result["raw"] == {"response": "data"}

    def test_agent_call_with_messages(self, mock_backend):
        """Test Agent.call with message list"""
        agent = Agent(
            model="gpt-4",
            system="You are helpful",
            backend=mock_backend
        )
        messages = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there!"},
            {"role": "user", "content": "How are you?"}
        ]
        mock_backend.chat.return_value = {"text": "I'm doing well!"}

        result = agent.call(messages=messages)

        # Should pass messages directly without adding system message
        mock_backend.chat.assert_called_once_with(
            messages=messages,
            model="gpt-4",
            temperature=0.2,
            max_tokens=None
        )

        assert result["text"] == "I'm doing well!"

    def test_agent_call_with_empty_system(self, mock_backend):
        """Test Agent.call with empty system message"""
        agent = Agent(
            model="gpt-4",
            system="",
            backend=mock_backend
        )
        mock_backend.chat.return_value = {"text": "Response"}

        result = agent.call(message="Hello")

        # Should not add system message if it's empty
        mock_backend.chat.assert_called_once_with(
            messages=[
                {"role": "user", "content": "Hello"}
            ],
            model="gpt-4",
            temperature=0.2,
            max_tokens=None
        )

        assert result["text"] == "Response"

    def test_agent_call_with_additional_params(self, mock_backend):
        """Test Agent.call with additional parameters"""
        agent = Agent(
            model="gpt-4",
            temperature=0.8,
            max_tokens=200,
            backend=mock_backend
        )
        mock_backend.chat.return_value = {"text": "Response"}

        agent.call(
            message="Hello",
            temperature=0.9,  # Should override default
            max_tokens=150,   # Should override default
            stop=["\n"]
        )

        mock_backend.chat.assert_called_once_with(
            messages=[
                {"role": "user", "content": "Hello"}
            ],
            model="gpt-4",
            temperature=0.9,  # Override value
            max_tokens=150,   # Override value
            stop=["\n"]
        )

    def test_agent_call_no_backend(self):
        """Test Agent.call without backend raises error"""
        agent = Agent(model="gpt-4")

        with pytest.raises(RuntimeError, match="Agent.backend is not set"):
            agent.call(message="Hello")

    def test_agent_call_no_message_or_messages(self, mock_backend):
        """Test Agent.call without message or messages raises error"""
        agent = Agent(model="gpt-4", backend=mock_backend)

        with pytest.raises(ValueError, match="Either 'message' or 'messages' must be provided"):
            agent.call()

    def test_agent_call_none_message(self, mock_backend):
        """Test Agent.call with None message raises error"""
        agent = Agent(model="gpt-4", backend=mock_backend)

        with pytest.raises(ValueError, match="Either 'message' or 'messages' must be provided"):
            agent.call(message=None)

    def test_agent_call_empty_messages_list(self, mock_backend):
        """Test Agent.call with empty messages list"""
        agent = Agent(model="gpt-4", backend=mock_backend)
        mock_backend.chat.return_value = {"text": "Response"}

        result = agent.call(messages=[])

        # Should pass empty list directly
        mock_backend.chat.assert_called_once_with(
            messages=[],
            model="gpt-4",
            temperature=0.2,
            max_tokens=None
        )

        assert result["text"] == "Response"

    def test_agent_call_message_with_newlines(self, mock_backend):
        """Test Agent.call with message containing newlines"""
        agent = Agent(model="gpt-4", backend=mock_backend)
        mock_backend.chat.return_value = {"text": "Response"}

        message = "Hello\nWorld\nHow are you?"
        agent.call(message=message)

        mock_backend.chat.assert_called_once_with(
            messages=[
                {"role": "user", "content": message}
            ],
            model="gpt-4",
            temperature=0.2,
            max_tokens=None
        )

    def test_agent_call_with_special_characters(self, mock_backend):
        """Test Agent.call with special characters in message"""
        agent = Agent(model="gpt-4", backend=mock_backend)
        mock_backend.chat.return_value = {"text": "Response"}

        message = "Hello! @#$%^&*()_+-=[]{}|;':\",./<>?"
        agent.call(message=message)

        mock_backend.chat.assert_called_once_with(
            messages=[
                {"role": "user", "content": message}
            ],
            model="gpt-4",
            temperature=0.2,
            max_tokens=None
        )

    def test_agent_call_with_unicode(self, mock_backend):
        """Test Agent.call with unicode characters"""
        agent = Agent(model="gpt-4", backend=mock_backend)
        mock_backend.chat.return_value = {"text": "Unicode response"}

        message = "Hello 世界! 🌍"
        agent.call(message=message)

        mock_backend.chat.assert_called_once_with(
            messages=[
                {"role": "user", "content": message}
            ],
            model="gpt-4",
            temperature=0.2,
            max_tokens=None
        )

    def test_agent_backend_response_passthrough(self, mock_backend):
        """Test that backend response is passed through correctly"""
        agent = Agent(model="gpt-4", backend=mock_backend)

        backend_response = {
            "text": "Complex response",
            "usage": {
                "prompt_tokens": 20,
                "completion_tokens": 15,
                "total_tokens": 35
            },
            "raw": {
                "id": "chat_123",
                "object": "chat.completion",
                "model": "gpt-4",
                "choices": [{"message": {"content": "Complex response"}}]
            },
            "extra_field": "should be included"
        }
        mock_backend.chat.return_value = backend_response

        result = agent.call(message="Test")

        assert result == backend_response
        # All fields should be preserved
        assert result["text"] == "Complex response"
        assert result["usage"]["total_tokens"] == 35
        assert result["raw"]["id"] == "chat_123"
        assert result["extra_field"] == "should be included"

    def test_agent_model_validation(self, mock_backend):
        """Test that model is passed correctly to backend"""
        agent = Agent(model="custom-model-v2", backend=mock_backend)
        mock_backend.chat.return_value = {"text": "Response"}

        agent.call(message="Test")

        mock_backend.chat.assert_called_once()
        call_kwargs = mock_backend.chat.call_args[1]
        assert call_kwargs["model"] == "custom-model-v2"

    def test_agent_system_message_formatting(self, mock_backend):
        """Test system message is formatted correctly"""
        system_message = "You are a helpful assistant. Be concise."
        agent = Agent(model="gpt-4", system=system_message, backend=mock_backend)
        mock_backend.chat.return_value = {"text": "Hello!"}

        agent.call(message="Hi")

        expected_messages = [
            {"role": "system", "content": system_message},
            {"role": "user", "content": "Hi"}
        ]
        mock_backend.chat.assert_called_once_with(
            messages=expected_messages,
            model="gpt-4",
            temperature=0.2,
            max_tokens=None
        )

    def test_agent_call_with_both_message_and_messages(self, mock_backend):
        """Test Agent.call when both message and messages are provided"""
        agent = Agent(model="gpt-4", backend=mock_backend)
        mock_backend.chat.return_value = {"text": "Response"}

        messages = [{"role": "user", "content": "From messages"}]
        result = agent.call(message="From message", messages=messages)

        # Should prefer messages parameter
        mock_backend.chat.assert_called_once_with(
            messages=messages,
            model="gpt-4",
            temperature=0.2,
            max_tokens=None
        )
        assert result["text"] == "Response"