#!/usr/bin/env python3
"""
Test runner script for camel-edge
"""

import sys
import os
import subprocess
import argparse
from pathlib import Path


def run_command(cmd, cwd=None):
    """Run a command and return the result"""
    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=cwd)
    return result.returncode


def main():
    parser = argparse.ArgumentParser(description="Run tests for camel-edge")
    parser.add_argument("--unit", action="store_true", help="Run only unit tests")
    parser.add_argument("--integration", action="store_true", help="Run only integration tests")
    parser.add_argument("--coverage", action="store_true", help="Run with coverage")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--parallel", "-n", type=int, help="Number of parallel processes")
    parser.add_argument("--quick", action="store_true", help="Skip slow tests")
    parser.add_argument("--report", action="store_true", help="Generate HTML coverage report")

    args = parser.parse_args()

    # Build pytest command
    cmd = ["python3", "-m", "pytest"]

    # Add test selection
    if args.unit:
        cmd.append("tests/unit")
    elif args.integration:
        cmd.append("tests/integration")
    else:
        cmd.append("tests")

    # Add coverage if requested
    if args.coverage:
        cmd.extend(["--cov=camle_edge", "--cov-report=term-missing"])
        if args.report:
            cmd.append("--cov-report=html")

    # Add verbosity
    if args.verbose:
        cmd.append("-vv")
    else:
        cmd.append("-v")

    # Add parallel execution
    if args.parallel:
        cmd.extend(["-n", str(args.parallel)])

    # Skip slow tests if requested
    if args.quick:
        cmd.extend(["-m", "not slow"])

    # Add additional options
    cmd.extend([
        "--tb=short",
        "--strict-markers",
        "--color=yes"
    ])

    # Ensure we're in the project root
    project_root = Path(__file__).parent
    os.chdir(project_root)

    print("🧪 Running camel-edge tests")
    print(f"📁 Working directory: {project_root}")
    print(f"🔧 Command: {' '.join(cmd)}")
    print()

    # Run the tests
    returncode = run_command(cmd)

    if returncode == 0:
        print("\n✅ All tests passed!")
        if args.coverage and args.report:
            print("📊 Coverage report generated in htmlcov/")
    else:
        print(f"\n❌ Tests failed with return code {returncode}")

    return returncode


if __name__ == "__main__":
    sys.exit(main())