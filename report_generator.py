"""
report_generator.py — Generate PDF interview reports using ReportLab
"""
import os
from datetime import datetime

REPORTS_DIR = os.path.join(os.path.dirname(__file__), 'static', 'reports')
os.makedirs(REPORTS_DIR, exist_ok=True)


def generate_pdf(report_data: dict, question_responses: list, username: str, email: str) -> str:
    """
    Generate a PDF report and return the saved file path.
    Falls back to a plain-text stub if ReportLab is not installed.
    """
    filename = f"{username.replace(' ', '_')}_interview_report.pdf"
    filepath = os.path.join(REPORTS_DIR, filename)

    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table,
            TableStyle, HRFlowable
        )
        from reportlab.lib.enums import TA_CENTER, TA_LEFT

        doc = SimpleDocTemplate(filepath, pagesize=A4,
                                leftMargin=2*cm, rightMargin=2*cm,
                                topMargin=2*cm, bottomMargin=2*cm)
        styles = getSampleStyleSheet()
        story = []

        # ── Colour palette ──
        DARK     = colors.HexColor('#0d1220')
        CYAN     = colors.HexColor('#22d3ee')
        GREEN    = colors.HexColor('#10b981')
        AMBER    = colors.HexColor('#f59e0b')
        RED      = colors.HexColor('#ef4444')
        LIGHT_BG = colors.HexColor('#f0f9ff')
        MID_GRAY = colors.HexColor('#6b7a95')

        def score_color(v):
            if v >= 70: return GREEN
            if v >= 50: return AMBER
            return RED

        # ── Custom styles ──
        title_style = ParagraphStyle('Title', fontSize=24, textColor=DARK,
                                     fontName='Helvetica-Bold', alignment=TA_CENTER, spaceAfter=4)
        subtitle_style = ParagraphStyle('Sub', fontSize=11, textColor=MID_GRAY,
                                        alignment=TA_CENTER, spaceAfter=20)
        section_style = ParagraphStyle('Section', fontSize=13, textColor=CYAN,
                                       fontName='Helvetica-Bold', spaceBefore=14, spaceAfter=6)
        body_style = ParagraphStyle('Body', fontSize=10, textColor=DARK,
                                    leading=15, spaceAfter=4)
        tip_style = ParagraphStyle('Tip', fontSize=10, textColor=DARK,
                                   leftIndent=12, leading=14, spaceAfter=3)

        # ── Header ──
        story.append(Paragraph("🎯 AI Interview Analysis Report", title_style))
        story.append(Paragraph("Powered by InterviewIQ", subtitle_style))
        story.append(HRFlowable(width="100%", thickness=2, color=CYAN, spaceAfter=16))

        # ── Candidate info ──
        story.append(Paragraph("Candidate Information", section_style))
        info_data = [
            ["Name", username],
            ["Email", email],
            ["Interview Date", report_data.get('interview_date', datetime.now().strftime('%Y-%m-%d %H:%M'))],
            ["Questions Answered", str(len(question_responses))],
        ]
        info_table = Table(info_data, colWidths=[4*cm, 13*cm])
        info_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (0,-1), LIGHT_BG),
            ('TEXTCOLOR',  (0,0), (0,-1), DARK),
            ('FONTNAME',   (0,0), (0,-1), 'Helvetica-Bold'),
            ('FONTSIZE',   (0,0), (-1,-1), 10),
            ('ROWBACKGROUNDS', (0,0), (-1,-1), [colors.white, LIGHT_BG]),
            ('GRID',       (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('PADDING',    (0,0), (-1,-1), 8),
        ]))
        story.append(info_table)
        story.append(Spacer(1, 14))

        # ── Performance scores ──
        story.append(Paragraph("Performance Scores", section_style))
        scores = [
            ("Eye Contact",       report_data.get('eye_contact_score', 0)),
            ("Confidence",        report_data.get('confidence_score', 0)),
            ("Speech Clarity",    report_data.get('speech_score', 0)),
            ("Answer Quality",    report_data.get('answer_quality', 0)),
            ("Facial Expression", report_data.get('facial_score', 0)),
            ("Overall Score",     report_data.get('overall_score', 0)),
        ]
        score_rows = [["Metric", "Score", "Rating"]]
        for label, val in scores:
            rating = "Good ✓" if val >= 70 else "Average" if val >= 50 else "Needs Work"
            score_rows.append([label, f"{val:.1f}%", rating])

        s_table = Table(score_rows, colWidths=[7*cm, 4*cm, 6*cm])
        style_cmds = [
            ('BACKGROUND', (0,0), (-1,0), DARK),
            ('TEXTCOLOR',  (0,0), (-1,0), colors.white),
            ('FONTNAME',   (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE',   (0,0), (-1,-1), 10),
            ('GRID',       (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('PADDING',    (0,0), (-1,-1), 8),
            ('ROWBACKGROUNDS', (1,0), (-1,-1), [colors.white, LIGHT_BG]),
        ]
        for i, (_, val) in enumerate(scores, start=1):
            c = score_color(val)
            style_cmds += [
                ('TEXTCOLOR',  (1,i), (1,i), c),
                ('FONTNAME',   (1,i), (1,i), 'Helvetica-Bold'),
                ('TEXTCOLOR',  (2,i), (2,i), c),
            ]
        s_table.setStyle(TableStyle(style_cmds))
        story.append(s_table)
        story.append(Spacer(1, 14))

        # ── Per-question breakdown ──
        story.append(Paragraph("Question-by-Question Analysis", section_style))
        for qr in question_responses:
            story.append(Paragraph(
                f"<b>Q{qr['question_idx']+1}:</b> {qr['question_text']}", body_style))
            resp = qr.get('response_text', 'No Response')
            if qr.get('no_response'):
                story.append(Paragraph(
                    "⚠ Candidate did not provide a response for this question.", 
                    ParagraphStyle('warn', fontSize=10, textColor=RED, leftIndent=12)))
            else:
                story.append(Paragraph(f"<i>Response:</i> {resp}", tip_style))
            rel = qr.get('relevance_score', 0)
            rel_color = "green" if rel >= 60 else "orange" if rel >= 35 else "red"
            story.append(Paragraph(
                f"Relevance Score: <font color='{rel_color}'><b>{rel:.0f}%</b></font>", tip_style))
            story.append(Spacer(1, 6))

        # ── Feedback ──
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#e2e8f0'), spaceAfter=10))
        story.append(Paragraph("Feedback & Improvement Tips", section_style))

        tips_raw        = report_data.get('tips', '')
        improvements_raw = report_data.get('improvements', '')
        tips        = [t for t in tips_raw.split('|') if t.strip()]
        improvements = [t for t in improvements_raw.split('|') if t.strip()]

        if tips:
            story.append(Paragraph("<b>✅ Strengths:</b>", body_style))
            for t in tips:
                story.append(Paragraph(f"• {t}", tip_style))
        if improvements:
            story.append(Paragraph("<b>💡 Areas to Improve:</b>", body_style))
            for t in improvements:
                story.append(Paragraph(f"• {t}", tip_style))

        # ── Footer ──
        story.append(Spacer(1, 20))
        story.append(HRFlowable(width="100%", thickness=1, color=CYAN))
        story.append(Paragraph(
            f"Generated by InterviewIQ · {datetime.now().strftime('%d %B %Y, %H:%M')}",
            ParagraphStyle('footer', fontSize=8, textColor=MID_GRAY, alignment=TA_CENTER, spaceBefore=8)
        ))

        doc.build(story)
        return filepath

    except ImportError:
        # ReportLab not installed — write a plain text file
        txt_path = filepath.replace('.pdf', '.txt')
        with open(txt_path, 'w') as f:
            f.write(f"AI Interview Analysis Report\n{'='*40}\n")
            f.write(f"Candidate: {username} ({email})\n")
            f.write(f"Date: {report_data.get('interview_date','')}\n\n")
            f.write("SCORES\n------\n")
            for k, v in [
                ('Eye Contact', report_data.get('eye_contact_score',0)),
                ('Confidence',  report_data.get('confidence_score',0)),
                ('Speech',      report_data.get('speech_score',0)),
                ('Answer',      report_data.get('answer_quality',0)),
                ('Overall',     report_data.get('overall_score',0)),
            ]:
                f.write(f"{k}: {v:.1f}%\n")
            f.write("\nTRANSCRIPT\n----------\n")
            for qr in question_responses:
                f.write(f"Q{qr['question_idx']+1}: {qr['question_text']}\n")
                f.write(f"A: {qr.get('response_text','No Response')}\n\n")
        return txt_path
