"""
CoreCheck — Email & Report Service
Handles formatting mock interview evaluation reports into Markdown and HTML,
with support for SMTP email dispatch and copy/download fallbacks.
"""

import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime
from typing import Dict, Any, Optional


def compute_score_rank(score: float) -> Dict[str, str]:
    """
    Standard Score Rank calculation based on overall rubric score (0 - 10).
    """
    if score >= 9.0:
        return {
            "rank": "Production-Ready (Staff Level)",
            "tier": "Staff",
            "badge": "🟢 Staff",
            "summary": "Mastered architectural fundamentals, concurrency, and production trade-offs."
        }
    elif score >= 7.5:
        return {
            "rank": "Production-Ready (Senior Level)",
            "tier": "Senior",
            "badge": "🟢 Senior",
            "summary": "Demonstrated strong technical accuracy, good concept coverage, and clear trade-off awareness."
        }
    elif score >= 6.0:
        return {
            "rank": "Applied (Mid Level)",
            "tier": "Mid",
            "badge": "🟡 Mid",
            "summary": "Solid foundational knowledge. Benefit from deeper coverage of scaling bottlenecks and edge cases."
        }
    else:
        return {
            "rank": "Foundation (Developing)",
            "tier": "Foundation",
            "badge": "⚪ Foundation",
            "summary": "Core concepts are emerging. Review algorithm formulations, complexity analysis, and system constraints."
        }


class EmailService:
    def __init__(self):
        self.smtp_host = os.environ.get("SMTP_HOST", "").strip()
        self.smtp_port = int(os.environ.get("SMTP_PORT", "587"))
        self.smtp_user = os.environ.get("SMTP_USER", "").strip()
        self.smtp_pass = os.environ.get("SMTP_PASS", "").strip()
        self.sender = os.environ.get("SMTP_FROM", self.smtp_user or "corecheck@localhost").strip()

    def is_configured(self) -> bool:
        """Returns True if minimum SMTP settings are present in the environment."""
        return bool(self.smtp_host and self.smtp_user)

    def generate_markdown_report(self, mock: Dict[str, Any], session_id: str) -> str:
        """Generate a clean, structured Markdown report from mock interview results."""
        summary = mock.get("summary") or {}
        avg_score = summary.get("average_score", 0.0)
        rank_info = compute_score_rank(avg_score)
        completed_at = mock.get("completed_at") or datetime.now().isoformat()

        bd = summary.get("breakdown_averages", {})
        tech_acc = bd.get("technical_accuracy", avg_score)
        key_cov = bd.get("key_concepts_coverage", avg_score)
        tradeoffs = bd.get("tradeoffs_and_edge_cases", avg_score)
        clarity = bd.get("communication_clarity", avg_score)

        submissions = mock.get("submissions", [])
        questions = mock.get("questions", [])

        lines = [
            "# ✦ CoreCheck — Technical Interview Report",
            "",
            f"**Candidate Session:** `{session_id}`  ",
            f"**Evaluation Date:** {completed_at[:10]}  ",
            f"**Role Target:** {mock.get('role_target', 'Senior ML / Backend Engineer')}  ",
            "",
            "---",
            "",
            "## 🏆 Executive Summary",
            "",
            f"| Metric | Result |",
            f"| :--- | :--- |",
            f"| **Overall Score** | **{avg_score} / 10.0** |",
            f"| **Readiness Rank** | **{rank_info['rank']}** ({rank_info['badge']}) |",
            f"| **Questions Evaluated** | {len(submissions)} of {len(questions)} |",
            f"| **Passing Questions** | {summary.get('passed_count', len(submissions))} |",
            "",
            f"> *{rank_info['summary']}*",
            "",
            "### Rubric Breakdown Averages",
            f"- **Technical Accuracy:** `{tech_acc} / 10.0`",
            f"- **Key Concepts Coverage:** `{key_cov} / 10.0`",
            f"- **Trade-offs & Edge Cases:** `{tradeoffs} / 10.0`",
            f"- **Communication & Clarity:** `{clarity} / 10.0`",
            "",
            "---",
            "",
            "## 📋 Staged Question Details",
            ""
        ]

        for i, sub in enumerate(submissions):
            q_obj = questions[i] if i < len(questions) else {}
            ev = sub.get("evaluation") or {}
            ev_score = ev.get("overall_score", 0.0)
            q_rank = compute_score_rank(ev_score)

            lines.append(f"### Question {i + 1}: {q_obj.get('topic', 'Topic')} — {q_obj.get('difficulty', 'Level')}")
            lines.append(f"**Question:** {q_obj.get('question', '')}")
            lines.append("")
            lines.append(f"**Score:** `{ev_score} / 10.0` · **Verdict:** {ev.get('verdict', q_rank['rank'])}")
            lines.append("")
            lines.append(f"**Candidate Answer:**")
            lines.append(f"> {sub.get('user_answer', '').strip() or 'No answer provided.'}")
            lines.append("")

            strengths = ev.get("strengths", [])
            if strengths:
                lines.append("**Strengths:**")
                for s in strengths:
                    lines.append(f"- 🟢 {s}")
                lines.append("")

            missing = ev.get("missing_concepts", [])
            if missing:
                lines.append("**Missing Concepts & Gaps:**")
                for m in missing:
                    lines.append(f"- 🟠 {m}")
                lines.append("")

            follow_up = ev.get("follow_up_question")
            if follow_up:
                lines.append(f"**Recommended Follow-Up Drill:** *\"{follow_up}\"*")
                lines.append("")

            lines.append("---")
            lines.append("")

        lines.append("*Generated by CoreCheck Developer Interview Workspace.*")
        return "\n".join(lines)

    def generate_html_report(self, mock: Dict[str, Any], session_id: str) -> str:
        """Generate clean, email-compatible light-card HTML for Gmail, Outlook, and webmail."""
        summary = mock.get("summary") or {}
        avg_score = summary.get("average_score", 0.0)
        rank_info = compute_score_rank(avg_score)
        completed_at = (mock.get("completed_at") or datetime.now().isoformat())[:10]
        role_target = mock.get("role_target", "Senior ML / Backend Engineer")

        bd = summary.get("breakdown_averages", {})
        tech_acc = bd.get("technical_accuracy", avg_score)
        key_cov = bd.get("key_concepts_coverage", avg_score)
        tradeoffs = bd.get("tradeoffs_and_edge_cases", avg_score)
        clarity = bd.get("communication_clarity", avg_score)

        submissions = mock.get("submissions") or []
        questions = mock.get("questions") or []

        q_rows_html = []
        for i, sub in enumerate(submissions):
            q_obj = questions[i] if i < len(questions) else {}
            ev = sub.get("evaluation") or {}
            ev_score = ev.get("overall_score", 0.0)
            q_topic = q_obj.get("topic", f"Question {i+1}")
            q_diff = q_obj.get("difficulty", "Applied")
            q_text = (q_obj.get("question") or "")[:120] + ("..." if len(q_obj.get("question", "")) > 120 else "")
            q_verdict = ev.get("verdict", "Evaluated")
            
            score_color = "#047857" if ev_score >= 7.0 else ("#b45309" if ev_score >= 5.0 else "#b91c1c")

            q_rows_html.append(f"""
            <div style="background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 14px 16px; margin-bottom: 12px;">
              <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                <span style="font-size: 13px; font-weight: 700; color: #0f172a;">Q{i+1}: {q_topic} ({q_diff})</span>
                <span style="font-size: 13px; font-weight: 700; color: {score_color};">{ev_score} / 10.0 · {q_verdict}</span>
              </div>
              <p style="font-size: 12px; color: #475569; margin: 0 0 6px 0; line-height: 1.5;">{q_text}</p>
            </div>
            """)

        questions_section = "".join(q_rows_html)

        return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>CoreCheck Technical Interview Report</title>
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #f1f5f9; color: #0f172a; padding: 32px 16px; margin: 0; line-height: 1.6;">
  <div style="max-width: 620px; margin: 0 auto; background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 32px; box-shadow: 0 4px 16px rgba(15, 23, 42, 0.06);">
    
    <!-- Header -->
    <div style="border-bottom: 1px solid #e2e8f0; padding-bottom: 18px; margin-bottom: 22px;">
      <div style="font-size: 20px; font-weight: 800; color: #4338ca; letter-spacing: -0.02em;">✦ CoreCheck</div>
      <div style="font-size: 12px; color: #64748b; margin-top: 2px;">Developer Interview Workspace — Performance Report</div>
      <div style="font-size: 12px; color: #94a3b8; margin-top: 6px;">
        Candidate Session: <code style="background-color: #f1f5f9; color: #334155; padding: 2px 6px; border-radius: 4px; font-size: 11px;">{session_id[:8]}...</code> &nbsp;·&nbsp; Target Role: <strong>{role_target}</strong> &nbsp;·&nbsp; Date: {completed_at}
      </div>
    </div>
    
    <!-- Readiness Card -->
    <div style="background-color: #f8fafc; border: 1px solid #cbd5e1; border-left: 5px solid #10b981; border-radius: 8px; padding: 18px 20px; margin-bottom: 24px;">
      <div style="font-size: 11px; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.08em;">Readiness Rank</div>
      <div style="font-size: 22px; font-weight: 800; color: #0f172a; margin: 4px 0 2px 0;">{rank_info['rank']}</div>
      <div style="font-size: 16px; color: #047857; font-weight: 700;">Overall Average: {avg_score} / 10.0</div>
      <p style="font-size: 13px; color: #334155; margin: 8px 0 0 0; line-height: 1.5;">{rank_info['summary']}</p>
    </div>

    <!-- Rubric Breakdown Table -->
    <h3 style="color: #0f172a; font-size: 14px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 10px;">Rubric Breakdown</h3>
    <table style="width: 100%; border-collapse: collapse; font-size: 13px; margin-bottom: 24px;">
      <tr style="border-bottom: 1px solid #e2e8f0;">
        <td style="padding: 8px 0; color: #475569;">Technical Accuracy</td>
        <td style="padding: 8px 0; text-align: right; font-weight: 700; color: #0f172a;">{tech_acc} / 10.0</td>
      </tr>
      <tr style="border-bottom: 1px solid #e2e8f0;">
        <td style="padding: 8px 0; color: #475569;">Key Concepts Coverage</td>
        <td style="padding: 8px 0; text-align: right; font-weight: 700; color: #0f172a;">{key_cov} / 10.0</td>
      </tr>
      <tr style="border-bottom: 1px solid #e2e8f0;">
        <td style="padding: 8px 0; color: #475569;">Trade-offs & Edge Cases</td>
        <td style="padding: 8px 0; text-align: right; font-weight: 700; color: #0f172a;">{tradeoffs} / 10.0</td>
      </tr>
      <tr style="border-bottom: 1px solid #e2e8f0;">
        <td style="padding: 8px 0; color: #475569;">Communication Clarity</td>
        <td style="padding: 8px 0; text-align: right; font-weight: 700; color: #0f172a;">{clarity} / 10.0</td>
      </tr>
    </table>

    <!-- Staged Questions Summary -->
    {f'<h3 style="color: #0f172a; font-size: 14px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 12px;">Questions Evaluated</h3>' if questions_section else ''}
    {questions_section}

    <!-- Footer -->
    <div style="font-size: 12px; color: #94a3b8; margin-top: 28px; border-top: 1px solid #e2e8f0; padding-top: 14px; text-align: center;">
      Generated automatically by <strong>CoreCheck</strong> — Developer Interview Workspace.
    </div>
  </div>
</body>
</html>"""

    def send_report(
        self,
        recipient_email: str,
        mock_data: Dict[str, Any],
        session_id: str
    ) -> Dict[str, Any]:
        """
        Send the report to the candidate's email if SMTP is configured.
        Returns a dictionary with delivery status and fallbacks.
        """
        markdown_content = self.generate_markdown_report(mock_data, session_id)
        html_content = self.generate_html_report(mock_data, session_id)

        recipient_email = (recipient_email or "").strip()
        if not recipient_email:
            return {
                "sent": False,
                "reason": "NO_RECIPIENT",
                "message": "No email address provided. Report generated for copy or download.",
                "markdown": markdown_content,
                "html": html_content
            }

        if not self.is_configured():
            return {
                "sent": False,
                "reason": "SMTP_NOT_CONFIGURED",
                "message": "SMTP email credentials not configured in backend/.env. Use Copy or Download below.",
                "markdown": markdown_content,
                "html": html_content
            }

        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = f"CoreCheck Interview Report — {compute_score_rank(mock_data.get('summary', {}).get('average_score', 0.0))['rank']}"
            msg["From"] = self.sender
            msg["To"] = recipient_email

            part1 = MIMEText(markdown_content, "plain")
            part2 = MIMEText(html_content, "html")
            msg.attach(part1)
            msg.attach(part2)

            with smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=10) as server:
                if self.smtp_port in (587, 25):
                    server.starttls()
                if self.smtp_user and self.smtp_pass:
                    server.login(self.smtp_user, self.smtp_pass)
                server.sendmail(self.sender, [recipient_email], msg.as_string())

            return {
                "sent": True,
                "recipient": recipient_email,
                "message": f"Report sent to {recipient_email}!",
                "markdown": markdown_content,
                "html": html_content
            }
        except Exception as e:
            return {
                "sent": False,
                "reason": "DELIVERY_ERROR",
                "message": f"Could not deliver email: {str(e)}. Use Copy or Download below.",
                "markdown": markdown_content,
                "html": html_content
            }


# Singleton instance
email_service = EmailService()
