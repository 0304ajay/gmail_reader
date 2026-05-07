#!/usr/bin/env python3
"""
Publishing script for recruit-mail-ai

Automates the process of building and publishing to PyPI.
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path


def run_command(command, description):
    """Run a shell command and handle errors"""
    print(f"\n🔧 {description}")
    print(f"Running: {command}")

    try:
        result = subprocess.run(
            command,
            shell=True,
            check=True,
            capture_output=True,
            text=True
        )
        print("✅ Success!")
        if result.stdout:
            print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed: {e}")
        if e.stdout:
            print("STDOUT:", e.stdout)
        if e.stderr:
            print("STDERR:", e.stderr)
        return False


def check_prerequisites():
    """Check if required tools are installed"""
    print("🔍 Checking prerequisites...")

    required_tools = ["python", "pip"]
    for tool in required_tools:
        if not shutil.which(tool):
            print(f"❌ {tool} not found in PATH")
            return False
        else:
            print(f"✅ {tool} found")

    return True


def install_build_tools():
    """Install required build tools"""
    return run_command(
        "pip install --upgrade build twine",
        "Installing build tools (build, twine)"
    )


def clean_previous_builds():
    """Clean previous build artifacts"""
    print("\n🧹 Cleaning previous builds...")

    dirs_to_clean = ["build", "dist", "*.egg-info"]
    for pattern in dirs_to_clean:
        for path in Path(".").glob(pattern):
            if path.is_dir():
                shutil.rmtree(path)
                print(f"Removed directory: {path}")
            elif path.is_file():
                path.unlink()
                print(f"Removed file: {path}")


def run_tests():
    """Run tests before building"""
    print("\n🧪 Running tests...")
    return run_command("python test_installation.py", "Running installation tests")


def build_package():
    """Build the package"""
    return run_command("python -m build", "Building package")


def check_built_files():
    """Check that build files were created"""
    print("\n📦 Checking built files...")

    dist_dir = Path("dist")
    if not dist_dir.exists():
        print("❌ dist/ directory not found")
        return False

    files = list(dist_dir.glob("*"))
    if not files:
        print("❌ No files found in dist/")
        return False

    for file in files:
        print(f"✅ Found: {file}")

    return True


def upload_to_testpypi():
    """Upload to TestPyPI"""
    print("\n🧪 Uploading to TestPyPI...")
    print("You'll need your TestPyPI credentials.")
    print("Create account at: https://test.pypi.org/")

    return run_command(
        "python -m twine upload --repository testpypi dist/*",
        "Uploading to TestPyPI"
    )


def upload_to_pypi():
    """Upload to real PyPI"""
    print("\n🚀 Uploading to PyPI...")
    print("You'll need your PyPI credentials.")
    print("Create account at: https://pypi.org/")

    confirm = input("\n⚠️  Are you sure you want to publish to PyPI? (yes/no): ")
    if confirm.lower() != 'yes':
        print("❌ Publication cancelled")
        return False

    return run_command(
        "python -m twine upload dist/*",
        "Uploading to PyPI"
    )


def main():
    """Main publishing workflow"""
    print("📦 recruit-mail-ai Publishing Script")
    print("=" * 50)

    # Check prerequisites
    if not check_prerequisites():
        print("❌ Prerequisites check failed")
        return False

    # Install build tools
    if not install_build_tools():
        print("❌ Failed to install build tools")
        return False

    # Clean previous builds
    clean_previous_builds()

    # Run tests
    if not run_tests():
        print("⚠️  Tests failed, but continuing...")

    # Build package
    if not build_package():
        print("❌ Package build failed")
        return False

    # Check built files
    if not check_built_files():
        print("❌ Built files check failed")
        return False

    print("\n🎉 Package built successfully!")
    print("\nNext steps:")
    print("1. Test on TestPyPI first (recommended)")
    print("2. Publish to real PyPI")

    # Ask what to do next
    choice = input("\nWhat would you like to do?\n1. Upload to TestPyPI\n2. Upload to PyPI\n3. Exit\nChoice (1/2/3): ")

    if choice == "1":
        if upload_to_testpypi():
            print("\n✅ Successfully uploaded to TestPyPI!")
            print("Test installation with:")
            print("pip install --index-url https://test.pypi.org/simple/ recruit-mail-ai")
        else:
            print("❌ TestPyPI upload failed")

    elif choice == "2":
        if upload_to_pypi():
            print("\n🎉 Successfully published to PyPI!")
            print("Users can now install with:")
            print("pip install recruit-mail-ai")
        else:
            print("❌ PyPI upload failed")

    elif choice == "3":
        print("👋 Exiting without publishing")

    else:
        print("❌ Invalid choice")

    return True


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Publishing cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)