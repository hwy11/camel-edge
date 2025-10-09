"""
Tests for runtime module
"""

import pytest
import os
import json
import tempfile
import shutil
from unittest.mock import patch, Mock

from camle_edge.runtime import new_run_id, RunStore


class TestNewRunID:
    """Test cases for new_run_id function"""

    def test_new_run_id_format(self):
        """Test that run ID has correct format"""
        run_id = new_run_id()

        # Should be in format: YYYYMMDD-HHMMSS-XXXXXXXX
        assert isinstance(run_id, str)
        assert len(run_id) == 17  # 8 + 1 + 6 + 1 + 8
        assert run_id[8] == '-'
        assert run_id[15] == '-'

    def test_new_run_id_uniqueness(self):
        """Test that run IDs are unique"""
        run_ids = [new_run_id() for _ in range(10)]

        # All IDs should be unique
        assert len(set(run_ids)) == len(run_ids)

    def test_new_run_id_time_component(self):
        """Test that run ID contains reasonable time component"""
        run_id = new_run_id()

        # Extract date/time components
        date_part = run_id[:8]
        time_part = run_id[9:15]

        # Date should be reasonable (20240101 format)
        assert len(date_part) == 8
        assert date_part.isdigit()

        # Time should be reasonable (HHMMSS format)
        assert len(time_part) == 6
        assert time_part.isdigit()

        # Time should be between 000000 and 235959
        time_int = int(time_part)
        assert 0 <= time_int <= 235959

    def test_new_run_id_random_component(self):
        """Test that run ID contains random component"""
        run_id = new_run_id()

        # Extract random component
        random_part = run_id[16:]

        # Should be 8 hex characters
        assert len(random_part) == 8
        assert all(c in '0123456789abcdef' for c in random_part)

    @patch('time.strftime')
    @patch('uuid.uuid4')
    def test_new_run_id_deterministic(self, mock_uuid, mock_strftime):
        """Test run ID generation with deterministic mocks"""
        mock_strftime.return_value = "20240101-120000"
        mock_uuid.return_value.hex = "12345678"

        run_id = new_run_id()

        assert run_id == "20240101-120000-12345678"
        mock_strftime.assert_called_once_with("%Y%m%d-%H%M%S-")
        mock_uuid.assert_called_once()


class TestRunStore:
    """Test cases for RunStore class"""

    def test_run_store_init_default(self):
        """Test RunStore initialization with default directory"""
        store = RunStore()

        assert store.base_dir == "runs"
        assert os.path.exists("runs")

    def test_run_store_init_custom_dir(self, temp_dir):
        """Test RunStore initialization with custom directory"""
        store = RunStore(base_dir=temp_dir)

        assert store.base_dir == temp_dir
        assert os.path.exists(temp_dir)

    def test_run_store_init_existing_dir(self, temp_dir):
        """Test RunStore initialization with existing directory"""
        # Directory already exists
        assert os.path.exists(temp_dir)

        store = RunStore(base_dir=temp_dir)

        assert store.base_dir == temp_dir
        assert os.path.exists(temp_dir)  # Should still exist

    def test_create_run_basic(self, temp_dir):
        """Test creating a basic run"""
        store = RunStore(base_dir=temp_dir)

        run = store.create()

        assert "id" in run
        assert "dir" in run
        assert isinstance(run["id"], str)
        assert os.path.exists(run["dir"])
        assert run["dir"].startswith(temp_dir)

    def test_create_run_with_metadata(self, temp_dir):
        """Test creating a run with metadata"""
        store = RunStore(base_dir=temp_dir)
        metadata = {"workflow": "test", "version": "1.0"}

        run = store.create(meta=metadata)

        assert "id" in run
        assert "dir" in run

        # Check metadata file
        meta_file = os.path.join(run["dir"], "meta.json")
        assert os.path.exists(meta_file)

        with open(meta_file, 'r', encoding='utf-8') as f:
            saved_meta = json.load(f)

        assert saved_meta == metadata

    def test_create_run_without_metadata(self, temp_dir):
        """Test creating a run without metadata"""
        store = RunStore(base_dir=temp_dir)

        run = store.create(meta=None)

        # Should not create meta.json file
        meta_file = os.path.join(run["dir"], "meta.json")
        assert not os.path.exists(meta_file)

    def test_create_run_empty_metadata(self, temp_dir):
        """Test creating a run with empty metadata"""
        store = RunStore(base_dir=temp_dir)

        run = store.create(meta={})

        # Should create empty meta.json file
        meta_file = os.path.join(run["dir"], "meta.json")
        assert os.path.exists(meta_file)

        with open(meta_file, 'r', encoding='utf-8') as f:
            saved_meta = json.load(f)

        assert saved_meta == {}

    def test_create_run_multiple_runs(self, temp_dir):
        """Test creating multiple runs"""
        store = RunStore(base_dir=temp_dir)

        run1 = store.create()
        run2 = store.create()

        assert run1["id"] != run2["id"]
        assert run1["dir"] != run2["dir"]
        assert os.path.exists(run1["dir"])
        assert os.path.exists(run2["dir"])

        # Both should be subdirectories of base_dir
        assert run1["dir"].startswith(temp_dir)
        assert run2["dir"].startswith(temp_dir)

    def test_write_artifact_basic(self, temp_dir):
        """Test writing basic artifact"""
        store = RunStore(base_dir=temp_dir)
        run = store.create()

        content = "This is test content"
        path = store.write_artifact(run, "output.txt", content)

        # Check path format
        assert path.endswith("output.txt")
        assert path.startswith(run["dir"])

        # Check file exists and content is correct
        assert os.path.exists(path)
        with open(path, 'r', encoding='utf-8') as f:
            saved_content = f.read()
        assert saved_content == content

    def test_write_artifact_creates_artifacts_dir(self, temp_dir):
        """Test that write_artifact creates artifacts directory"""
        store = RunStore(base_dir=temp_dir)
        run = store.create()

        artifacts_dir = os.path.join(run["dir"], "artifacts")
        assert not os.path.exists(artifacts_dir)

        store.write_artifact(run, "test.txt", "content")

        assert os.path.exists(artifacts_dir)

    def test_write_artifact_unicode_content(self, temp_dir):
        """Test writing artifact with unicode content"""
        store = RunStore(base_dir=temp_dir)
        run = store.create()

        content = "Hello 世界! 🌍 Emoji test"
        path = store.write_artifact(run, "unicode.txt", content)

        with open(path, 'r', encoding='utf-8') as f:
            saved_content = f.read()
        assert saved_content == content

    def test_write_artifact_large_content(self, temp_dir):
        """Test writing large artifact content"""
        store = RunStore(base_dir=temp_dir)
        run = store.create()

        # Create large content
        content = "Large content line.\n" * 10000

        path = store.write_artifact(run, "large.txt", content)

        with open(path, 'r', encoding='utf-8') as f:
            saved_content = f.read()
        assert saved_content == content
        assert os.path.getsize(path) > 500000  # Should be > 500KB

    def test_write_artifact_special_filename(self, temp_dir):
        """Test writing artifact with special filename"""
        store = RunStore(base_dir=temp_dir)
        run = store.create()

        content = "Content"
        filename = "file with spaces.txt"

        path = store.write_artifact(run, filename, content)

        assert os.path.exists(path)
        assert path.endswith(filename)

    def test_write_artifact_multiple_artifacts(self, temp_dir):
        """Test writing multiple artifacts to same run"""
        store = RunStore(base_dir=temp_dir)
        run = store.create()

        store.write_artifact(run, "file1.txt", "Content 1")
        store.write_artifact(run, "file2.txt", "Content 2")
        store.write_artifact(run, "file3.txt", "Content 3")

        artifacts_dir = os.path.join(run["dir"], "artifacts")
        files = os.listdir(artifacts_dir)

        assert len(files) == 3
        assert "file1.txt" in files
        assert "file2.txt" in files
        assert "file3.txt" in files

    def test_write_artifact_overwrite(self, temp_dir):
        """Test overwriting existing artifact"""
        store = RunStore(base_dir=temp_dir)
        run = store.create()

        # Write initial content
        store.write_artifact(run, "test.txt", "Initial content")

        # Overwrite with new content
        new_content = "Updated content"
        path = store.write_artifact(run, "test.txt", new_content)

        with open(path, 'r', encoding='utf-8') as f:
            saved_content = f.read()
        assert saved_content == new_content

    def test_write_artifact_empty_content(self, temp_dir):
        """Test writing empty artifact"""
        store = RunStore(base_dir=temp_dir)
        run = store.create()

        path = store.write_artifact(run, "empty.txt", "")

        assert os.path.exists(path)
        assert os.path.getsize(path) == 0

    def test_write_artifact_none_content(self, temp_dir):
        """Test writing None content"""
        store = RunStore(base_dir=temp_dir)
        run = store.create()

        path = store.write_artifact(run, "none.txt", None)

        assert os.path.exists(path)
        with open(path, 'r', encoding='utf-8') as f:
            saved_content = f.read()
        assert saved_content == "None"

    def test_run_directory_structure(self, temp_dir):
        """Test that run directory has correct structure"""
        store = RunStore(base_dir=temp_dir)
        metadata = {"workflow": "test"}
        run = store.create(meta=metadata)

        store.write_artifact(run, "output.txt", "content")

        # Check directory structure
        run_dir = run["dir"]
        items = os.listdir(run_dir)

        assert "meta.json" in items
        assert "artifacts" in items

        artifacts_items = os.listdir(os.path.join(run_dir, "artifacts"))
        assert "output.txt" in artifacts_items

    def test_run_id_format_in_create(self, temp_dir):
        """Test that run IDs created by RunStore have correct format"""
        store = RunStore(base_dir=temp_dir)
        run = store.create()

        run_id = run["id"]
        # Should match format from new_run_id
        assert len(run_id) == 17
        assert run_id[8] == '-'
        assert run_id[15] == '-'

        # Directory name should match run ID
        assert os.path.basename(run["dir"]) == run_id

    @patch('camle_edge.runtime.new_run_id')
    def test_create_run_with_custom_id(self, mock_new_run_id, temp_dir):
        """Test creating run with mocked ID"""
        mock_new_run_id.return_value = "test-run-123"

        store = RunStore(base_dir=temp_dir)
        run = store.create()

        assert run["id"] == "test-run-123"
        assert run["dir"].endswith("test-run-123")
        mock_new_run_id.assert_called_once()

    def test_metadata_json_encoding(self, temp_dir):
        """Test that metadata JSON is properly encoded"""
        store = RunStore(base_dir=temp_dir)

        # Test with special characters
        metadata = {
            "name": "测试工作流",
            "description": "Test with special chars: !@#$%^&*()",
            "unicode": "🌍 World"
        }

        run = store.create(meta=metadata)
        meta_file = os.path.join(run["dir"], "meta.json")

        with open(meta_file, 'r', encoding='utf-8') as f:
            saved_meta = json.load(f)

        assert saved_meta == metadata

    def test_artifact_path_return_value(self, temp_dir):
        """Test that write_artifact returns correct path"""
        store = RunStore(base_dir=temp_dir)
        run = store.create()

        path = store.write_artifact(run, "test.txt", "content")

        expected_path = os.path.join(run["dir"], "artifacts", "test.txt")
        assert os.path.abspath(path) == os.path.abspath(expected_path)