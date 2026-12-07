# Shared test set-up. The tests run against a separate PostgreSQL database
# (music_discovery_test) that is built automatically with the project's own setup scripts.
import os

import pytest

# Point the app at the test database BEFORE the app is imported, because config.py reads the
# environment when it is imported. TEST_DB_NAME can be set to use another name.
os.environ['DB_NAME'] = os.environ.get('TEST_DB_NAME', 'music_discovery_test')
os.environ.setdefault('SECRET_KEY', 'test-secret-key')

from psycopg2 import sql  # noqa: E402

import initialise_db  # noqa: E402
import populate_db  # noqa: E402
from app import app as flask_app  # noqa: E402
from app.db import connect  # noqa: E402
from config import Config  # noqa: E402


def drop_test_database():
    """Drop the test database. It refuses to touch any database whose name does not end in _test."""
    assert Config.DB_NAME.endswith('_test'), 'tests must never run against a real database'
    conn = connect('postgres')
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute(sql.SQL("drop database if exists {} with (force)").format(sql.Identifier(Config.DB_NAME)))
    cur.close()
    conn.close()


@pytest.fixture(scope='session', autouse=True)
def database():
    """Build a fresh test database once per test run: create it, create the tables, load the data."""
    drop_test_database()
    initialise_db.create_database()
    initialise_db.create_tables()
    populate_db.populate()
    yield
    drop_test_database()


@pytest.fixture()
def client():
    """A test client for the website. CSRF checks are switched off so forms can be posted in tests."""
    flask_app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
    with flask_app.test_client() as test_client:
        yield test_client


@pytest.fixture()
def db():
    """A direct database connection for checking what a route wrote to the tables."""
    conn = connect()
    yield conn
    conn.close()


# The demo users loaded from data/users.csv (password in the file, hashed in the database)
DEMO_USER = {'username': 'maya_k', 'password': 'Tune!Maya21'}


@pytest.fixture()
def login(client):
    """Return a function that signs a user in. It signs in the demo user maya_k by default."""
    def do_login(username=DEMO_USER['username'], password=DEMO_USER['password'], **extra):
        data = {'username': username, 'password': password}
        data.update(extra)
        return client.post('/login', data=data)
    return do_login


@pytest.fixture(autouse=True)
def remove_test_users(db):
    """After each test, delete the accounts that the tests registered (their names start with pytest_)."""
    yield
    cur = db.cursor()
    cur.execute("delete from users where username like 'pytest\\_%'")
    db.commit()
    cur.close()
