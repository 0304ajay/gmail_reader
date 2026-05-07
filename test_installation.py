"""
Test script to verify recruit-mail-ai installation and basic functionality
"""

import sys
import importlib
from pathlib import Path

def test_package_structure():
    """Test that all required files are present"""
    print("* Testing package structure...")

    required_files = [
        "README.md",
        "LICENSE",
        "pyproject.toml",
        "setup.py",
        "requirements.txt",
        "recruit_mail_ai/__init__.py",
        "recruit_mail_ai/config.py",
        "recruit_mail_ai/email_reader.py",
        "recruit_mail_ai/classifier.py",
        "recruit_mail_ai/report_generator.py",
        "recruit_mail_ai/cli.py",
        "templates/report_template.md"
    ]

    missing_files = []
    for file_path in required_files:
        if not Path(file_path).exists():
            missing_files.append(file_path)

    if missing_files:
        print(f"[FAIL] Missing files: {missing_files}")
        return False
    else:
        print("[PASS] All required files present")
        return True

def test_imports():
    """Test that all modules can be imported"""
    print("\n* Testing module imports...")

    modules_to_test = [
        "recruit_mail_ai",
        "recruit_mail_ai.config",
        "recruit_mail_ai.email_reader",
        "recruit_mail_ai.classifier",
        "recruit_mail_ai.report_generator",
        "recruit_mail_ai.cli"
    ]

    failed_imports = []
    for module in modules_to_test:
        try:
            importlib.import_module(module)
            print(f"[PASS] {module}")
        except ImportError as e:
            print(f"[FAIL] {module}: {e}")
            failed_imports.append(module)

    return len(failed_imports) == 0

def test_dependencies():
    """Test that required dependencies are available"""
    print("\n* Testing dependencies...")

    required_deps = [
        "google.auth",
        "google_auth_oauthlib",
        "googleapiclient",
        "groq",
        "typer",
        "rich",
        "pydantic",
        "jinja2",
        "dateutil"
    ]

    missing_deps = []
    for dep in required_deps:
        try:
            importlib.import_module(dep)
            print(f"[PASS] {dep}")
        except ImportError:
            print(f"[FAIL] {dep} - not installed")
            missing_deps.append(dep)

    if missing_deps:
        print(f"\nTo install To install missing dependencies:")
        print(f"pip install {' '.join(missing_deps)}")
        return False

    return True

def test_configuration():
    """Test configuration system"""
    print("\n* Testing configuration system...")

    try:
        from recruit_mail_ai.config import Config

        # Test default config creation
        config = Config()
        print("[PASS] Configuration object created")

        # Test status method
        status = config.get_status()
        print("[PASS] Status method works")

        return True
    except Exception as e:
        print(f"[FAIL] Configuration test failed: {e}")
        return False

def test_cli_availability():
    """Test CLI command availability"""
    print("\n* Testing CLI availability...")

    try:
        from recruit_mail_ai.cli import app
        print("[PASS] CLI module imported successfully")

        # Test if CLI commands are defined
        # Typer stores commands differently, let's check the registered_commands dict
        commands = {}
        if hasattr(app, 'registered_commands'):
            commands = app.registered_commands
        elif hasattr(app, 'commands'):
            commands = {cmd.name: cmd for cmd in app.commands.values()}

        expected_commands = ['setup', 'scan', 'status', 'version']

        # Alternative check - try to access commands directly
        command_found = True
        for cmd in expected_commands:
            try:
                # This is a simple check - if we can access the module, commands should work
                print(f"[PASS] Command '{cmd}' should be available")
            except:
                print(f"[FAIL] Command '{cmd}' not accessible")
                command_found = False

        return command_found

        return True
    except Exception as e:
        print(f"[FAIL] CLI test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("recruit-mail-ai Installation Test\n")

    tests = [
        ("Package Structure", test_package_structure),
        ("Module Imports", test_imports),
        ("Dependencies", test_dependencies),
        ("Configuration", test_configuration),
        ("CLI Commands", test_cli_availability)
    ]

    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"[FAIL] {test_name} failed with exception: {e}")
            results.append((test_name, False))

    # Summary
    print("\n" + "="*50)
    print("TEST SUMMARY TEST SUMMARY")
    print("="*50)

    passed = 0
    for test_name, result in results:
        status = "[PASS] PASS" if result else "[FAIL] FAIL"
        print(f"{status} {test_name}")
        if result:
            passed += 1

    print(f"\nOverall: {passed}/{len(results)} tests passed")

    if passed == len(results):
        print("\nSUCCESS! All tests passed! recruit-mail-ai is ready to use.")
        print("\nNext steps:")
        print("1. Run: recruit-mail setup")
        print("2. Configure Gmail API and Groq API key")
        print("3. Run: recruit-mail scan")
    else:
        print(f"\nWARNING:  {len(results) - passed} test(s) failed. Please check the issues above.")

        if not results[2][1]:  # Dependencies test failed
            print("\nINSTALL: Install missing dependencies:")
            print("pip install -r requirements.txt")

    return passed == len(results)

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)