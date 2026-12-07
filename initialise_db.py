# Creates the music_discovery database and its tables.
# Safe to run more than once: nothing is changed if the database and tables already exist.
import os

from psycopg2 import sql

from app.db import connect
from config import Config

# the file that holds the sql code for the tables, found relative to this script
SQL_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sql', 'create_tables.sql')


def create_database():
    """Create the database if it does not exist yet. Returns True when it was created."""
    # connect to the default postgres database, because music_discovery may not exist yet
    conn = connect('postgres')

    # CREATE DATABASE cannot run inside a transaction, so autocommit is switched on
    conn.autocommit = True
    cur = conn.cursor()

    # ask PostgreSQL whether the database is already there (the name is passed as a parameter)
    cur.execute("select 1 from pg_database where datname = %s", (Config.DB_NAME,))
    created = cur.fetchone() is None
    if created:
        # an identifier (a database name) cannot be a %s parameter, so psycopg2.sql quotes it safely
        cur.execute(sql.SQL("create database {}").format(sql.Identifier(Config.DB_NAME)))

    # close the cursor and the connection to the postgres database
    cur.close()
    conn.close()
    return created


def create_tables():
    """Run sql/create_tables.sql. The script uses 'create table if not exists'."""
    conn = connect()
    cur = conn.cursor()

    # open the file holding the sql code that creates the tables and execute it
    with open(SQL_FILE) as sqlfile:
        cur.execute(sqlfile.read())

    # commit the sql code to the database and close the connection
    conn.commit()
    cur.close()
    conn.close()


if __name__ == '__main__':
    if create_database():
        print("Database " + Config.DB_NAME + " created.")
    else:
        print("Database " + Config.DB_NAME + " already exists.")
    create_tables()
    print("Tables created.")
