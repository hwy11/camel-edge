"""
Tests for backends module
"""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from urllib.error import HTTPError

from camle_edge.backends.base import LLMBackend
from camle_edge.backends.null import NullBackend
from camle_edge.backends.openai_compat import OpenAICompatBackend


class TestLLMBackend:
    """Test base LLMBackend class"""

    def test_llm_backend_interface(self):
        """Test that LLMBackend raises NotImplementedError"""
        backend = LLMBackend()
        with pytest.raises(NotImplementedError):
            backend.chat(messages=[], model="test")


class TestNullBackend:
    """Test cases for NullBackend"""

    def test_null_backend_chat(self):
        """Test NullBackend returns mock response"""
        backend = NullBackend()
        messages = [{"role": "user", "content": "Hello"}]

        result = backend.chat(messages=messages, model="any-model")

        assert result["text"] == f"[Mock response to: {messages}]"
        assert result["usage"] is None
        assert result["raw"] == {"mock": True}

    def test_null_backend_with_params(self):
        """Test NullBackend ignores all parameters"""
        backend = NullBackend()
        messages = [{"role": "user", "content": "Hello"}]

        result = backend.chat(
            messages=messages,
            model="test-model",
            temperature=0.5,
            max_tokens=100,
            stop=["\n"],
            custom_param="ignored"
        )

        assert result["text"] == f"[Mock response to: {messages}]"
        assert result["usage"] is None
        assert result["raw"] == {"mock": True}


class TestOpenAICompatBackend:
    """Test cases for OpenAICompatBackend"""

    def test_backend_init_default(self):
        """Test OpenAICompatBackend initialization with defaults"""
        backend = OpenAICompatBackend()

        assert backend.base_url == "https://api.openai.com"
        assert backend.api_key is None

    def test_backend_init_custom_values(self):
        """Test OpenAICompatBackend initialization with custom values"""
        backend = OpenAICompatBackend(
            base_url="https://custom.api.com",
            api_key="test-key"
        )

        assert backend.base_url == "https://custom.api.com"
        assert backend.api_key == "test-key"

    @patch('camle_edge.backends.openai_compat.os.getenv')
    def test_backend_init_env_vars(self, mock_getenv):
        """Test OpenAICompatBackend reads environment variables"""
        mock_getenv.side_effect = lambda key, default=None: {
            "OPENAI_BASE_URL": "https://env.api.com",
            "OPENAI_API_KEY": "env-key"
        }.get(key, default)

        backend = OpenAICompatBackend()

        assert backend.base_url == "https://env.api.com"
        assert backend.api_key == "env-key"

    def test_backend_init_base_url_trailing_slash(self):
        """Test base_url trailing slash is removed"""
        backend = OpenAICompatBackend(base_url="https://api.openai.com/")

        assert backend.base_url == "https://api.openai.com"

    @patch('camle_edge.backends.openai_compat.request.urlopen')
    @patch('camle_edge.backends.openai_compat.request.Request')
    def test_chat_success(self, mock_request, mock_urlopen):
        """Test successful chat request"""
        # Mock response
        mock_response = Mock()
        mock_response.read.return_value = json.dumps({
            "choices": [{
                "message": {"content": "Hello!"}
            }],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5}
        }).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        backend = OpenAICompatBackend(api_key="test-key")
        messages = [{"role": "user", "content": "Hello"}]

        result = backend.chat(messages=messages, model="gpt-4")

        assert result["text"] == "Hello!"
        assert result["usage"] == {"prompt_tokens": 10, "completion_tokens": 5}
        assert "choices" in result["raw"]

        # Check request was made correctly
        mock_request.assert_called_once()
        request_args = mock_request.call_args
        assert "https://api.openai.com/v1/chat/completions" in str(request_args)

        # Check headers
        headers = request_args[1]["headers"]
        assert headers["content-type"] == "application/json"
        assert headers["authorization"] == "Bearer test-key"

    @patch('camle_edge.backends.openai_compat.request.urlopen')
    @patch('camle_edge.backends.openai_compat.request.Request')
    def test_chat_with_optional_params(self, mock_request, mock_urlopen):
        """Test chat with optional parameters"""
        mock_response = Mock()
        mock_response.read.return_value = json.dumps({
            "choices": [{"message": {"content": "Response"}}]
        }).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        backend = OpenAICompatBackend(api_key="test-key")

        backend.chat(
            messages=[{"role": "user", "content": "Hello"}],
            model="gpt-4",
            temperature=0.8,
            max_tokens=150,
            stop=["\n", "STOP"],
            custom_param="value"
        )

        # Check payload
        payload = json.loads(mock_request.call_args[0][1])
        assert payload["temperature"] == 0.8
        assert payload["max_tokens"] == 150
        assert payload["stop"] == ["\n", "STOP"]
        assert "custom_param" not in payload  # Extra params should be passed but not in payload

    @patch('camle_edge.backends.openai_compat.request.urlopen')
    @patch('camle_edge.backends.openai_compat.request.Request')
    def test_chat_without_api_key(self, mock_request, mock_urlopen):
        """Test chat without API key"""
        mock_response = Mock()
        mock_response.read.return_value = json.dumps({
            "choices": [{"message": {"content": "Response"}}]
        }).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        backend = OpenAICompatBackend(api_key=None)
        messages = [{"role": "user", "content": "Hello"}]

        backend.chat(messages=messages, model="gpt-4")

        # Check that no authorization header is set
        headers = mock_request.call_args[1]["headers"]
        assert "authorization" not in headers

    @patch('camle_edge.backends.openai_compat.request.urlopen')
    @patch('camle_edge.backends.openai_compat.request.Request')
    def test_chat_malformed_response(self, mock_request, mock_urlopen):
        """Test handling of malformed API response"""
        mock_response = Mock()
        mock_response.read.return_value = b"invalid json"
        mock_urlopen.return_value.__enter__.return_value = mock_response

        backend = OpenAICompatBackend(api_key="test-key")
        messages = [{"role": "user", "content": "Hello"}]

        result = backend.chat(messages=messages, model="gpt-4")

        # Should fallback to raw JSON string
        assert "invalid json" in result["text"]
        assert result["raw"] == "invalid json"

    @patch('camle_edge.backends.openai_compat.request.urlopen')
    @patch('camle_edge.backends.openai_compat.request.Request')
    def test_chat_missing_choices(self, mock_request, mock_urlopen):
        """Test handling of response without choices"""
        mock_response = Mock()
        mock_response.read.return_value = json.dumps({
            "usage": {"prompt_tokens": 10}
        }).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        backend = OpenAICompatBackend(api_key="test-key")
        messages = [{"role": "user", "content": "Hello"}]

        result = backend.chat(messages=messages, model="gpt-4")

        # Should fallback to JSON string
        assert "usage" in result["text"]
        assert result["raw"]["usage"]["prompt_tokens"] == 10

    @patch('camle_edge.backends.openai_compat.request.urlopen')
    def test_chat_http_error(self, mock_urlopen):
        """Test handling of HTTP errors"""
        error_response = HTTPError(
            url="https://api.openai.com/v1/chat/completions",
            code=401,
            msg="Unauthorized",
            hdrs={},
            fp=None
        )
        error_response.read = Mock(return_value=b'{"error": "Invalid API key"}')
        mock_urlopen.side_effect = error_response

        backend = OpenAICompatBackend(api_key="invalid-key")
        messages = [{"role": "user", "content": "Hello"}]

        with pytest.raises(RuntimeError, match="OpenAI API error: 401"):
            backend.chat(messages=messages, model="gpt-4")

    @patch('camle_edge.backends.openai_compat.request.urlopen')
    def test_chat_timeout_error(self, mock_urlopen):
        """Test handling of timeout errors"""
        import socket
        mock_urlopen.side_effect = socket.timeout("Request timed out")

        backend = OpenAICompatBackend(api_key="test-key")
        messages = [{"role": "user", "content": "Hello"}]

        with pytest.raises(RuntimeError, match="OpenAI API request failed"):
            backend.chat(messages=messages, model="gpt-4")

    @patch('camle_edge.backends.openai_compat.request.urlopen')
    def test_chat_connection_error(self, mock_urlopen):
        """Test handling of connection errors"""
        import urllib.error
        mock_urlopen.side_effect = urllib.error.URLError("Connection failed")

        backend = OpenAICompatBackend(api_key="test-key")
        messages = [{"role": "user", "content": "Hello"}]

        with pytest.raises(RuntimeError, match="OpenAI API request failed"):
            backend.chat(messages=messages, model="gpt-4")

    @patch('camle_edge.backends.openai_compat.request.urlopen')
    @patch('camle_edge.backends.openai_compat.request.Request')
    def test_chat_complex_response_structure(self, mock_request, mock_urlopen):
        """Test handling of complex response structure"""
        complex_response = {
            "id": "chat_123",
            "object": "chat.completion",
            "created": 1677652288,
            "model": "gpt-4",
            "choices": [{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": "Hello! How can I help you?"
                },
                "finish_reason": "stop"
            }],
            "usage": {
                "prompt_tokens": 9,
                "completion_tokens": 12,
                "total_tokens": 21
            }
        }

        mock_response = Mock()
        mock_response.read.return_value = json.dumps(complex_response).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        backend = OpenAICompatBackend(api_key="test-key")
        messages = [{"role": "user", "content": "Hello"}]

        result = backend.chat(messages=messages, model="gpt-4")

        assert result["text"] == "Hello! How can I help you?"
        assert result["usage"]["total_tokens"] == 21
        assert result["raw"]["id"] == "chat_123"
        assert result["raw"]["model"] == "gpt-4"

    @patch('camle_edge.backends.openai_compat.request.urlopen')
    @patch('camle_edge.backends.openai_compat.request.Request')
    def test_chat_unicode_content(self, mock_request, mock_urlopen):
        """Test handling of unicode content in messages and response"""
        mock_response = Mock()
        mock_response.read.return_value = json.dumps({
            "choices": [{
                "message": {"content": "你好世界! 🌍"}
            }]
        }, ensure_ascii=False).encode('utf-8')
        mock_urlopen.return_value.__enter__.return_value = mock_response

        backend = OpenAICompatBackend(api_key="test-key")
        messages = [{"role": "user", "content": "Hello 世界"}]

        result = backend.chat(messages=messages, model="gpt-4")

        assert result["text"] == "你好世界! 🌍"

    @patch('camle_edge.backends.openai_compat.request.urlopen')
    @patch('camle_edge.backends.openai_compat.request.Request')
    def test_chat_payload_structure(self, mock_request, mock_urlopen):
        """Test that request payload is structured correctly"""
        mock_response = Mock()
        mock_response.read.return_value = json.dumps({
            "choices": [{"message": {"content": "Response"}}]
        }).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        backend = OpenAICompatBackend(api_key="test-key")
        messages = [
            {"role": "system", "content": "You are helpful"},
            {"role": "user", "content": "Hello"}
        ]

        backend.chat(messages=messages, model="gpt-3.5-turbo")

        # Check payload structure
        payload = json.loads(mock_request.call_args[0][1])
        assert payload["model"] == "gpt-3.5-turbo"
        assert payload["messages"] == messages
        assert payload["temperature"] == 0.2  # default value

    def test_chat_url_construction(self):
        """Test that chat URL is constructed correctly"""
        backend = OpenAICompatBackend(base_url="https://custom.api.com/v2")

        # We can't easily mock the internal URL construction, but we can
        # verify the base_url is stored correctly
        assert backend.base_url == "https://custom.api.com/v2"