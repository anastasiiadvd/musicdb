# Central settings for the whole project. Every value can be overridden with an environment
# variable (or a local .env file), so no passwords or keys are stored in the code.
import os
import secrets
from datetime import timedelta

# python-dotenv reads a local .env file (see .env.example) when it is installed
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:  # pragma: no cover - the app still works with real environment variables
    pass


class Config:
    # Secret key used by Flask to sign the session cookie and the CSRF tokens.
    # If SECRET_KEY is not set, a random key is made at start-up instead of using a fixed value.
    SECRET_KEY = os.environ.get('SECRET_KEY') or secrets.token_hex(32)

    # database settings, read from the environment with safe local defaults
    DB_NAME = os.environ.get('DB_NAME', 'music_discovery')
    DB_USER = os.environ.get('DB_USER', 'postgres')
    DB_PASSWORD = os.environ.get('DB_PASSWORD', '')
    DB_HOST = os.environ.get('DB_HOST', 'localhost')
    DB_PORT = os.environ.get('DB_PORT', '5432')

    # the session cookie cannot be read by JavaScript and is not sent with requests from other sites
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

    # how long a "Remember Me" login lasts
    PERMANENT_SESSION_LIFETIME = timedelta(days=30)
