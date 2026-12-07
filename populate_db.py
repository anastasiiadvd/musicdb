# Loads the csv files in data/ into the tables.
#   python populate_db.py            fills the tables once (does nothing if they already hold data)
#   python populate_db.py --reset    empties the tables first, then loads the data again
import csv
import os
import sys

# security helper to hash a password before it is inserted into the users table
from werkzeug.security import generate_password_hash

from app.db import connect

# the csv files are found relative to this script, so it works from any folder
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')

# every table, in the order they are filled
TABLES = ['genre', 'mood', 'users', 'song', 'song_mood', 'favourites']


def read_csv(name):
    """Return the rows of one csv file (the files have no header row)."""
    with open(os.path.join(DATA_DIR, name), newline='', encoding='utf-8') as csvfile:
        return list(csv.reader(csvfile, delimiter=','))


def tables_have_data(cur):
    """True when any table already holds rows."""
    for table in TABLES:
        # table names come from the fixed list above, never from user input
        cur.execute("select exists (select 1 from " + table + ")")
        if cur.fetchone()[0]:
            return True
    return False


def populate(reset=False):
    """Load the csv files. Returns True when data was loaded, False when it was skipped."""
    conn = connect()
    cur = conn.cursor()

    if reset:
        # empty every table and restart the id numbers at 1
        cur.execute("truncate " + ", ".join(TABLES) + " restart identity cascade")
    elif tables_have_data(cur):
        cur.close()
        conn.close()
        return False

    # The csv files that link tables together use the row number of the other file as the id
    # (song 1 is the first line of songs.csv). The database gives out the real ids, so each
    # new id is stored in a list and the row number is looked up in that list.
    # Every value is passed as a %s parameter, so quotes in titles cannot break the sql.
    genre_ids = []
    for row in read_csv('genre.csv'):
        cur.execute("insert into genre (name) values (%s) returning genre_id", (row[0],))
        genre_ids.append(cur.fetchone()[0])

    mood_ids = []
    for row in read_csv('mood.csv'):
        cur.execute("insert into mood (name) values (%s) returning mood_id", (row[0],))
        mood_ids.append(cur.fetchone()[0])

    user_ids = []
    for row in read_csv('users.csv'):
        # the password is hashed first, so it is never stored as plain text
        cur.execute("insert into users (username, email, password_hash, role) values (%s, %s, %s, %s) "
                    "returning user_id", (row[0], row[1], generate_password_hash(row[2]), row[3]))
        user_ids.append(cur.fetchone()[0])

    song_ids = []
    for row in read_csv('songs.csv'):
        cur.execute("insert into song (title, artist_name, album_name, release_date, spotify_streams, "
                    "spotify_popularity, explicit, genre_id) values (%s, %s, %s, %s, %s, %s, %s, %s) "
                    "returning song_id",
                    (row[0], row[1], row[2], row[3], row[4], row[5], row[6], genre_ids[int(row[7]) - 1]))
        song_ids.append(cur.fetchone()[0])

    for row in read_csv('song_mood.csv'):
        cur.execute("insert into song_mood (song_id, mood_id) values (%s, %s)",
                    (song_ids[int(row[0]) - 1], mood_ids[int(row[1]) - 1]))

    for row in read_csv('favourites.csv'):
        cur.execute("insert into favourites (user_id, song_id) values (%s, %s)",
                    (user_ids[int(row[0]) - 1], song_ids[int(row[1]) - 1]))

    # commit the sql code to the database and close the connection
    conn.commit()
    cur.close()
    conn.close()
    return True


if __name__ == '__main__':
    if populate(reset='--reset' in sys.argv):
        print("Data loaded.")
    else:
        print("Tables already hold data, nothing loaded. Use --reset to load the data again.")
