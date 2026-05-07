"""
Configuration management for recruit-mail-ai

Handles API credentials, user preferences, and application settings.
"""

import json
import os
from pathlib import Path
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, EmailStr
from email_validator import validate_email, EmailNotValidError


class GmailConfig(BaseModel):
    """Gmail API configuration"""
    credentials_path: Optional[str] = None
    token_path: Optional[str] = None
    scopes: list[str] = Field(default_factory=lambda: ['https://www.googleapis.com/auth/gmail.readonly'])


class LLMConfig(BaseModel):
    """LLM API configuration"""
    provider: str = "groq"  # groq, openai, anthropic
    api_key: Optional[str] = None
    model: str = "llama-3.1-8b-instant"  # Default Groq model
    max_tokens: int = 1000
    temperature: float = 0.1  # Low temperature for consistent classification


class ReportConfig(BaseModel):
    """Report generation configuration"""
    default_output_format: str = "file"  # file or email
    default_date_range_days: int = 30
    email_recipient: Optional[str] = None
    include_insights: bool = True
    include_salary_info: bool = True


class Config(BaseModel):
    """Main configuration class"""
    gmail: GmailConfig = Field(default_factory=GmailConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    report: ReportConfig = Field(default_factory=ReportConfig)
    config_dir: Path = Field(default_factory=lambda: Path.home() / '.recruit_mail_ai')

    class Config:
        arbitrary_types_allowed = True

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Ensure config directory exists
        self.config_dir.mkdir(exist_ok=True)

        # Set default paths if not provided
        if not self.gmail.credentials_path:
            self.gmail.credentials_path = str(self.config_dir / 'credentials.json')
        if not self.gmail.token_path:
            self.gmail.token_path = str(self.config_dir / 'token.json')

    @classmethod
    def load(cls, config_path: Optional[Path] = None) -> 'Config':
        """Load configuration from file or create default"""
        if config_path is None:
            config_path = Path.home() / '.recruit_mail_ai' / 'config.json'

        if config_path.exists():
            try:
                with open(config_path, 'r') as f:
                    data = json.load(f)
                return cls(**data)
            except (json.JSONDecodeError, ValueError) as e:
                print(f"Warning: Error loading config from {config_path}: {e}")
                print("Using default configuration.")

        return cls()

    def save(self, config_path: Optional[Path] = None) -> None:
        """Save configuration to file"""
        if config_path is None:
            config_path = self.config_dir / 'config.json'

        config_path.parent.mkdir(parents=True, exist_ok=True)

        with open(config_path, 'w') as f:
            json.dump(self.model_dump(), f, indent=2, default=str)

    def validate_gmail_setup(self) -> tuple[bool, str]:
        """Validate Gmail API setup"""
        credentials_path = Path(self.gmail.credentials_path)

        if not credentials_path.exists():
            return False, f"Gmail credentials file not found at {credentials_path}"

        try:
            with open(credentials_path, 'r') as f:
                creds_data = json.load(f)

            # Check for required keys in credentials
            if 'installed' in creds_data or 'web' in creds_data:
                return True, "Gmail credentials valid"
            else:
                return False, "Invalid Gmail credentials format"

        except (json.JSONDecodeError, FileNotFoundError) as e:
            return False, f"Error reading Gmail credentials: {e}"

    def validate_llm_setup(self) -> tuple[bool, str]:
        """Validate LLM API setup"""
        if not self.llm.api_key:
            return False, "LLM API key not configured"

        if len(self.llm.api_key.strip()) < 10:  # Basic validation
            return False, "LLM API key appears to be invalid"

        return True, "LLM configuration valid"

    def validate_email_recipient(self, email: str) -> tuple[bool, str]:
        """Validate email address format"""
        try:
            validate_email(email)
            return True, "Email address is valid"
        except EmailNotValidError as e:
            return False, f"Invalid email address: {e}"

    def setup_gmail_credentials(self, credentials_path: str) -> bool:
        """Set up Gmail credentials path"""
        path = Path(credentials_path)
        if not path.exists():
            print(f"Error: Credentials file not found at {credentials_path}")
            return False

        # Copy credentials to config directory
        dest_path = Path(self.gmail.credentials_path)
        dest_path.parent.mkdir(parents=True, exist_ok=True)

        import shutil
        shutil.copy2(credentials_path, dest_path)

        print(f"Gmail credentials set up at {dest_path}")
        return True

    def setup_llm_api_key(self, api_key: str) -> bool:
        """Set up LLM API key"""
        if len(api_key.strip()) < 10:
            print("Error: API key appears to be invalid (too short)")
            return False

        self.llm.api_key = api_key.strip()
        print("LLM API key configured successfully")
        return True

    def setup_report_email(self, email: str) -> bool:
        """Set up report email recipient"""
        is_valid, message = self.validate_email_recipient(email)
        if not is_valid:
            print(f"Error: {message}")
            return False

        self.report.email_recipient = email
        print(f"Report email set to {email}")
        return True

    def get_status(self) -> Dict[str, Any]:
        """Get configuration status"""
        gmail_valid, gmail_msg = self.validate_gmail_setup()
        llm_valid, llm_msg = self.validate_llm_setup()

        return {
            "gmail": {
                "configured": gmail_valid,
                "message": gmail_msg,
                "credentials_path": self.gmail.credentials_path
            },
            "llm": {
                "configured": llm_valid,
                "message": llm_msg,
                "provider": self.llm.provider,
                "model": self.llm.model
            },
            "report": {
                "default_format": self.report.default_output_format,
                "default_days": self.report.default_date_range_days,
                "email_recipient": self.report.email_recipient or "Not configured"
            }
        }

    def is_ready(self) -> bool:
        """Check if configuration is ready for use"""
        gmail_valid, _ = self.validate_gmail_setup()
        llm_valid, _ = self.validate_llm_setup()
        return gmail_valid and llm_valid


def get_config() -> Config:
    """Get the current configuration"""
    return Config.load()


def save_config(config: Config) -> None:
    """Save the configuration"""
    config.save()