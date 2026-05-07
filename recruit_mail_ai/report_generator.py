"""
Report generation for recruit-mail-ai

Creates intelligent reports from classified email data.
"""

import smtplib
from datetime import datetime, timedelta
from pathlib import Path

# Email functionality - make it optional
try:
    from email.mime.text import MimeText
    from email.mime.multipart import MimeMultipart
    EMAIL_AVAILABLE = True
except ImportError:
    EMAIL_AVAILABLE = False
    MimeText = None
    MimeMultipart = None
from typing import List, Dict, Any, Tuple, Optional
from collections import defaultdict, Counter
from statistics import mean

from jinja2 import Template, Environment, FileSystemLoader

from .config import Config
from .email_reader import EmailData
from .classifier import ClassificationResult


class ReportData:
    """Container for report data"""

    def __init__(self):
        self.urgent_actions = []
        self.interviews = {"count": 0, "items": []}
        self.salary_info = []
        self.hot_prospects = []
        self.active_recruiters = []
        self.rejections = {"count": 0, "items": [], "avg_time": "", "common_stage": "", "fastest_companies": [], "pattern_insight": ""}
        self.waiting_companies = {"count": 0, "items": []}
        self.positive_signals = []
        self.follow_up_recommendations = []
        self.immediate_actions = []
        self.strategy_recommendations = []
        self.focus_areas = []
        self.key_wins = []
        self.improvements = []
        self.next_steps = []
        self.stats = {}
        self.overall_status = "Analyzing..."


class ReportGenerator:
    """Generates comprehensive job hunt reports"""

    def __init__(self, config: Config):
        self.config = config
        self.template_dir = Path(__file__).parent.parent / "templates"

    def _calculate_time_ago(self, date: datetime) -> str:
        """Calculate human-readable time difference"""
        now = datetime.now()
        if date.tzinfo:
            from datetime import timezone
            now = now.replace(tzinfo=timezone.utc)

        diff = now - date

        if diff.days > 0:
            if diff.days == 1:
                return "1 day ago"
            return f"{diff.days} days ago"
        elif diff.seconds > 3600:
            hours = diff.seconds // 3600
            return f"{hours} hour{'s' if hours > 1 else ''} ago"
        elif diff.seconds > 60:
            minutes = diff.seconds // 60
            return f"{minutes} minute{'s' if minutes > 1 else ''} ago"
        else:
            return "just now"

    def _extract_urgent_actions(self, classified_emails: List[Tuple[EmailData, ClassificationResult]]) -> List[Dict[str, Any]]:
        """Extract urgent actions from classified emails"""
        urgent_actions = []

        for email, classification in classified_emails:
            if classification.urgency_level == "high" and classification.action_required:
                action = {
                    "company_name": classification.company_name,
                    "description": self._get_action_description(classification),
                    "sender": email.sender,
                    "time_ago": self._calculate_time_ago(email.date),
                    "next_step": classification.key_details.get("next_step", "Respond to email"),
                    "email_subject": email.subject
                }
                urgent_actions.append(action)

        # Sort by recency
        urgent_actions.sort(key=lambda x: x["time_ago"])
        return urgent_actions

    def _get_action_description(self, classification: ClassificationResult) -> str:
        """Generate action description based on classification"""
        if classification.category == "interview":
            return "Interview confirmation needed"
        elif classification.category == "action_required":
            if "document" in classification.subcategory:
                return "Documents required"
            elif "availability" in classification.subcategory:
                return "Availability confirmation needed"
            else:
                return "Action required"
        elif classification.category == "compensation":
            return "Salary expectations requested"
        else:
            return "Response needed"

    def _extract_interviews(self, classified_emails: List[Tuple[EmailData, ClassificationResult]]) -> Dict[str, Any]:
        """Extract interview information"""
        interviews = []

        for email, classification in classified_emails:
            if classification.category == "interview":
                interview_data = {
                    "company_name": classification.company_name,
                    "position_title": classification.position_title,
                    "date": classification.key_details.get("interview_date", "TBD"),
                    "time": classification.key_details.get("interview_time", "TBD"),
                    "interview_type": classification.key_details.get("interview_type", classification.subcategory.replace("_", " ").title()),
                    "prep_tip": self._get_prep_tip(classification.company_name, classification.subcategory)
                }
                interviews.append(interview_data)

        return {"count": len(interviews), "items": interviews}

    def _get_prep_tip(self, company_name: str, interview_type: str) -> str:
        """Generate interview preparation tips"""
        tips = {
            "phone_screen": f"Research {company_name}'s recent news and prepare elevator pitch",
            "technical": f"Review {company_name}'s tech stack and practice coding problems",
            "panel": f"Prepare questions for multiple interviewers at {company_name}",
            "final_round": f"Research {company_name}'s culture and prepare leadership examples",
            "informal_chat": f"Research {company_name}'s mission and prepare thoughtful questions"
        }
        return tips.get(interview_type, f"Research {company_name} and prepare relevant questions")

    def _extract_salary_info(self, classified_emails: List[Tuple[EmailData, ClassificationResult]]) -> List[Dict[str, Any]]:
        """Extract salary and compensation information"""
        salary_info = []

        for email, classification in classified_emails:
            if classification.category == "compensation":
                salary_data = {
                    "company_name": classification.company_name,
                    "details": classification.key_details.get("salary_mentioned", "Compensation discussion"),
                    "range": classification.key_details.get("salary_range"),
                    "benefits": classification.key_details.get("benefits_mentioned")
                }
                salary_info.append(salary_data)

        return salary_info

    def _analyze_response_patterns(self, classified_emails: List[Tuple[EmailData, ClassificationResult]]) -> Dict[str, Any]:
        """Analyze email response patterns and generate insights"""
        if not classified_emails:
            return {
                "total_emails": 0,
                "response_rate": "0",
                "responses": 0,
                "applications_tracked": 0,
                "avg_response_time": "N/A",
                "best_days": "N/A",
                "interview_rate": "0",
                "top_responders": "N/A",
                "active_applications": 0,
                "fastest_response": "N/A",
                "slowest_response": "N/A",
                "common_interview_type": "N/A"
            }

        # Count by day of week (for application timing analysis)
        day_counts = defaultdict(int)
        response_times = []
        companies = set()
        interviews = 0
        rejections = 0

        for email, classification in classified_emails:
            day_name = email.date.strftime('%A')
            day_counts[day_name] += 1
            companies.add(classification.company_name)

            if classification.category == "interview":
                interviews += 1
            elif classification.category == "rejection":
                rejections += 1

        # Find best application days
        best_days = sorted(day_counts.items(), key=lambda x: x[1], reverse=True)[:3]
        best_days_str = ", ".join([day for day, count in best_days])

        # Calculate rates
        total_emails = len(classified_emails)
        unique_companies = len(companies)
        interview_rate = round((interviews / total_emails * 100), 1) if total_emails > 0 else 0

        # Get most common interview type
        interview_types = [c.subcategory for _, c in classified_emails if c.category == "interview"]
        common_interview_type = Counter(interview_types).most_common(1)
        common_interview_type = common_interview_type[0][0].replace("_", " ").title() if common_interview_type else "N/A"

        return {
            "total_emails": total_emails,
            "response_rate": "N/A",  # Would need application tracking to calculate
            "responses": total_emails,
            "applications_tracked": unique_companies,
            "avg_response_time": "N/A",  # Would need application dates
            "best_days": best_days_str,
            "interview_rate": f"{interview_rate}",
            "top_responders": "N/A",  # Would need response time data
            "active_applications": unique_companies,
            "fastest_response": "N/A",
            "slowest_response": "N/A",
            "common_interview_type": common_interview_type
        }

    def _find_hot_prospects(self, classified_emails: List[Tuple[EmailData, ClassificationResult]]) -> List[Dict[str, Any]]:
        """Identify companies with strong positive signals"""
        company_signals = defaultdict(list)

        for email, classification in classified_emails:
            if classification.sentiment == "positive" or classification.category == "positive_signal":
                company_signals[classification.company_name].append(classification)

        hot_prospects = []
        for company, signals in company_signals.items():
            if len(signals) >= 2 or any(s.category == "positive_signal" for s in signals):
                latest_signal = max(signals, key=lambda x: classified_emails[[c[1] for c in classified_emails].index(x)][0].date)

                prospect = {
                    "company_name": company,
                    "interactions": len(signals),
                    "contact_name": "Unknown",  # Would need better parsing
                    "contact_type": latest_signal.contact_type,
                    "latest_signal": latest_signal.reasoning[:100] + "..." if len(latest_signal.reasoning) > 100 else latest_signal.reasoning,
                    "confidence": round(mean([s.confidence for s in signals]) * 100)
                }
                hot_prospects.append(prospect)

        return sorted(hot_prospects, key=lambda x: x["confidence"], reverse=True)[:5]

    def _analyze_rejections(self, classified_emails: List[Tuple[EmailData, ClassificationResult]]) -> Dict[str, Any]:
        """Analyze rejection patterns"""
        rejections = []

        for email, classification in classified_emails:
            if classification.category == "rejection":
                rejection = {
                    "company_name": classification.company_name,
                    "position_title": classification.position_title,
                    "applied_date": "Unknown",  # Would need application tracking
                    "response_time": self._calculate_time_ago(email.date),
                    "stage": classification.subcategory.replace("_", " ").title(),
                    "reason": classification.key_details.get("rejection_reason")
                }
                rejections.append(rejection)

        # Analysis
        if rejections:
            stages = [r["stage"] for r in rejections]
            common_stage = Counter(stages).most_common(1)[0][0] if stages else "N/A"
            pattern_insight = f"Most rejections occur at {common_stage} stage"
        else:
            common_stage = "N/A"
            pattern_insight = "No rejection pattern data available"

        return {
            "count": len(rejections),
            "items": rejections,
            "avg_time": "N/A",  # Would need application dates
            "common_stage": common_stage,
            "fastest_companies": "N/A",  # Would need response time data
            "pattern_insight": pattern_insight
        }

    def _find_waiting_companies(self, classified_emails: List[Tuple[EmailData, ClassificationResult]]) -> Dict[str, Any]:
        """Find companies we're waiting to hear back from"""
        # This would be better with application tracking
        # For now, identify companies with no recent updates
        company_last_contact = {}

        for email, classification in classified_emails:
            company = classification.company_name
            if company not in company_last_contact or email.date > company_last_contact[company]["date"]:
                company_last_contact[company] = {
                    "date": email.date,
                    "classification": classification
                }

        waiting = []
        now = datetime.now()

        for company, data in company_last_contact.items():
            last_contact = data["date"]
            classification = data["classification"]

            # If last contact was more than 3 days ago and not a rejection/interview
            if (now - last_contact).days > 3 and classification.category not in ["rejection", "interview"]:
                days_waiting = (now - last_contact).days

                waiting_item = {
                    "name": company,
                    "position": classification.position_title,
                    "applied_date": "Unknown",
                    "waiting_days": days_waiting,
                    "last_update": self._calculate_time_ago(last_contact),
                    "should_follow_up": days_waiting > 14  # Suggest follow-up after 2 weeks
                }
                waiting.append(waiting_item)

        # Sort by waiting time (longest first)
        waiting.sort(key=lambda x: x["waiting_days"], reverse=True)

        return {"count": len(waiting), "items": waiting}

    def _generate_recommendations(self, classified_emails: List[Tuple[EmailData, ClassificationResult]], report_data: ReportData) -> Tuple[List[str], List[str], List[str]]:
        """Generate actionable recommendations"""
        immediate_actions = []
        strategy_recommendations = []
        focus_areas = []

        # Immediate actions
        if report_data.urgent_actions:
            immediate_actions.append(f"Respond to {len(report_data.urgent_actions)} urgent emails")

        if report_data.interviews["count"] > 0:
            immediate_actions.append(f"Prepare for {report_data.interviews['count']} upcoming interviews")

        # Strategy recommendations
        total_emails = len(classified_emails)
        if total_emails < 10:
            strategy_recommendations.append("Consider increasing application volume for better opportunities")

        interview_count = len([1 for _, c in classified_emails if c.category == "interview"])
        if interview_count == 0:
            strategy_recommendations.append("Focus on improving application quality to get more interviews")

        rejection_count = len([1 for _, c in classified_emails if c.category == "rejection"])
        if rejection_count > interview_count * 2:
            strategy_recommendations.append("Review and optimize your resume and cover letters")

        # Focus areas
        if report_data.hot_prospects:
            focus_areas.append(f"Nurture relationships with {len(report_data.hot_prospects)} high-potential companies")

        if report_data.waiting_companies["count"] > 5:
            focus_areas.append("Consider following up with companies that haven't responded")

        if not report_data.salary_info:
            focus_areas.append("Start discussing compensation with progressing opportunities")

        return immediate_actions, strategy_recommendations, focus_areas
    
    
    def _generate_summary_insights(self, classified_emails: List[Tuple[EmailData, ClassificationResult]], report_data: ReportData) -> Tuple[str, List[str], List[str], List[str]]:
        """Generate overall summary and insights"""

        # Overall status
        if report_data.interviews["count"] > 0:
            overall_status = f"🔥 Active - {report_data.interviews['count']} interviews scheduled"
        elif report_data.hot_prospects:
            overall_status = f"📈 Promising - {len(report_data.hot_prospects)} strong prospects"
        elif report_data.urgent_actions:
            overall_status = f"⚡ Action needed - {len(report_data.urgent_actions)} urgent items"
        else:
            overall_status = "🔍 Searching - Keep applying and following up"

        # Key wins
        key_wins = []
        if report_data.interviews["count"] > 0:
            key_wins.append(f"Secured {report_data.interviews['count']} interview(s)")
        if report_data.hot_prospects:
            key_wins.append(f"Identified {len(report_data.hot_prospects)} promising opportunities")
        if len(report_data.salary_info) > 0:
            key_wins.append("Progressed to compensation discussions")
        if not key_wins:
            key_wins.append("Actively tracking job application progress")

        # Improvements
        improvements = []
        rejection_count = len([1 for _, c in classified_emails if c.category == "rejection"])
        total_count = len(classified_emails)

        if rejection_count / total_count > 0.7 if total_count > 0 else False:
            improvements.append("High rejection rate - consider targeting different roles/companies")

        if report_data.waiting_companies["count"] > 10:
            improvements.append("Many pending applications - consider more targeted approach")

        if not report_data.active_recruiters:
            improvements.append("Build relationships with recruiters in your field")

        # Next steps
        next_steps = []
        if report_data.urgent_actions:
            next_steps.append("Address all urgent action items today")
        if report_data.interviews["count"] > 0:
            next_steps.append("Complete interview preparation")
        next_steps.append("Continue applying to 5-10 new positions this week")
        next_steps.append("Follow up with companies after appropriate waiting periods")

        return overall_status, key_wins, improvements, next_steps

    def generate_report_data(self, classified_emails: List[Tuple[EmailData, ClassificationResult]], from_date: datetime, to_date: datetime) -> ReportData:
        """Generate comprehensive report data from classified emails"""
        report_data = ReportData()

        # Extract all sections
        report_data.urgent_actions = self._extract_urgent_actions(classified_emails)
        report_data.interviews = self._extract_interviews(classified_emails)
        report_data.salary_info = self._extract_salary_info(classified_emails)
        report_data.hot_prospects = self._find_hot_prospects(classified_emails)
        report_data.rejections = self._analyze_rejections(classified_emails)
        report_data.waiting_companies = self._find_waiting_companies(classified_emails)
        report_data.stats = self._analyze_response_patterns(classified_emails)

        # Generate recommendations
        immediate, strategy, focus = self._generate_recommendations(classified_emails, report_data)
        report_data.immediate_actions = immediate
        report_data.strategy_recommendations = strategy
        report_data.focus_areas = focus

        # Generate summary
        status, wins, improvements, next_steps = self._generate_summary_insights(classified_emails, report_data)
        report_data.overall_status = status
        report_data.key_wins = wins
        report_data.improvements = improvements
        report_data.next_steps = next_steps

        return report_data

    def generate_markdown_report(
        self,
        classified_emails: List[Tuple[EmailData, ClassificationResult]],
        from_date: datetime,
        to_date: datetime,
        output_path: Optional[Path] = None
    ) -> Path:
        """Generate markdown report"""

        # Generate report data
        report_data = self.generate_report_data(classified_emails, from_date, to_date)

        # Load template
        env = Environment(loader=FileSystemLoader(str(self.template_dir)))
        template = env.get_template('report_template.md')

        # Prepare template variables
        template_vars = {
            "report_date": datetime.now().strftime("%B %d, %Y"),
            "date_range": f"{from_date.strftime('%b %d')} - {to_date.strftime('%b %d, %Y')}",
            "urgent_count": len(report_data.urgent_actions),
            "urgent_actions": report_data.urgent_actions,
            "interviews": report_data.interviews,
            "salary_mentions": len(report_data.salary_info),
            "salary_info": report_data.salary_info,
            "stats": report_data.stats,
            "hot_prospects": report_data.hot_prospects,
            "active_recruiters": report_data.active_recruiters,
            "rejections": report_data.rejections,
            "waiting_companies": report_data.waiting_companies,
            "positive_signals": report_data.positive_signals,
            "follow_up_recommendations": report_data.follow_up_recommendations,
            "immediate_actions": report_data.immediate_actions,
            "strategy_recommendations": report_data.strategy_recommendations,
            "focus_areas": report_data.focus_areas,
            "key_wins": report_data.key_wins,
            "improvements": report_data.improvements,
            "next_steps": report_data.next_steps,
            "overall_status": report_data.overall_status,
            "generation_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "version": "0.1.0"
        }

        # Render template
        report_content = template.render(**template_vars)

        # Save to file
        if output_path is None:
            output_path = Path(f"job_report_{datetime.now().strftime('%Y-%m-%d')}.md")

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report_content)

        return output_path

    def send_email_report(
        self,
        classified_emails: List[Tuple[EmailData, ClassificationResult]],
        from_date: datetime,
        to_date: datetime,
        recipient_email: str
    ) -> bool:
        """Send report via email"""

        # Generate report data
        report_data = self.generate_report_data(classified_emails, from_date, to_date)

        # Create email content (simplified version of markdown report)
        subject = f"Job Hunt Report - {datetime.now().strftime('%B %d, %Y')}"

        body = f"""
Job Hunt Intelligence Report - {datetime.now().strftime('%B %d, %Y')}
Generated by recruit-mail-ai

URGENT ACTIONS ({len(report_data.urgent_actions)}):
"""

        for action in report_data.urgent_actions[:5]:  # Limit for email
            body += f"• {action['company_name']}: {action['description']}\n"

        body += f"""
INTERVIEWS SCHEDULED ({report_data.interviews['count']}):
"""
        for interview in report_data.interviews['items'][:5]:
            body += f"• {interview['company_name']} - {interview['date']} {interview['time']}\n"

        body += f"""
STATS:
• Total emails analyzed: {report_data.stats['total_emails']}
• Interview rate: {report_data.stats['interview_rate']}%
• Active applications: {report_data.stats['active_applications']}

HOT PROSPECTS ({len(report_data.hot_prospects)}):
"""
        for prospect in report_data.hot_prospects[:3]:
            body += f"• {prospect['company_name']} ({prospect['confidence']}% confidence)\n"

        body += f"""
OVERALL STATUS: {report_data.overall_status}

For the full detailed report, run: recruit-mail scan --output file

---
Generated by recruit-mail-ai v0.1.0
"""

        try:
            # For now, we'll just save the email content to a file
            # In the future, this can be enhanced with actual SMTP sending
            email_file = Path(f"email_report_{datetime.now().strftime('%Y-%m-%d')}.txt")
            with open(email_file, 'w', encoding='utf-8') as f:
                f.write(f"To: {recipient_email}\n")
                f.write(f"Subject: {subject}\n\n")
                f.write(body)

            print(f"📧 Email report saved to {email_file}")
            print("Note: To enable actual email sending, configure SMTP settings in your config.")
            return True

        except Exception as e:
            print(f"Error generating email report: {e}")
            return False


def create_report_generator(config: Config = None) -> ReportGenerator:
    """Create and return a ReportGenerator instance"""
    if config is None:
        from .config import get_config
        config = get_config()

    return ReportGenerator(config)