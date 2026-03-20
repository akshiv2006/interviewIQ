"""
app.py — InterviewIQ Flask Application (v2 — upgraded)
"""
import os
from flask import (Flask, render_template, request, jsonify,
                   session, redirect, url_for, flash, send_file)

from database       import init_db, create_user, verify_user, get_user_by_id
from database       import save_report, get_report, get_user_reports, get_all_reports
from database       import update_report_pdf, EXPECTED_KEYWORDS
from auth           import login_required, hr_required, login_user, logout_user
from analyzer       import analyze_interview
from scoring        import calculate_scores
from report_generator import generate_pdf

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'interviewiq-secret-2024')

with app.app_context():
    init_db()

QUESTIONS = [
    "Tell me about yourself and your background.",
    "What are your greatest strengths and how do they help you professionally?",
    "Why should we hire you over other candidates?",
    "Describe a challenging situation you handled and what you learned.",
    "Where do you see yourself in the next five years?",
    "What motivates you to perform your best at work?",
    "How do you handle pressure or stressful situations?",
]

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        user = verify_user(username, password)
        if user:
            login_user(user)
            flash(f"Welcome back, {user['username']}! 👋", 'success')
            if user['role'] == 'hr':
                return redirect(url_for('hr_dashboard'))
            return redirect(url_for('dashboard'))
        flash('Invalid username or password.', 'danger')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email    = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        confirm  = request.form.get('confirm_password', '').strip()
        if not all([username, email, password]):
            flash('All fields are required.', 'danger')
        elif password != confirm:
            flash('Passwords do not match.', 'danger')
        elif len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
        else:
            ok, msg = create_user(username, email, password)
            if ok:
                flash(msg + ' Please log in.', 'success')
                return redirect(url_for('login'))
            flash(msg, 'danger')
    return render_template('register.html')

@app.route('/logout')
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    reports = get_user_reports(session['user_id'])
    return render_template('dashboard.html', reports=reports)

@app.route('/interview')
@login_required
def interview():
    return render_template('interview.html', questions=QUESTIONS)

@app.route('/api/questions')
@login_required
def get_questions():
    return jsonify({"questions": QUESTIONS})

@app.route('/api/analyze', methods=['POST'])
@login_required
def analyze():
    data = request.get_json()
    transcript     = data.get('transcript', '')
    video_metrics  = data.get('video_metrics', {})
    audio_metrics  = data.get('audio_metrics', {})
    question_index = data.get('question_index', 0)
    duration       = data.get('duration', 0)

    no_response = (not transcript.strip()) or (duration < 2)
    if no_response:
        transcript    = 'No Response'
        video_metrics = {'eye_contact': 30, 'facial_confidence': 25, 'attention_score': 30}
        audio_metrics = {'speaking_confidence': 0, 'speech_clarity': 0, 'speaking_duration': 0}

    result = analyze_interview(transcript, video_metrics, audio_metrics, question_index)
    result['no_response'] = no_response
    result['transcript']  = transcript
    return jsonify(result)

@app.route('/api/final_report', methods=['POST'])
@login_required
def final_report():
    data         = request.get_json()
    analyses     = data.get('analyses', [])
    report       = calculate_scores(analyses)
    scores       = report.get('scores', {})
    details      = report.get('details', {})
    tips         = report.get('tips', [])
    improvements = report.get('improvements', [])
    transcripts  = report.get('transcripts', [])

    no_resp_count = sum(1 for a in analyses if a.get('no_response', False))
    details['no_response_count'] = no_resp_count

    report_id = save_report(
        user_id=session['user_id'],
        scores=scores, details=details,
        tips=tips, improvements=improvements,
        transcripts=transcripts,
        questions=QUESTIONS[:len(transcripts)],
    )

    user = get_user_by_id(session['user_id'])
    rdata, qresponses = get_report(report_id)
    try:
        pdf_path = generate_pdf(rdata, qresponses, user['username'], user['email'])
        update_report_pdf(report_id, pdf_path)
    except Exception as e:
        print(f"PDF error: {e}")

    report['report_id'] = report_id
    return jsonify(report)

@app.route('/report/<int:report_id>')
@login_required
def report(report_id):
    rdata, qresponses = get_report(report_id)
    if not rdata:
        flash('Report not found.', 'danger')
        return redirect(url_for('dashboard'))
    if rdata['user_id'] != session['user_id'] and session.get('role') != 'hr':
        flash('Access denied.', 'danger')
        return redirect(url_for('dashboard'))
    user = get_user_by_id(rdata['user_id'])
    tips = [t for t in rdata.get('tips', '').split('|') if t]
    improvements = [t for t in rdata.get('improvements', '').split('|') if t]
    return render_template('report.html', report=rdata, questions=qresponses,
                           tips=tips, improvements=improvements,
                           user=user, EXPECTED_KEYWORDS=EXPECTED_KEYWORDS)

@app.route('/report/<int:report_id>/download')
@login_required
def download_report(report_id):
    rdata, qresponses = get_report(report_id)
    if not rdata:
        flash('Report not found.', 'danger')
        return redirect(url_for('dashboard'))
    if rdata['user_id'] != session['user_id'] and session.get('role') != 'hr':
        flash('Access denied.', 'danger')
        return redirect(url_for('dashboard'))
    pdf_path = rdata.get('pdf_path', '')
    if not pdf_path or not os.path.exists(pdf_path):
        user = get_user_by_id(rdata['user_id'])
        try:
            pdf_path = generate_pdf(rdata, qresponses, user['username'], user['email'])
            update_report_pdf(report_id, pdf_path)
        except Exception as e:
            flash(f'PDF error: {e}', 'danger')
            return redirect(url_for('report', report_id=report_id))
    fname = os.path.basename(pdf_path)
    return send_file(pdf_path, as_attachment=True, download_name=fname)

@app.route('/hr')
@hr_required
def hr_dashboard():
    all_reports = get_all_reports()
    return render_template('hr_dashboard.html', reports=all_reports)

@app.route('/hr/candidate/<int:report_id>')
@hr_required
def hr_candidate(report_id):
    rdata, qresponses = get_report(report_id)
    if not rdata:
        flash('Report not found.', 'danger')
        return redirect(url_for('hr_dashboard'))
    user = get_user_by_id(rdata['user_id'])
    tips = [t for t in rdata.get('tips', '').split('|') if t]
    improvements = [t for t in rdata.get('improvements', '').split('|') if t]
    return render_template('report.html', report=rdata, questions=qresponses,
                           tips=tips, improvements=improvements,
                           user=user, EXPECTED_KEYWORDS=EXPECTED_KEYWORDS, hr_view=True)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
