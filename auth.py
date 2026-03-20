"""
auth.py — Authentication helpers and decorators
"""
from functools import wraps
from flask import session, redirect, url_for, flash


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def hr_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('login'))
        if session.get('role') != 'hr':
            flash('HR access only.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated


def login_user(user_dict):
    session['user_id']  = user_dict['user_id']
    session['username'] = user_dict['username']
    session['email']    = user_dict['email']
    session['role']     = user_dict['role']


def logout_user():
    session.clear()
