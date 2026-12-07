# Tests for the register / login / logout feature: one or more test methods for each route method.
from werkzeug.security import check_password_hash

NEW_USER = {'username': 'pytest_anna', 'email': 'pytest_anna@example.com',
            'password': 'Sup3rSecret!', 'password2': 'Sup3rSecret!'}


def find_user(db, username):
    # read one row from the users table
    cur = db.cursor()
    cur.execute("select username, email, password_hash, role from users where username = %s", (username,))
    row = cur.fetchone()
    cur.close()
    return row


# ---------- GET /register and POST /register ----------

def test_register_page_loads(client):
    response = client.get('/register')
    assert response.status_code == 200
    assert b'Repeat Password' in response.data


def test_register_creates_user_with_hashed_password(client, db):
    response = client.post('/register', data=NEW_USER)
    # a successful registration sends the user to the login page
    assert response.status_code == 302 and response.headers['Location'].endswith('/login')
    username, email, password_hash, role = find_user(db, 'pytest_anna')
    assert email == 'pytest_anna@example.com'
    assert role == 'user'
    # the real password must not be stored, only its hash
    assert password_hash != NEW_USER['password']
    assert check_password_hash(password_hash, NEW_USER['password'])


def test_register_rejects_duplicate_username(client, db):
    client.post('/register', data=NEW_USER)
    other = dict(NEW_USER, email='different@example.com')
    response = client.post('/register', data=other)
    assert response.status_code == 200
    assert b'already registered' in response.data


def test_register_rejects_duplicate_email(client):
    client.post('/register', data=NEW_USER)
    other = dict(NEW_USER, username='pytest_other')
    response = client.post('/register', data=other)
    assert b'already registered' in response.data


def test_register_validates_the_form(client, db):
    # short password, bad email and password mismatch are all refused and nothing is stored
    bad = {'username': 'pytest_bad', 'email': 'not-an-email', 'password': 'short', 'password2': 'different'}
    response = client.post('/register', data=bad)
    assert response.status_code == 200
    assert b'Enter a valid email address.' in response.data
    assert b'Passwords must match.' in response.data
    assert find_user(db, 'pytest_bad') is None


def test_register_redirects_a_signed_in_user(client, login):
    login()
    assert client.get('/register').status_code == 302


# ---------- GET /login and POST /login ----------

def test_login_page_loads(client):
    response = client.get('/login')
    assert response.status_code == 200
    assert b'Sign In' in response.data


def test_login_with_correct_password(client, login):
    response = login()
    assert response.status_code == 302 and response.headers['Location'].endswith('/index')
    with client.session_transaction() as session:
        assert session['username'] == 'maya_k'
        assert session['role'] == 'user'
    assert b'Welcome back, maya_k!' in client.get('/').data


def test_login_with_wrong_password(client, login):
    response = login(password='wrong-password')
    assert response.status_code == 302 and response.headers['Location'].endswith('/login')
    with client.session_transaction() as session:
        assert 'user_id' not in session
    assert b'Invalid username or password.' in client.get('/login').data


def test_login_with_unknown_user(client, login):
    login(username='nobody_here')
    with client.session_transaction() as session:
        assert 'user_id' not in session


def test_login_remember_me_makes_the_session_permanent(client, login):
    login(remember_me='y')
    with client.session_transaction() as session:
        assert session.permanent is True


def test_login_without_remember_me_is_not_permanent(client, login):
    login()
    with client.session_transaction() as session:
        assert session.permanent is False


def test_login_redirects_to_the_requested_page(client, login):
    response = client.post('/login?next=/about', data={'username': 'maya_k', 'password': 'Tune!Maya21'})
    assert response.headers['Location'].endswith('/about')


def test_login_ignores_a_redirect_to_another_site(client):
    # an open redirect would let an attacker send users to a fake site after they sign in
    response = client.post('/login?next=//evil.example.com',
                           data={'username': 'maya_k', 'password': 'Tune!Maya21'})
    assert 'evil.example.com' not in response.headers['Location']


def test_new_user_can_register_then_login(client, login):
    client.post('/register', data=NEW_USER)
    response = login(username='pytest_anna', password='Sup3rSecret!')
    assert response.headers['Location'].endswith('/index')


def test_login_redirects_a_signed_in_user(client, login):
    login()
    assert client.get('/login').status_code == 302


# ---------- POST /logout ----------

def test_logout_clears_the_session(client, login):
    login()
    response = client.post('/logout')
    assert response.status_code == 302
    with client.session_transaction() as session:
        assert 'user_id' not in session


def test_logout_refuses_get_requests(client, login):
    # logging out must be a POST, so a link on another site cannot do it
    login()
    assert client.get('/logout').status_code == 405


def test_logout_needs_a_csrf_token(client, login):
    from app import app
    login()
    app.config['WTF_CSRF_ENABLED'] = True
    try:
        assert client.post('/logout').status_code == 400
    finally:
        app.config['WTF_CSRF_ENABLED'] = False


# ---------- navigation changes with the login state ----------

def test_navigation_shows_login_links_when_signed_out(client):
    html = client.get('/').get_data(as_text=True)
    assert 'href="/login"' in html and 'href="/register"' in html
    assert 'Logout' not in html


def test_navigation_shows_logout_when_signed_in(client, login):
    login()
    html = client.get('/').get_data(as_text=True)
    assert 'Logout (maya_k)' in html
    assert 'href="/login"' not in html
