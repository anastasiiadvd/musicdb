# import the package Flask and the CSRF protection for all POST forms
from flask import Flask
from flask_wtf.csrf import CSRFProtect

# import the settings class from config.py
from config import Config

# create an app variable to store the __name__ passed from the Flask class
app = Flask(__name__)

# load the settings into the app
app.config.from_object(Config)

# every POST request must carry a valid CSRF token
csrf = CSRFProtect(app)

# make sure each request closes its database connection
from app import db  # noqa: E402
db.init_app(app)

# import routes modules from the app package
from app import routes  # noqa: E402,F401

# register the blueprint of each feature
from app import auth  # noqa: E402
app.register_blueprint(auth.bp)

from app import search  # noqa: E402
app.register_blueprint(search.bp)

from app import favourites  # noqa: E402
app.register_blueprint(favourites.bp)

from app import charts  # noqa: E402
app.register_blueprint(charts.bp)
