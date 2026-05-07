"""
Gmail API integration for recruit-mail-ai

Handles Gmail authentication, email fetching, and parsing.
"""

import base64
import json
import os
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from dateutil.parser import parse as parse_date

from .config import Config


class EmailData:
    """Container for email data"""

    def __init__(
        self,
        message_id: str,
        subject: str,
        sender: str,
        body: str,
        date: datetime,
        labels: List[str] = None,
        thread_id: str = None
    ):
        self.message_id = message_id
        self.subject = subject
        self.sender = sender
        self.body = body
        self.date = date
        self.labels = labels or []
        self.thread_id = thread_id

    def __repr__(self) -> str:
        return f"EmailData(subject='{self.subject[:50]}...', sender='{self.sender}', date={self.date.date()})"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            'message_id': self.message_id,
            'subject': self.subject,
            'sender': self.sender,
            'body': self.body,
            'date': self.date.isoformat(),
            'labels': self.labels,
            'thread_id': self.thread_id
        }


class GmailReader:
    """Gmail API client for reading emails"""

    def __init__(self, config: Config):
        self.config = config
        self.service = None
        self.creds = None

    def authenticate(self) -> bool:
        """Authenticate with Gmail API"""
        creds = None
        token_path = Path(self.config.gmail.token_path)

        # Load existing token
        if token_path.exists():
            creds = Credentials.from_authorized_user_file(
                str(token_path), self.config.gmail.scopes
            )

        # Refresh or get new token
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception as e:
                    print(f"Error refreshing token: {e}")
                    creds = None

            if not creds:
                credentials_path = Path(self.config.gmail.credentials_path)
                if not credentials_path.exists():
                    print(f"Error: Gmail credentials file not found at {credentials_path}")
                    print("Please run 'recruit-mail setup' to configure Gmail access.")
                    return False

                try:
                    flow = InstalledAppFlow.from_client_secrets_file(
                        str(credentials_path), self.config.gmail.scopes
                    )
                    creds = flow.run_local_server(port=0)
                except Exception as e:
                    print(f"Error during Gmail authentication: {e}")
                    return False

            # Save token for next run
            token_path.parent.mkdir(parents=True, exist_ok=True)
            with open(token_path, 'w') as token_file:
                token_file.write(creds.to_json())

        self.creds = creds

        try:
            self.service = build('gmail', 'v1', credentials=creds)
            return True
        except Exception as e:
            print(f"Error building Gmail service: {e}")
            return False

    def _decode_base64(self, data: str) -> str:
        """Decode base64 email content"""
        try:
            # Add padding if needed
            missing_padding = len(data) % 4
            if missing_padding:
                data += '=' * (4 - missing_padding)

            decoded_bytes = base64.urlsafe_b64decode(data)
            return decoded_bytes.decode('utf-8', errors='ignore')
        except Exception:
            return ""

    def _extract_email_body(self, payload: Dict[str, Any]) -> str:
        """Extract email body from Gmail API payload"""
        body_parts = []

        def extract_parts(part):
            if 'parts' in part:
                for subpart in part['parts']:
                    extract_parts(subpart)
            else:
                mime_type = part.get('mimeType', '')
                if mime_type in ['text/plain', 'text/html']:
                    body_data = part.get('body', {}).get('data', '')
                    if body_data:
                        decoded = self._decode_base64(body_data)
                        if decoded:
                            body_parts.append(decoded)

        extract_parts(payload)

        # Join all parts and clean up
        full_body = '\n'.join(body_parts)

        # Basic HTML cleanup
        if '<html>' in full_body.lower() or '<div>' in full_body.lower():
            # Remove HTML tags
            full_body = re.sub(r'<[^>]+>', ' ', full_body)
            # Clean up extra whitespace
            full_body = re.sub(r'\s+', ' ', full_body)

        return full_body.strip()

    def _extract_email_info(self, message: Dict[str, Any]) -> Optional[EmailData]:
        """Extract email information from Gmail API message"""
        try:
            headers = message['payload'].get('headers', [])

            # Extract headers
            subject = ""
            sender = ""
            date_str = ""

            for header in headers:
                name = header['name'].lower()
                if name == 'subject':
                    subject = header['value']
                elif name == 'from':
                    sender = header['value']
                elif name == 'date':
                    date_str = header['value']

            # Parse date
            try:
                date = parse_date(date_str)
            except Exception:
                date = datetime.now()

            # Extract body
            body = self._extract_email_body(message['payload'])

            # Get labels
            labels = message.get('labelIds', [])

            return EmailData(
                message_id=message['id'],
                subject=subject,
                sender=sender,
                body=body,
                date=date,
                labels=labels,
                thread_id=message.get('threadId')
            )

        except Exception as e:
            print(f"Error extracting email info: {e}")
            return None

    def _is_job_related_email(self, email: EmailData) -> bool:
        """Basic filter to identify job-related emails"""
        job_keywords = [
            'interview', 'application', 'position', 'job', 'role', 'career',
            'recruiter', 'hiring', 'hr', 'human resources', 'talent',
            'opportunity', 'candidate', 'resume', 'cv', 'apply', 'applied',
            'rejection', 'regret', 'unfortunately', 'thank you for your interest',
            'next steps', 'moving forward', 'schedule', 'phone screen',
            'technical interview', 'onsite', 'final round', 'offer',
            'compensation', 'salary', 'benefits', 'start date',
            'noreply@', 'careers@', 'jobs@', 'recruiting@', 'talent@'
        ]

        # Check subject and sender
        text_to_check = f"{email.subject} {email.sender} {email.body[:500]}".lower()

        # Look for job-related keywords
        for keyword in job_keywords:
            if keyword in text_to_check:
                return True

        # Check for common job board domains
        job_domains = [
            'linkedin.com', 'indeed.com', 'glassdoor.com', 'ziprecruiter.com',
            'monster.com', 'careerbuilder.com', 'dice.com', 'stackoverflow.com'
        ]

        for domain in job_domains:
            if domain in email.sender.lower():
                return True

        return False

    def fetch_emails(
        self,
        from_date: datetime,
        to_date: datetime = None,
        max_results: int = 500
    ) -> Tuple[List[EmailData], Dict[str, Any]]:
        """Fetch job-related emails from Gmail"""

        if not self.service:
            if not self.authenticate():
                return [], {"error": "Authentication failed"}

        if to_date is None:
            to_date = datetime.now()

        # Build search query
        from_str = from_date.strftime('%Y/%m/%d')
        to_str = to_date.strftime('%Y/%m/%d')
        query = f"after:{from_str} before:{to_str}"

        try:
            # Search for messages
            print(f"🔍 Searching emails from {from_str} to {to_str}...")

            results = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()

            messages = results.get('messages', [])

            if not messages:
                return [], {"total_found": 0, "job_related": 0}

            print(f"📧 Found {len(messages)} total emails, filtering for job-related content...")

            job_emails = []
            processed = 0

            for msg in messages:
                try:
                    # Get full message
                    full_message = self.service.users().messages().get(
                        userId='me',
                        id=msg['id'],
                        format='full'
                    ).execute()

                    # Extract email data
                    email_data = self._extract_email_info(full_message)

                    if email_data and self._is_job_related_email(email_data):
                        job_emails.append(email_data)

                    processed += 1

                    # Progress indicator
                    if processed % 50 == 0:
                        print(f"   Processed {processed}/{len(messages)} emails...")

                except Exception as e:
                    print(f"Error processing message {msg['id']}: {e}")
                    continue

            print(f"✅ Found {len(job_emails)} job-related emails")

            stats = {
                "total_found": len(messages),
                "job_related": len(job_emails),
                "date_range": f"{from_str} to {to_str}"
            }

            return job_emails, stats

        except HttpError as error:
            print(f"Gmail API error: {error}")
            return [], {"error": str(error)}
        except Exception as e:
            print(f"Unexpected error: {e}")
            return [], {"error": str(e)}

    def test_connection(self) -> bool:
        """Test Gmail API connection"""
        if not self.authenticate():
            return False

        try:
            # Try to get user profile
            profile = self.service.users().getProfile(userId='me').execute()
            email_address = profile.get('emailAddress')
            print(f"✅ Successfully connected to Gmail: {email_address}")
            return True
        except Exception as e:
            print(f"❌ Connection test failed: {e}")
            return False


def create_gmail_reader(config: Config = None) -> GmailReader:
    """Create and return a GmailReader instance"""
    if config is None:
        from .config import get_config
        config = get_config()

    return GmailReader(config)