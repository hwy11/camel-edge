#!/usr/bin/env python3
"""
Simple test verification script (without pytest dependency)
"""

import sys
import os
import importlib.util

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_imports():
    """Test that all modules can be imported"""
    print("Testing imports...")

    try:
        from camle_edge.workflow import Workflow
        print("✓ Workflow module imported")
    except Exception as e:
        print(f"✗ Failed to import Workflow: {e}")
        return False

    try:
        from camle_edge.nodes import SplitTextNode, AgentNode, MapAgentNode, JoinNode
        print("✓ Nodes module imported")
    except Exception as e:
        print(f"✗ Failed to import Nodes: {e}")
        return False

    try:
        from camle_edge.agents import Agent
        print("✓ Agents module imported")
    except Exception as e:
        print(f"✗ Failed to import Agents: {e}")
        return False

    try:
        from camle_edge.backends.null import NullBackend
        print("✓ NullBackend imported")
    except Exception as e:
        print(f"✗ Failed to import NullBackend: {e}")
        return False

    try:
        from camle_edge.runtime import RunStore, new_run_id
        print("✓ Runtime module imported")
    except Exception as e:
        print(f"✗ Failed to import Runtime: {e}")
        return False

    try:
        from camle_edge.cli import create_backend, parse_kv_params
        print("✓ CLI module imported")
    except Exception as e:
        print(f"✗ Failed to import CLI: {e}")
        return False

    return True

def test_basic_functionality():
    """Test basic functionality without external dependencies"""
    print("\nTesting basic functionality...")

    try:
        from camle_edge.backends.null import NullBackend
        from camle_edge.agents import Agent

        # Test NullBackend
        backend = NullBackend()
        response = backend.chat(messages=[{"role": "user", "content": "test"}], model="test")
        assert "text" in response
        print("✓ NullBackend works")

        # Test Agent
        agent = Agent("test-model", backend=backend)
        result = agent.call(message="test")
        assert "text" in result
        print("✓ Agent works")

    except Exception as e:
        print(f"✗ Basic functionality test failed: {e}")
        return False

    return True

def test_workflow_basic():
    """Test basic workflow functionality"""
    print("\nTesting workflow...")

    try:
        from camle_edge.workflow import Workflow
        from camle_edge.nodes import AgentNode
        from camle_edge.backends.null import NullBackend
        from camle_edge.agents import Agent

        # Create simple workflow
        backend = NullBackend()
        agent = Agent("test-model", backend=backend)
        workflow = Workflow("test", backend=backend)
        workflow.add(AgentNode("test", agent=agent))

        # Run workflow
        result = workflow.run(params={"text": "test"})

        assert result.run_id is not None
        assert "test" in result.outputs
        print("✓ Basic workflow works")

    except Exception as e:
        print(f"✗ Workflow test failed: {e}")
        return False

    return True

def test_runtime():
    """Test runtime functionality"""
    print("\nTesting runtime...")

    try:
        from camle_edge.runtime import RunStore, new_run_id
        import tempfile
        import shutil

        # Test run ID generation
        run_id = new_run_id()
        assert len(run_id) == 24  # 8 + 1 + 6 + 1 + 8 = 24
        assert run_id.count('-') == 2
        print("✓ Run ID generation works")

        # Test RunStore
        temp_dir = tempfile.mkdtemp()
        try:
            store = RunStore(base_dir=temp_dir)
            run = store.create()

            assert "id" in run
            assert "dir" in run
            assert os.path.exists(run["dir"])
            print(f"Run created: {run}")

            # Test artifact writing
            content = "Test content"
            path = store.write_artifact(run, "test.txt", content)
            print(f"Artifact written to: {path}")

            assert os.path.exists(path)
            with open(path, 'r') as f:
                saved_content = f.read()
            assert saved_content == content
            print("✓ RunStore works")

        finally:
            shutil.rmtree(temp_dir)

    except Exception as e:
        import traceback
        print(f"✗ Runtime test failed: {e}")
        print(f"Traceback: {traceback.format_exc()}")
        return False

    return True

def test_node_functionality():
    """Test node functionality"""
    print("\nTesting nodes...")

    try:
        from camle_edge.nodes import SplitTextNode, JoinNode
        from camle_edge.backends.null import NullBackend
        from camle_edge.agents import Agent

        # Test SplitTextNode
        splitter = SplitTextNode("split", chunk_size=50)
        text = "This is a test. " * 10
        result = splitter.run({"text": text})

        assert "chunks" in result
        assert "count" in result
        assert result["count"] > 1
        print("✓ SplitTextNode works")

        # Test JoinNode
        joiner = JoinNode("join")
        result = joiner.run({"items": ["item1", "item2", "item3"]})

        assert result["text"] == "item1\n\nitem2\n\nitem3"
        print("✓ JoinNode works")

    except Exception as e:
        print(f"✗ Node test failed: {e}")
        return False

    return True

def test_cli_functions():
    """Test CLI utility functions"""
    print("\nTesting CLI utilities...")

    try:
        from camle_edge.cli import parse_kv_params, create_backend

        # Test parameter parsing
        params = parse_kv_params(["key=value", "number=42", 'array=["a","b"]'])
        assert params["key"] == "value"
        assert params["number"] == 42
        assert params["array"] == ["a", "b"]
        print("✓ Parameter parsing works")

        # Test backend creation
        backend = create_backend("null")
        assert backend is not None
        print("✓ Backend creation works")

    except Exception as e:
        print(f"✗ CLI utilities test failed: {e}")
        return False

    return True

def main():
    """Run all verification tests"""
    print("🧪 Verifying camel-edge test suite setup")
    print("=" * 50)

    tests = [
        test_imports,
        test_basic_functionality,
        test_workflow_basic,
        test_runtime,
        test_node_functionality,
        test_cli_functions,
    ]

    passed = 0
    total = len(tests)

    for test in tests:
        if test():
            passed += 1
        else:
            print(f"\n❌ {test.__name__} failed")
            break

    print("\n" + "=" * 50)
    print(f"Results: {passed}/{total} tests passed")

    if passed == total:
        print("🎉 All verification tests passed!")
        print("The test suite is properly set up and ready to use.")
        print("\nTo run the full test suite:")
        print("  pip install pytest pytest-mock")
        print("  python -m pytest")
        print("  # or use the test runner:")
        print("  ./run_tests.py")
        return 0
    else:
        print("❌ Some tests failed. Please check the issues above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())