```
# Installation Guide for recruit-mail-ai

## Quick Install (Recommended)

```bash
pip install recruit-mail-ai
```

## Development Install

1. **Clone the repository**:
```bash
git clone https://github.com/yourusername/recruit-mail-ai.git
cd recruit-mail-ai
```

2. **Create virtual environment** (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install in development mode**:
```bash
pip install -e .
```

Or install with development dependencies:
```bash
pip install -e .[dev]
```

## Prerequisites

### 1. Gmail API Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable the Gmail API
4. Go to "Credentials" → "Create Credentials" → "OAuth 2.0 Client ID"
5. Choose "Desktop Application"
6. Download the credentials JSON file

### 2. Groq API Key (Free)

1. Sign up at [Groq](https://groq.com/)
2. Go to API section
3. Generate a new API key
4. Keep it secure - you'll need it during setup

## First-Time Setup

After installation, run the setup command:

```bash
recruit-mail setup
```

This will guide you through:
- Gmail API credentials configuration
- Groq API key setup
- Email preferences (optional)

## Verify Installation

Test your setup:

```bash
recruit-mail status
```

## Quick Start

Run your first analysis:

```bash
recruit-mail scan
```

This will:
- Prompt for date range (default: last 30 days)
- Ask for output format (file or email)
- Analyze your job-related emails
- Generate an intelligent report

## Command Reference

- `recruit-mail setup` - Initial configuration
- `recruit-mail scan` - Analyze emails and generate report
- `recruit-mail status` - Check configuration status
- `recruit-mail --help` - Show all available commands

## Troubleshooting

### Gmail Authentication Issues

1. Make sure you've enabled Gmail API in Google Cloud Console
2. Check that your credentials.json file is valid
3. Try removing the token.json file and re-authenticating

### Groq API Issues

1. Verify your API key is correct
2. Check you have sufficient API quota
3. Try with a different model if needed

### Package Import Issues

Make sure you're in the correct virtual environment:
```bash
which python  # Should point to your venv
pip list | grep recruit-mail-ai  # Should show the package
```

### Need Help?

- 🐛 [Report bugs](https://github.com/yourusername/recruit-mail-ai/issues)
- 💬 [Ask questions](https://github.com/yourusername/recruit-mail-ai/discussions)
- 📧 Email: support@recruit-mail-ai.com

## Development

If you want to contribute:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

Run tests:
```bash
pytest
```

Format code:
```bash
black recruit_mail_ai/
isort recruit_mail_ai/
```

## Uninstall

```bash
pip uninstall recruit-mail-ai
```

This will remove the package but keep your configuration files in `~/.recruit_mail_ai/` for future use.
```