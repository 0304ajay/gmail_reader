"""
Demo script for recruit-mail-ai

Shows how to use the package programmatically.
"""

from datetime import datetime, timedelta
from recruit_mail_ai.config import Config
from recruit_mail_ai.email_reader import create_gmail_reader
from recruit_mail_ai.classifier import create_classifier
from recruit_mail_ai.report_generator import create_report_generator


def demo_basic_usage():
    """Demonstrate basic package usage"""
    print("🤖 recruit-mail-ai Demo\n")

    # Load configuration
    config = Config.load()
    print(f"✅ Configuration loaded")

    # Check if setup is complete
    if not config.is_ready():
        print("❌ Configuration incomplete. Run 'recruit-mail setup' first.")
        return

    # Create components
    gmail_reader = create_gmail_reader(config)
    classifier = create_classifier(config)
    report_generator = create_report_generator(config)

    print("✅ Components initialized")

    # Test connections
    print("\n🔍 Testing connections...")

    if gmail_reader.test_connection():
        print("✅ Gmail connection successful")
    else:
        print("❌ Gmail connection failed")
        return

    if classifier.test_connection():
        print("✅ LLM connection successful")
    else:
        print("❌ LLM connection failed")
        return

    # Fetch emails (last 7 days)
    print("\n📧 Fetching recent emails...")
    to_date = datetime.now()
    from_date = to_date - timedelta(days=7)

    emails, stats = gmail_reader.fetch_emails(from_date, to_date, max_results=10)
    print(f"✅ Found {len(emails)} job-related emails")

    if emails:
        # Classify a few emails
        print("\n🤖 Classifying emails...")
        classified_emails = classifier.classify_emails(emails[:5])  # Just first 5 for demo

        print("\n📊 Classification Results:")
        for email, classification in classified_emails:
            print(f"  • {classification.company_name}: {classification.category}")
            print(f"    Subject: {email.subject[:50]}...")
            print(f"    Confidence: {classification.confidence:.2f}")
            print()

        # Generate report
        print("📄 Generating demo report...")
        report_path = report_generator.generate_markdown_report(
            classified_emails, from_date, to_date
        )
        print(f"✅ Demo report saved to: {report_path}")

    else:
        print("ℹ️  No job-related emails found in the last 7 days")

    print("\n🎉 Demo complete!")


if __name__ == "__main__":
    demo_basic_usage()