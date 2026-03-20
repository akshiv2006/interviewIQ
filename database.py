"""
database.py — SQLite database setup and helper functions
"""
import sqlite3
import os

DB_PATH = os.path.join('/tmp', 'interviewiq.db')


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()

    # Users table
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            username  TEXT    NOT NULL UNIQUE,
            email     TEXT    NOT NULL UNIQUE,
            password  TEXT    NOT NULL,
            role      TEXT    NOT NULL DEFAULT 'candidate',
            date_created TEXT DEFAULT (datetime('now'))
        )
    ''')

    # Reports table
    c.execute('''
        CREATE TABLE IF NOT EXISTS reports (
            report_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id          INTEGER NOT NULL,
            interview_date   TEXT    DEFAULT (datetime('now')),
            eye_contact_score   REAL DEFAULT 0,
            confidence_score    REAL DEFAULT 0,
            speech_score        REAL DEFAULT 0,
            answer_quality      REAL DEFAULT 0,
            facial_score        REAL DEFAULT 0,
            overall_score       REAL DEFAULT 0,
            sentiment           REAL DEFAULT 0,
            keyword_relevance   REAL DEFAULT 0,
            filler_words        INTEGER DEFAULT 0,
            no_response_count   INTEGER DEFAULT 0,
            transcript       TEXT DEFAULT '',
            tips             TEXT DEFAULT '',
            improvements     TEXT DEFAULT '',
            pdf_path         TEXT DEFAULT '',
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    ''')

    # Question responses table (per-question breakdown)
    c.execute('''
        CREATE TABLE IF NOT EXISTS question_responses (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id     INTEGER NOT NULL,
            question_idx  INTEGER NOT NULL,
            question_text TEXT    NOT NULL,
            response_text TEXT    DEFAULT '',
            relevance_score REAL  DEFAULT 0,
            no_response   INTEGER DEFAULT 0,
            FOREIGN KEY (report_id) REFERENCES reports(report_id)
        )
    ''')

    # Create default HR account if not exists
    c.execute("SELECT * FROM users WHERE username='hr_admin'")
    if not c.fetchone():
        import hashlib
        pw = hashlib.sha256('hr@admin123'.encode()).hexdigest()
        c.execute(
            "INSERT INTO users (username, email, password, role) VALUES (?,?,?,?)",
            ('hr_admin', 'hr@company.com', pw, 'hr')
        )

    conn.commit()
    conn.close()
    print("✅ Database initialised at", DB_PATH)


# ── User helpers ──────────────────────────────────────────────────────────────

def create_user(username, email, password):
    import hashlib
    hashed = hashlib.sha256(password.encode()).hexdigest()
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO users (username, email, password) VALUES (?,?,?)",
            (username, email, hashed)
        )
        conn.commit()
        return True, "Account created successfully."
    except sqlite3.IntegrityError as e:
        if 'username' in str(e):
            return False, "Username already taken."
        return False, "Email already registered."
    finally:
        conn.close()


def verify_user(username, password):
    import hashlib
    hashed = hashlib.sha256(password.encode()).hexdigest()
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM users WHERE username=? AND password=?", (username, hashed)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_user_by_id(user_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM users WHERE user_id=?", (user_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


# ── Report helpers ─────────────────────────────────────────────────────────────

def save_report(user_id, scores, details, tips, improvements, transcripts, questions):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO reports
          (user_id, eye_contact_score, confidence_score, speech_score,
           answer_quality, facial_score, overall_score, sentiment,
           keyword_relevance, filler_words, no_response_count,
           transcript, tips, improvements)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    ''', (
        user_id,
        scores.get('eye_contact', 0),
        scores.get('confidence', 0),
        scores.get('speech_clarity', 0),
        scores.get('answer_quality', 0),
        scores.get('facial_expression', 0),
        scores.get('overall', 0),
        details.get('sentiment', 0),
        details.get('keyword_relevance', 0),
        details.get('total_filler_words', 0),
        details.get('no_response_count', 0),
        '\n---\n'.join(transcripts),
        '|'.join(tips),
        '|'.join(improvements),
    ))
    report_id = cur.lastrowid

    # Save per-question responses
    for i, (q, t) in enumerate(zip(questions, transcripts)):
        no_resp = 1 if (not t or t.strip() in ['', 'No Response', 'Unclear Response']) else 0
        relevance = _calc_relevance(t, i)
        cur.execute('''
            INSERT INTO question_responses
              (report_id, question_idx, question_text, response_text, relevance_score, no_response)
            VALUES (?,?,?,?,?,?)
        ''', (report_id, i, q, t or 'No Response', relevance, no_resp))

    conn.commit()
    conn.close()
    return report_id


def update_report_pdf(report_id, pdf_path):
    conn = get_db()
    conn.execute("UPDATE reports SET pdf_path=? WHERE report_id=?", (pdf_path, report_id))
    conn.commit()
    conn.close()


def get_report(report_id):
    conn = get_db()
    r = conn.execute(
        "SELECT r.*, u.username, u.email FROM reports r JOIN users u ON r.user_id=u.user_id WHERE r.report_id=?",
        (report_id,)
    ).fetchone()
    qs = conn.execute(
        "SELECT * FROM question_responses WHERE report_id=? ORDER BY question_idx",
        (report_id,)
    ).fetchall()
    conn.close()
    if not r:
        return None, []
    return dict(r), [dict(q) for q in qs]


def get_user_reports(user_id):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM reports WHERE user_id=? ORDER BY interview_date DESC",
        (user_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_reports():
    conn = get_db()
    rows = conn.execute('''
        SELECT r.*, u.username, u.email
        FROM reports r JOIN users u ON r.user_id=u.user_id
        ORDER BY r.interview_date DESC
    ''').fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Expected answer keywords ──────────────────────────────────────────────────

EXPECTED_KEYWORDS = {
    0: ["background", "education", "skills", "experience", "career", "studied", "worked"],
    1: ["strength", "analytical", "leadership", "communication", "problem", "team", "creative"],
    2: ["contribute", "value", "unique", "skills", "experience", "fit", "passionate"],
    3: ["challenge", "problem", "solution", "learned", "overcame", "result", "team"],
    4: ["goals", "grow", "career", "leadership", "contribute", "learn", "future"],
    5: ["motivate", "passion", "purpose", "achieve", "impact", "challenges", "growth"],
    6: ["calm", "prioritise", "deadline", "breathe", "plan", "focus", "communicate"],
}


def _calc_relevance(transcript: str, question_idx: int) -> float:
    if not transcript or transcript.strip() in ['No Response', 'Unclear Response', '']:
        return 0.0
    keywords = EXPECTED_KEYWORDS.get(question_idx, [])
    if not keywords:
        return 50.0
    text = transcript.lower()
    matched = sum(1 for kw in keywords if kw in text)
    return round((matched / len(keywords)) * 100, 1)
