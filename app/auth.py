# Feature: register, login and logout. The users table stores a hashed password, never the real one.
import functools

import psycopg2.errors
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from app.db import get_db
from app.forms import LoginForm, RegistrationForm

# a blueprint groups the routes of this feature; app/__init__.py registers it
bp = Blueprint('auth', __name__)


def is_safe_next(target):
    """Only allow a redirect to a page on this site (a path such as /search?genre=1)."""
    return bool(target) and target.startswith('/') and not target.startswith('//') and '\\' not in target


def login_required(view):
    """Decorator for pages that only a signed-in user may open."""
    @functools.wraps(view)
    def wrapped_view(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please sign in to continue.')
            if request.method != 'GET':
                # a form POST address cannot be opened again with GET, so there is nothing to return to
                return redirect(url_for('auth.login'))
            # remember the page that was asked for, so the user returns to it after signing in
            target = request.path + ('?' + request.query_string.decode() if request.query_string else '')
            return redirect(url_for('auth.login', next=target))
        return view(*args, **kwargs)
    return wrapped_view


# create an association for the URL /register, GET shows the form and POST receives it
@bp.route('/register', methods=['GET', 'POST'])
def register():
    # a user who is already logged in does not need to register
    if 'user_id' in session:
        return redirect(url_for('index'))

    form = RegistrationForm()

    # this is true when the form was submitted and every validator passed
    if form.validate_on_submit():
        username = form.username.data.strip()
        email = form.email.data.strip()

        conn = get_db()
        cur = conn.cursor()

        # check that the username and the email are not already used
        # (%s is used instead of joining strings because the text was typed by a user)
        cur.execute("select user_id from users where username = %s or email = %s", (username, email))
        existing = cur.fetchone()

        if existing is None:
            try:
                # insert the new user, the password is hashed first
                cur.execute("insert into users (username, email, password_hash) values (%s, %s, %s)",
                            (username, email, generate_password_hash(form.password.data)))
                conn.commit()
            except psycopg2.errors.UniqueViolation:
                # two people registered the same name at the same moment
                conn.rollback()
                existing = True
        cur.close()

        if existing is not None:
            flash('That username or email is already registered.')
            return render_template('register.html', title='Register', form=form)

        flash('Account created. Please sign in.')
        return redirect(url_for('auth.login'))

    return render_template('register.html', title='Register', form=form)


# create an association for the URL /login, GET shows the form and POST receives it
@bp.route('/login', methods=['GET', 'POST'])
def login():
    # a user who is already logged in does not need to log in again
    if 'user_id' in session:
        return redirect(url_for('index'))

    form = LoginForm()

    if form.validate_on_submit():
        username = form.username.data.strip()

        # find the user
        cur = get_db().cursor()
        cur.execute("select user_id, password_hash, role from users where username = %s", (username,))
        user = cur.fetchone()
        cur.close()

        # hash the password that was typed and compare it with the hashed password in the table
        if user is None or not check_password_hash(user[1], form.password.data):
            flash('Invalid username or password.')
            return redirect(url_for('auth.login'))

        # start a clean session, then remember who is logged in
        session.clear()
        session['user_id'] = user[0]
        session['username'] = username
        session['role'] = user[2]

        # if Remember Me was ticked the login lasts after the browser is closed
        session.permanent = bool(form.remember_me.data)

        flash('Welcome back, ' + username + '!')

        # go back to the page the user asked for, but only if it is a page on this site
        target = request.args.get('next')
        return redirect(target if is_safe_next(target) else url_for('index'))

    return render_template('login.html', title='Sign In', form=form)


# create an association for the URL /logout. POST only (with a CSRF token), so another
# website cannot log a user out by linking to this address.
@bp.route('/logout', methods=['POST'])
def logout():
    # forget who was logged in
    session.clear()
    flash('You have been logged out.')
    return redirect(url_for('index'))
