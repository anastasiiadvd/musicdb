#!/bin/sh
# Start-up script for the production container: prepare the database, then start the web server.
set -e

# every web worker must share one secret key, so one is made here when none was supplied
if [ -z "$SECRET_KEY" ]; then
    SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
    export SECRET_KEY
    echo "SECRET_KEY not set: generated a temporary key (sessions reset when the container restarts)."
fi

python wait_for_db.py
python initialise_db.py
python populate_db.py

# gunicorn is the production web server (the Flask development server is not used here)
exec gunicorn --bind 0.0.0.0:8000 --workers 2 --access-logfile - run:app
