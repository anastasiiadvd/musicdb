# Music Discovery Database

**Student:** Anastasiia Davydchuk (R00250753)
**Module:** INFO8021 DevOps Strategy and Automation

A Flask web application connected to a PostgreSQL database that lets music listeners aged 16-35
discover songs by genre and mood.

## Features
- Home and About Us pages (this base website)
- Register, login and logout (`feature/login`): passwords are hashed, logout is a POST with a CSRF token
- Search by genre and filter by mood (`feature/search`): parameterised SQL, 20 songs per page
- Favourites (`feature/favourites`): save and remove songs, a My Favourites page, login required
- Genre chart (`feature/genre-chart`): bar chart of songs per genre (inline SVG) and a JSON route

More features are added on their own branches and merged into `main` (see the Git history).

## Setup (local)
1. Create a virtual environment and install the packages
   ```
   python -m venv .venv
   .venv\Scripts\activate          (Windows)    source .venv/bin/activate    (macOS/Linux)
   pip install -r requirements-dev.txt
   ```
2. Copy `.env.example` to `.env` and enter your PostgreSQL password (and a long random SECRET_KEY).
3. Create the database and load the data (both scripts are safe to run again)
   ```
   python initialise_db.py
   python populate_db.py            (add --reset to empty the tables and load again)
   ```
4. Start the site and open http://127.0.0.1:5000
   ```
   python run.py
   ```

## Run the tests
```
pytest
flake8
```
The tests build their own database called `music_discovery_test` and drop it afterwards.

## Run with Docker (production)
```
docker compose up --build
```
Open http://localhost:8000. The container creates and fills the database on first start.

## Project structure
```
music_discovery/
  run.py                  starts the website (gunicorn loads run:app)
  config.py               settings read from environment variables / .env
  initialise_db.py        creates the database and tables
  populate_db.py          loads the CSV files into the tables
  wait_for_db.py          waits for PostgreSQL (used by Docker)
  requirements.txt        packages for the website
  requirements-dev.txt    packages for testing
  tech-spec.yml           tools and versions
  Dockerfile  docker-compose.yml  docker-entrypoint.sh
  sql/create_tables.sql
  data/                   one csv file per table, plus genre_mood_tags.csv
  app/
    __init__.py  routes.py  db.py
    auth.py  forms.py       (feature/login)
    search.py               (feature/search)
    favourites.py           (feature/favourites)
    charts.py               (feature/genre-chart)
    static/stylesheet.css
    templates/
  tests/                  pytest tests
  .github/workflows/ci.yml
  extras/                 optional: prepare_data.py and the raw Kaggle file
```
