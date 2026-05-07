"""
LLM-powered email classification for recruit-mail-ai

Uses Groq API with Llama models for intelligent email categorization.
"""

import json
import re
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict

try:
    from groq import Groq
except ImportError:
    print("Error: groq package not installed. Run: pip install groq")
    Groq = None

from .config import Config
from .email_reader import EmailData


@dataclass
class ClassificationResult:
    """Result of email classification"""
    category: str
    subcategory: str
    confidence: float
    company_name: str
    position_title: str
    contact_type: str  # recruiter, hr, hiring_manager, automated
    urgency_level: str  # high, medium, low
    action_required: bool
    sentiment: str  # positive, neutral, negative
    key_details: Dict[str, Any]
    reasoning: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class EmailClassifier:
    """LLM-powered email classifier for job applications"""

    # Classification categories and subcategories
    CATEGORIES = {
        "interview": {
            "subcategories": ["phone_screen", "technical", "panel", "final_round", "informal_chat"],
            "description": "Interview invitations or scheduling"
        },
        "rejection": {
            "subcategories": ["application_rejected", "post_interview", "position_filled", "not_qualified"],
            "description": "Rejection notifications"
        },
        "positive_signal": {
            "subcategories": ["moving_forward", "next_steps", "impressed", "interested"],
            "description": "Positive responses indicating progress"
        },
        "action_required": {
            "subcategories": ["documents_needed", "availability_request", "form_completion", "confirmation_needed"],
            "description": "Emails requiring immediate action"
        },
        "timeline_update": {
            "subcategories": ["decision_timeline", "delay_notification", "process_update"],
            "description": "Updates on hiring timeline or process"
        },
        "compensation": {
            "subcategories": ["salary_discussion", "benefits_info", "offer_details", "negotiation"],
            "description": "Compensation and benefits related emails"
        },
        "follow_up": {
            "subcategories": ["thank_you", "check_in", "additional_info", "clarification"],
            "description": "Follow-up communications"
        },
        "automated": {
            "subcategories": ["confirmation", "auto_reply", "system_notification"],
            "description": "Automated system messages"
        }
    }

    def __init__(self, config: Config):
        self.config = config
        self.client = None
        self._initialize_client()

    def _initialize_client(self) -> bool:
        """Initialize Groq client"""
        if not Groq:
            print("Error: Groq package not available")
            return False

        if not self.config.llm.api_key:
            print("Error: Groq API key not configured")
            return False

        try:
            self.client = Groq(api_key=self.config.llm.api_key)
            return True
        except Exception as e:
            print(f"Error initializing Groq client: {e}")
            return False

    def _extract_company_name(self, email: EmailData) -> str:
        """Extract company name from email"""
        # Try to extract from sender domain
        sender_domain = ""
        if "@" in email.sender:
            sender_domain = email.sender.split("@")[-1].lower()

        # Common patterns for company extraction
        company_patterns = [
            r"from\s+([A-Z][a-zA-Z\s&]+?)(?:\s+team|\s+careers|\s+hr)",
            r"([A-Z][a-zA-Z\s&]+?)\s+(?:recruiting|talent|careers)",
            r"at\s+([A-Z][a-zA-Z\s&]+?)[\s,]",
            r"with\s+([A-Z][a-zA-Z\s&]+?)[\s,]"
        ]

        text_to_search = f"{email.subject} {email.sender} {email.body[:500]}"

        for pattern in company_patterns:
            matches = re.findall(pattern, text_to_search)
            if matches:
                company = matches[0].strip()
                if len(company) > 2 and company.lower() not in ["the", "and", "for"]:
                    return company

        # Fallback: extract from domain
        if sender_domain:
            # Remove common TLDs and subdomains
            domain_clean = sender_domain.replace('.com', '').replace('.org', '').replace('.net', '')
            if '.' in domain_clean:
                domain_clean = domain_clean.split('.')[0]

            # Capitalize first letter
            if domain_clean and len(domain_clean) > 2:
                return domain_clean.capitalize()

        return "Unknown Company"

    def _extract_position_title(self, email: EmailData) -> str:
        """Extract job position title from email"""
        position_patterns = [
            r"(?:for the|for a|for our)\s+([a-zA-Z\s]+?)(?:\s+position|\s+role)",
            r"(?:position:|role:)\s*([a-zA-Z\s]+?)(?:\n|$|,)",
            r"([A-Z][a-zA-Z\s]+?)(?:\s+position|\s+role|\s+opportunity)",
            r"apply(?:ing)?\s+(?:for|to)\s+(?:the\s+)?([a-zA-Z\s]+?)(?:\s+at|\s+with)",
        ]

        text_to_search = f"{email.subject} {email.body[:800]}"

        for pattern in position_patterns:
            matches = re.findall(pattern, text_to_search, re.IGNORECASE)
            if matches:
                position = matches[0].strip()
                if len(position) > 3 and position.lower() not in ["job", "the", "our", "your"]:
                    return position.title()

        return "Unknown Position"

    def _create_classification_prompt(self, email: EmailData) -> str:
        """Create prompt for LLM classification"""
        categories_info = json.dumps(self.CATEGORIES, indent=2)

        prompt = f"""
You are an AI assistant specialized in classifying job application-related emails.

Analyze the following email and classify it according to the categories and subcategories provided below.

EMAIL TO CLASSIFY:
Subject: {email.subject}
From: {email.sender}
Date: {email.date}
Body: {email.body[:1500]}

CLASSIFICATION CATEGORIES:
{categories_info}

Please provide your analysis in the following JSON format:
{{
    "category": "one of the main categories (interview, rejection, positive_signal, etc.)",
    "subcategory": "specific subcategory from the chosen category",
    "confidence": 0.85,
    "company_name": "extracted company name",
    "position_title": "extracted job title/position",
    "contact_type": "recruiter|hr|hiring_manager|automated",
    "urgency_level": "high|medium|low",
    "action_required": true/false,
    "sentiment": "positive|neutral|negative",
    "key_details": {{
        "interview_date": "if interview scheduled, format: YYYY-MM-DD",
        "interview_time": "if time mentioned",
        "interview_type": "phone|video|onsite|technical",
        "salary_mentioned": "if salary/compensation mentioned",
        "deadline": "if any deadline mentioned",
        "next_step": "what the recipient should do next"
    }},
    "reasoning": "brief explanation of why you classified it this way"
}}

CLASSIFICATION RULES:
1. Focus on the main purpose/intent of the email
2. If multiple categories apply, choose the most important one
3. Set urgency to "high" if immediate action is needed (today/tomorrow)
4. Set action_required to true if the recipient needs to respond or do something
5. Extract specific dates, times, and actionable items when mentioned
6. Be conservative with confidence scores - use 0.9+ only when very certain

Respond with ONLY the JSON object, no additional text.
"""
        return prompt

    def classify_email(self, email: EmailData) -> ClassificationResult:
        """Classify a single email using LLM"""
        if not self.client:
            # Fallback classification if LLM not available
            return self._fallback_classification(email)

        try:
            prompt = self._create_classification_prompt(email)

            # Call Groq API
            response = self.client.chat.completions.create(
                model=self.config.llm.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=self.config.llm.temperature,
                max_tokens=self.config.llm.max_tokens
            )

            # Parse response
            response_text = response.choices[0].message.content.strip()

            # Extract JSON from response
            try:
                # Find JSON object in response
                json_start = response_text.find('{')
                json_end = response_text.rfind('}') + 1

                if json_start >= 0 and json_end > json_start:
                    json_text = response_text[json_start:json_end]
                    result_data = json.loads(json_text)
                else:
                    raise ValueError("No valid JSON found in response")

                # Create ClassificationResult
                return ClassificationResult(
                    category=result_data.get("category", "unknown"),
                    subcategory=result_data.get("subcategory", "general"),
                    confidence=float(result_data.get("confidence", 0.5)),
                    company_name=result_data.get("company_name", self._extract_company_name(email)),
                    position_title=result_data.get("position_title", self._extract_position_title(email)),
                    contact_type=result_data.get("contact_type", "unknown"),
                    urgency_level=result_data.get("urgency_level", "medium"),
                    action_required=bool(result_data.get("action_required", False)),
                    sentiment=result_data.get("sentiment", "neutral"),
                    key_details=result_data.get("key_details", {}),
                    reasoning=result_data.get("reasoning", "LLM classification")
                )

            except (json.JSONDecodeError, ValueError) as e:
                print(f"Error parsing LLM response: {e}")
                print(f"Response was: {response_text[:200]}...")
                return self._fallback_classification(email)

        except Exception as e:
            print(f"Error calling LLM API: {e}")
            return self._fallback_classification(email)

    def _fallback_classification(self, email: EmailData) -> ClassificationResult:
        """Fallback rule-based classification when LLM is unavailable"""
        subject_lower = email.subject.lower()
        body_lower = email.body.lower()
        sender_lower = email.sender.lower()

        text = f"{subject_lower} {body_lower} {sender_lower}"

        # Rule-based classification
        if any(word in text for word in ["interview", "schedule", "meet", "call", "zoom", "teams"]):
            category = "interview"
            subcategory = "phone_screen"
            sentiment = "positive"
            action_required = True
            urgency = "high"
        elif any(word in text for word in ["reject", "unfortunately", "not selected", "moving forward with other", "position has been filled"]):
            category = "rejection"
            subcategory = "application_rejected"
            sentiment = "negative"
            action_required = False
            urgency = "low"
        elif any(word in text for word in ["congratulations", "pleased", "excited", "next step", "moving forward"]):
            category = "positive_signal"
            subcategory = "moving_forward"
            sentiment = "positive"
            action_required = True
            urgency = "medium"
        elif any(word in text for word in ["please", "need", "required", "complete", "submit", "confirm"]):
            category = "action_required"
            subcategory = "documents_needed"
            sentiment = "neutral"
            action_required = True
            urgency = "high"
        elif any(word in text for word in ["salary", "compensation", "offer", "benefits", "package"]):
            category = "compensation"
            subcategory = "salary_discussion"
            sentiment = "positive"
            action_required = True
            urgency = "medium"
        else:
            category = "follow_up"
            subcategory = "general"
            sentiment = "neutral"
            action_required = False
            urgency = "low"

        return ClassificationResult(
            category=category,
            subcategory=subcategory,
            confidence=0.6,  # Lower confidence for rule-based
            company_name=self._extract_company_name(email),
            position_title=self._extract_position_title(email),
            contact_type="unknown",
            urgency_level=urgency,
            action_required=action_required,
            sentiment=sentiment,
            key_details={},
            reasoning="Rule-based fallback classification"
        )

    def classify_emails(self, emails: List[EmailData]) -> List[Tuple[EmailData, ClassificationResult]]:
        """Classify multiple emails"""
        results = []

        print(f"🤖 Classifying {len(emails)} emails with AI...")

        for i, email in enumerate(emails):
            try:
                classification = self.classify_email(email)
                results.append((email, classification))

                # Progress indicator
                if (i + 1) % 10 == 0 or i == len(emails) - 1:
                    print(f"   Classified {i + 1}/{len(emails)} emails...")

            except Exception as e:
                print(f"Error classifying email {email.message_id}: {e}")
                # Add fallback classification
                fallback = self._fallback_classification(email)
                results.append((email, fallback))

        print(f"✅ Email classification complete")
        return results

    def test_connection(self) -> bool:
        """Test LLM API connection"""
        if not self.client:
            if not self._initialize_client():
                return False

        try:
            # Simple test prompt
            response = self.client.chat.completions.create(
                model=self.config.llm.model,
                messages=[{"role": "user", "content": "Say 'Hello' if you can read this."}],
                max_tokens=10
            )

            result = response.choices[0].message.content.strip()
            if "hello" in result.lower():
                print(f"✅ LLM API connection successful ({self.config.llm.model})")
                return True
            else:
                print(f"❌ LLM API test failed: unexpected response")
                return False

        except Exception as e:
            print(f"❌ LLM API connection failed: {e}")
            return False


def create_classifier(config: Config = None) -> EmailClassifier:
    """Create and return an EmailClassifier instance"""
    if config is None:
        from .config import get_config
        config = get_config()

    return EmailClassifier(config)