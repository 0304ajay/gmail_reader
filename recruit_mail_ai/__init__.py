"""
recruit-mail-ai: Intelligent Job Application Email Assistant

Automate your job search email management with AI-powered classification and intelligent insights.
"""

__version__ = "0.1.0"
__author__ = "Job Mail AI Team"
__email__ = "support@recruit-mail-ai.com"

# Import core modules with error handling
try:
    from .config import Config
    from .email_reader import GmailReader
    from .classifier import EmailClassifier
    from .report_generator import ReportGenerator

    __all__ = [
        "Config",
        "GmailReader",
        "EmailClassifier",
        "ReportGenerator",
    ]
except ImportError as e:
    # If there are import issues, provide a helpful error message
    import sys
    print(f"Warning: Some modules failed to import: {e}")
    print("This might be due to missing dependencies. Run: pip install -r requirements.txt")

    # Import only what works
    try:
        from .config import Config
        __all__ = ["Config"]
    except ImportError:
        __all__ = []