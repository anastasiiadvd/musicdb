# Database helpers shared by the website and by the setup scripts.
import psycopg2
from flask import g

from config import Config


def connect(dbname=None):
    """Open a new connection to PostgreSQL using the settings in config.py.

    dbname lets the setup scripts connect to the default 'postgres' database
    before the music_discovery database exists.
    """
    return psycopg2.connect(dbname=dbname or Config.DB_NAME, user=Config.DB_USER,
                            password=Config.DB_PASSWORD, host=Config.DB_HOST,
                            port=Config.DB_PORT)


def get_db():
    """Return the connection for the current request, opening it on first use."""
    if 'db' not in g:
        g.db = connect()
    return g.db


def close_db(exception=None):
    """Close the connection at the end of the request (also after an error)."""
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_app(app):
    """Register the clean-up function with the Flask app."""
    app.teardown_appcontext(close_db)
