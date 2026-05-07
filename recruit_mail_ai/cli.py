"""
Command Line Interface for recruit-mail-ai

Interactive CLI with smart defaults and user-friendly prompts.
"""

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.prompt import Prompt, IntPrompt, Confirm
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich import print as rprint

from . import __version__
from .config import Config, get_config, save_config
from .email_reader import create_gmail_reader
from .classifier import create_classifier
from .report_generator import create_report_generator

# Initialize CLI app and console
app = typer.Typer(
    name="recruit-mail",
    help="🤖 Intelligent job application email assistant with AI-powered classification",
    add_completion=False
)
console = Console()


def print_welcome():
    """Print welcome banner"""
    welcome_text = f"""
🤖 recruit-mail-ai v{__version__}
Intelligent Job Application Email Assistant

Stop drowning in job emails! Let AI organize your job hunt.
"""
    console.print(Panel(welcome_text, title="Welcome", border_style="blue"))


def print_error(message: str):
    """Print error message"""
    console.print(f"❌ [red]Error:[/red] {message}")


def print_success(message: str):
    """Print success message"""
    console.print(f"✅ [green]{message}[/green]")


def print_info(message: str):
    """Print info message"""
    console.print(f"ℹ️  [blue]{message}[/blue]")


@app.command()
def setup():
    """
    🛠️ Set up recruit-mail-ai configuration

    Configure Gmail API credentials and LLM API key for first-time use.
    """
    print_welcome()
    console.print("Let's set up your recruit-mail-ai configuration!\n")

    config = get_config()

    # Gmail setup
    console.print("📧 [bold]Gmail Configuration[/bold]")
    console.print("You need Gmail API credentials to read your emails.")
    console.print("Visit: https://console.cloud.google.com/apis/credentials")
    console.print("Create OAuth 2.0 credentials and download the JSON file.\n")

    credentials_path = Prompt.ask(
        "Enter path to your Gmail credentials.json file",
        default=config.gmail.credentials_path
    )

    if credentials_path and Path(credentials_path).exists():
        if config.setup_gmail_credentials(credentials_path):
            print_success("Gmail credentials configured!")
        else:
            print_error("Failed to configure Gmail credentials")
            raise typer.Exit(1)
    else:
        print_error(f"Credentials file not found: {credentials_path}")
        console.print("Please download your Gmail API credentials and try again.")
        raise typer.Exit(1)

    console.print()

    # LLM setup
    console.print("🤖 [bold]LLM Configuration[/bold]")
    console.print("We recommend Groq (free) for email classification.")
    console.print("Sign up at: https://groq.com/ to get your API key.\n")

    api_key = Prompt.ask("Enter your Groq API key", password=True)

    if api_key:
        if config.setup_llm_api_key(api_key):
            print_success("LLM API key configured!")
        else:
            print_error("Failed to configure LLM API key")
            raise typer.Exit(1)
    else:
        print_error("API key is required")
        raise typer.Exit(1)

    console.print()

    # Optional email recipient for reports
    console.print("📨 [bold]Report Email (Optional)[/bold]")
    setup_email = Confirm.ask("Do you want to set up email reports?", default=False)

    if setup_email:
        email = Prompt.ask("Enter your email for receiving reports")
        if email:
            config.setup_report_email(email)

    # Save configuration
    save_config(config)
    console.print()

    # Test connections
    console.print("🔍 [bold]Testing Configuration[/bold]")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        # Test Gmail
        task = progress.add_task("Testing Gmail connection...", total=None)
        gmail_reader = create_gmail_reader(config)
        gmail_ok = gmail_reader.test_connection()
        progress.remove_task(task)

        # Test LLM
        task = progress.add_task("Testing LLM connection...", total=None)
        classifier = create_classifier(config)
        llm_ok = classifier.test_connection()
        progress.remove_task(task)

    if gmail_ok and llm_ok:
        print_success("🎉 Setup complete! You're ready to use recruit-mail-ai.")
        console.print("\nTry running: [bold]recruit-mail scan[/bold]")
    else:
        print_error("Setup incomplete. Please check your configuration and try again.")
        raise typer.Exit(1)


@app.command()
def scan(
    output: Optional[str] = typer.Option(
        None,
        "--output",
        "-o",
        help="Output format: 'file' for markdown report or 'email' to send via email"
    ),
    days: Optional[int] = typer.Option(
        None,
        "--days",
        "-d",
        help="Number of days to analyze (overrides interactive prompt)"
    ),
    interactive: bool = typer.Option(
        False,
        "--interactive",
        "-i",
        help="Use interactive prompts for all options"
    )
):
    """
    🔍 Scan and analyze your job-related emails

    Analyzes your Gmail inbox for job application emails and generates an intelligent report.
    """
    print_welcome()

    # Load configuration
    config = get_config()

    # Check if setup is complete
    if not config.is_ready():
        print_error("Configuration incomplete. Run 'recruit-mail setup' first.")
        raise typer.Exit(1)

    # Interactive prompts or use defaults
    if interactive or (output is None and days is None):
        console.print("🔧 [bold]Configuration[/bold]\n")

        # Date range selection
        if days is None:
            console.print("📅 Select date range for email analysis:")
            console.print("   1. Last 7 days")
            console.print("   2. Last 30 days (default)")
            console.print("   3. Last 3 months")
            console.print("   4. Custom date range")

            choice = Prompt.ask(
                "Choose [1-4] or press Enter for default",
                default="2",
                choices=["1", "2", "3", "4", ""]
            )

            if choice == "1":
                days = 7
            elif choice == "3":
                days = 90
            elif choice == "4":
                days = IntPrompt.ask("Enter number of days to analyze", default=30)
            else:
                days = 30  # Default

        # Output format selection
        if output is None:
            console.print("\n📤 Select output format:")
            console.print("   1. Generate report file (README.md)")
            console.print("   2. Email report to you")

            output_choice = Prompt.ask(
                "Choose [1-2] or press Enter for file",
                default="1",
                choices=["1", "2", ""]
            )

            output = "file" if output_choice != "2" else "email"

        console.print()

    else:
        # Use provided options or defaults
        if days is None:
            days = config.report.default_date_range_days
        if output is None:
            output = config.report.default_output_format

    # Calculate date range
    to_date = datetime.now()
    from_date = to_date - timedelta(days=days)

    console.print(f"📅 Analyzing emails from {from_date.strftime('%Y-%m-%d')} to {to_date.strftime('%Y-%m-%d')}")
    console.print(f"📤 Output format: {output}")
    console.print()

    # Start processing
    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:

            # Step 1: Fetch emails
            task1 = progress.add_task("🔍 Connecting to Gmail and fetching emails...", total=None)
            gmail_reader = create_gmail_reader(config)
            emails, stats = gmail_reader.fetch_emails(from_date, to_date)
            progress.remove_task(task1)

            if not emails:
                console.print("📭 No job-related emails found in the specified date range.")
                if "error" in stats:
                    print_error(f"Gmail error: {stats['error']}")
                return

            print_success(f"Found {len(emails)} job-related emails")

            # Step 2: Classify emails
            task2 = progress.add_task("🤖 Classifying emails with AI...", total=None)
            classifier = create_classifier(config)
            classified_emails = classifier.classify_emails(emails)
            progress.remove_task(task2)

            print_success(f"Classified {len(classified_emails)} emails")

            # Step 3: Generate report
            task3 = progress.add_task("📊 Generating intelligence report...", total=None)
            report_generator = create_report_generator(config)

            if output == "email":
                if not config.report.email_recipient:
                    email_recipient = Prompt.ask("Enter email address to send report to")
                    config.report.email_recipient = email_recipient
                    save_config(config)
                else:
                    email_recipient = config.report.email_recipient

                success = report_generator.send_email_report(
                    classified_emails, from_date, to_date, email_recipient
                )
                progress.remove_task(task3)

                if success:
                    print_success(f"📧 Report sent to {email_recipient}")
                else:
                    print_error("Failed to send email report")

            else:  # file output
                report_path = report_generator.generate_markdown_report(
                    classified_emails, from_date, to_date
                )
                progress.remove_task(task3)

                print_success(f"📄 Report generated: {report_path}")

        # Show summary
        console.print("\n" + "="*50)
        console.print("📊 [bold]Analysis Summary[/bold]")

        summary_table = Table(show_header=False, box=None)
        summary_table.add_column("Metric", style="cyan")
        summary_table.add_column("Value", style="white")

        summary_table.add_row("📧 Total emails found", str(stats.get('total_found', 0)))
        summary_table.add_row("🎯 Job-related emails", str(len(emails)))
        summary_table.add_row("📅 Date range", stats.get('date_range', f"{days} days"))

        # Count categories
        category_counts = {}
        for _, classification in classified_emails:
            cat = classification.category
            category_counts[cat] = category_counts.get(cat, 0) + 1

        for category, count in sorted(category_counts.items()):
            emoji = {
                "interview": "📞",
                "rejection": "❌",
                "positive_signal": "✅",
                "action_required": "⚡",
                "compensation": "💰",
                "timeline_update": "⏰",
                "follow_up": "📝",
                "automated": "🤖"
            }.get(category, "📄")

            summary_table.add_row(f"{emoji} {category.replace('_', ' ').title()}", str(count))

        console.print(summary_table)
        console.print("="*50)

        if output == "file":
            console.print(f"\n📖 View your report: [bold]{report_path}[/bold]")

        console.print("\n🎉 Analysis complete! Good luck with your job search!")

    except KeyboardInterrupt:
        console.print("\n⚠️  Analysis cancelled by user")
        raise typer.Exit(1)
    except Exception as e:
        print_error(f"Analysis failed: {str(e)}")
        console.print("\n🔧 Try running 'recruit-mail setup' to reconfigure.")
        raise typer.Exit(1)


@app.command()
def status():
    """
    📊 Show current configuration status

    Display the current setup status and configuration details.
    """
    config = get_config()
    status_info = config.get_status()

    console.print("📊 [bold]recruit-mail-ai Configuration Status[/bold]\n")

    # Gmail status
    gmail_status = "✅" if status_info["gmail"]["configured"] else "❌"
    console.print(f"{gmail_status} [bold]Gmail:[/bold] {status_info['gmail']['message']}")
    if status_info["gmail"]["configured"]:
        console.print(f"   📁 Credentials: {status_info['gmail']['credentials_path']}")

    # LLM status
    llm_status = "✅" if status_info["llm"]["configured"] else "❌"
    console.print(f"{llm_status} [bold]LLM:[/bold] {status_info['llm']['message']}")
    if status_info["llm"]["configured"]:
        console.print(f"   🤖 Provider: {status_info['llm']['provider']}")
        console.print(f"   📦 Model: {status_info['llm']['model']}")

    # Report settings
    console.print(f"📊 [bold]Reports:[/bold]")
    console.print(f"   📤 Default format: {status_info['report']['default_format']}")
    console.print(f"   📅 Default range: {status_info['report']['default_days']} days")
    console.print(f"   📧 Email recipient: {status_info['report']['email_recipient']}")

    console.print()

    if config.is_ready():
        print_success("🎉 Configuration is complete! Run 'recruit-mail scan' to start.")
    else:
        print_error("⚠️  Configuration incomplete. Run 'recruit-mail setup' to configure.")


@app.command()
def version():
    """
    📖 Show version information
    """
    console.print(f"recruit-mail-ai version {__version__}")
    console.print("🤖 Intelligent job application email assistant")
    console.print("🌐 https://github.com/yourusername/recruit-mail-ai")


# Main entry point
def main():
    """Main CLI entry point"""
    app()


if __name__ == "__main__":
    main()