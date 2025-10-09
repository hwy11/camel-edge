"""
Tests for other backend implementations (Gemini, Zhipu, Kimi)
"""

import pytest
from unittest.mock import Mock, patch

# Test imports - these may fail if dependencies are missing, so we handle gracefully
try:
    from camle_edge.backends.gemini import GeminiBackend
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

try:
    from camle_edge.backends.zhipu import ZhipuBackend
    ZHIPU_AVAILABLE = True
except ImportError:
    ZHIPU_AVAILABLE = False

try:
    from camle_edge.backends.kimi import KimiBackend
    KIMI_AVAILABLE = True
except ImportError:
    KIMI_AVAILABLE = False


@pytest.mark.skipif(not GEMINI_AVAILABLE, reason="Gemini backend not available")
class TestGeminiBackend:
    """Test cases for GeminiBackend"""

    def test_gemini_backend_init(self):
        """Test GeminiBackend initialization"""
        backend = GeminiBackend(api_key="test-key")
        assert backend.api_key == "test-key"

    @patch('camle_edge.backends.gemini.os.getenv')
    def test_gemini_backend_env_var(self, mock_getenv):
        """Test GeminiBackend reads environment variable"""
        mock_getenv.return_value = "env-gemini-key"
        backend = GeminiBackend()
        assert backend.api_key == "env-gemini-key"

    def test_gemini_backend_chat_interface(self):
        """Test that GeminiBackend implements chat interface"""
        backend = GeminiBackend(api_key="test-key")

        # Should have chat method
        assert hasattr(backend, 'chat')
        assert callable(getattr(backend, 'chat'))

    @patch('camle_edge.backends.gemini.request.urlopen')
    @patch('camle_edge.backends.gemini.request.Request')
    def test_gemini_chat_success(self, mock_request, mock_urlopen):
        """Test successful Gemini chat request"""
        import json

        mock_response = Mock()
        mock_response.read.return_value = json.dumps({
            "candidates": [{
                "content": {
                    "parts": [{"text": "Hello from Gemini!"}]
                }
            }]
        }).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        backend = GeminiBackend(api_key="test-key")
        messages = [{"role": "user", "content": "Hello"}]

        result = backend.chat(messages=messages, model="gemini-pro")

        assert "Hello from Gemini!" in result["text"]
        assert result["raw"] is not None


@pytest.mark.skipif(not ZHIPU_AVAILABLE, reason="Zhipu backend not available")
class TestZhipuBackend:
    """Test cases for ZhipuBackend"""

    def test_zhipu_backend_init(self):
        """Test ZhipuBackend initialization"""
        backend = ZhipuBackend(api_key="test-key")
        assert backend.api_key == "test-key"

    @patch('camle_edge.backends.zhipu.os.getenv')
    def test_zhipu_backend_env_var(self, mock_getenv):
        """Test ZhipuBackend reads environment variable"""
        mock_getenv.return_value = "env-zhipu-key"
        backend = ZhipuBackend()
        assert backend.api_key == "env-zhipu-key"

    def test_zhipu_backend_chat_interface(self):
        """Test that ZhipuBackend implements chat interface"""
        backend = ZhipuBackend(api_key="test-key")

        # Should have chat method
        assert hasattr(backend, 'chat')
        assert callable(getattr(backend, 'chat'))

    @patch('camle_edge.backends.zhipu.request.urlopen')
    @patch('camle_edge.backends.zhipu.request.Request')
    def test_zhipu_chat_success(self, mock_request, mock_urlopen):
        """Test successful Zhipu chat request"""
        import json

        mock_response = Mock()
        mock_response.read.return_value = json.dumps({
            "choices": [{
                "message": {"content": "Hello from Zhipu!"}
            }]
        }).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        backend = ZhipuBackend(api_key="test-key")
        messages = [{"role": "user", "content": "Hello"}]

        result = backend.chat(messages=messages, model="glm-4")

        assert "Hello from Zhipu!" in result["text"]
        assert result["raw"] is not None


@pytest.mark.skipif(not KIMI_AVAILABLE, reason="Kimi backend not available")
class TestKimiBackend:
    """Test cases for KimiBackend"""

    def test_kimi_backend_init(self):
        """Test KimiBackend initialization"""
        backend = KimiBackend(api_key="test-key")
        assert backend.api_key == "test-key"

    @patch('camle_edge.backends.kimi.os.getenv')
    def test_kimi_backend_env_var(self, mock_getenv):
        """Test KimiBackend reads environment variable"""
        mock_getenv.return_value = "env-kimi-key"
        backend = KimiBackend()
        assert backend.api_key == "env-kimi-key"

    def test_kimi_backend_chat_interface(self):
        """Test that KimiBackend implements chat interface"""
        backend = KimiBackend(api_key="test-key")

        # Should have chat method
        assert hasattr(backend, 'chat')
        assert callable(getattr(backend, 'chat'))

    @patch('camle_edge.backends.kimi.request.urlopen')
    @patch('camle_edge.backends.kimi.request.Request')
    def test_kimi_chat_success(self, mock_request, mock_urlopen):
        """Test successful Kimi chat request"""
        import json

        mock_response = Mock()
        mock_response.read.return_value = json.dumps({
            "choices": [{
                "message": {"content": "Hello from Kimi!"}
            }]
        }).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        backend = KimiBackend(api_key="test-key")
        messages = [{"role": "user", "content": "Hello"}]

        result = backend.chat(messages=messages, model="moonshot-v1-8k")

        assert "Hello from Kimi!" in result["text"]
        assert result["raw"] is not None


class TestBackendAvailability:
    """Test backend availability and imports"""

    def test_null_backend_always_available(self):
        """Test that NullBackend is always available"""
        from camle_edge.backends.null import NullBackend
        backend = NullBackend()
        assert backend is not None

    def test_openai_compat_always_available(self):
        """Test that OpenAICompatBackend is always available"""
        from camle_edge.backends.openai_compat import OpenAICompatBackend
        backend = OpenAICompatBackend()
        assert backend is not None

    def test_base_backend_available(self):
        """Test that base LLMBackend is available"""
        from camle_edge.backends.base import LLMBackend
        backend = LLMBackend()
        assert backend is not None

    @pytest.mark.parametrize("backend_name,available", [
        ("gemini", GEMINI_AVAILABLE),
        ("zhipu", ZHIPU_AVAILABLE),
        ("kimi", KIMI_AVAILABLE),
    ])
    def test_optional_backend_availability(self, backend_name, available):
        """Test optional backend availability"""
        if available:
            # Should be able to import without error
            module = __import__(f"camle_edge.backends.{backend_name}", fromlist=[f"{backend_name.title()}Backend"])
            backend_class = getattr(module, f"{backend_name.title()}Backend")
            assert backend_class is not None
        else:
            # Import should fail gracefully
            with pytest.raises(ImportError):
                __import__(f"camle_edge.backends.{backend_name}", fromlist=[f"{backend_name.title()}Backend"])