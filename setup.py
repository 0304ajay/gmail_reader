"""
Setup script for recruit-mail-ai package
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README file
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text(encoding='utf-8')

setup(
    name="recruit-mail-ai",
    version="0.1.0",
    author="Job Mail AI Team",
    author_email="support@recruit-mail-ai.com",
    description="Intelligent job application email assistant with AI-powered classification and insights",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/recruit-mail-ai",
    packages=find_packages(),
    include_package_data=True,
    package_data={
        "recruit_mail_ai": ["../templates/*.md"],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Communications :: Email",
        "Topic :: Office/Business",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
    ],
    python_requires=">=3.8",
    install_requires=[
        "google-auth>=2.0.0",
        "google-auth-oauthlib>=1.0.0",
        "google-auth-httplib2>=0.1.0",
        "google-api-python-client>=2.0.0",
        "groq>=0.4.0",
        "typer>=0.9.0",
        "rich>=13.0.0",
        "pydantic>=2.0.0",
        "jinja2>=3.0.0",
        "python-dateutil>=2.8.0",
        "email-validator>=2.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-asyncio>=0.21.0",
            "black>=23.0.0",
            "isort>=5.12.0",
            "flake8>=6.0.0",
            "mypy>=1.0.0",
            "pre-commit>=3.0.0",
        ]
    },
    entry_points={
        "console_scripts": [
            "recruit-mail=recruit_mail_ai.cli:main",
        ],
    },
    keywords="email job-search ai classification automation gmail recruitment",
    project_urls={
        "Bug Reports": "https://github.com/yourusername/recruit-mail-ai/issues",
        "Documentation": "https://github.com/yourusername/recruit-mail-ai#readme",
        "Source": "https://github.com/yourusername/recruit-mail-ai",
    },
)