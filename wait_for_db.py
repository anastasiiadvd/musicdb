# Waits until PostgreSQL accepts connections. Used by docker-entrypoint.sh so the website
# does not start before the database container is ready.
import sys
import time

import psycopg2

from app.db import connect


def wait_for_db(attempts=30, delay=2):
    """Try to connect up to `attempts` times. Returns True as soon as one connection works."""
    for attempt in range(1, attempts + 1):
        try:
            connect('postgres').close()
            return True
        except psycopg2.OperationalError:
            print("Waiting for PostgreSQL (attempt " + str(attempt) + " of " + str(attempts) + ")...")
            time.sleep(delay)
    return False


if __name__ == '__main__':
    sys.exit(0 if wait_for_db() else 1)
