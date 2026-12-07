# create instance of app for application (gunicorn also loads it as run:app)
import os

from app import app

# allow the site to be started with: python run.py
if __name__ == "__main__":
    # debug mode is OFF unless FLASK_DEBUG=1 is set, so it is never on by accident in production
    app.run(debug=os.environ.get('FLASK_DEBUG') == '1')
