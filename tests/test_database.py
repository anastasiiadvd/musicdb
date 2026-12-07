# Tests for the database: tables, keys, relationships, hashed passwords and the automated set-up scripts.
import populate_db

EXPECTED_TABLES = {'genre', 'mood', 'users', 'song', 'song_mood', 'favourites'}


def fetch_all(db, query, params=()):
    # small helper: run a select and return every row
    cur = db.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    cur.close()
    return rows


def test_all_tables_exist(db):
    rows = fetch_all(db, "select table_name from information_schema.tables where table_schema = 'public'")
    assert EXPECTED_TABLES <= {row[0] for row in rows}


def test_every_table_has_a_primary_key(db):
    rows = fetch_all(db, "select table_name from information_schema.table_constraints "
                         "where table_schema = 'public' and constraint_type = 'PRIMARY KEY'")
    assert EXPECTED_TABLES <= {row[0] for row in rows}


def test_foreign_keys_link_the_tables(db):
    rows = fetch_all(db, "select tc.table_name, ccu.table_name from information_schema.table_constraints tc "
                         "join information_schema.constraint_column_usage ccu on tc.constraint_name = ccu.constraint_name "
                         "where tc.constraint_type = 'FOREIGN KEY' and tc.table_schema = 'public'")
    links = set(rows)
    assert ('song', 'genre') in links
    assert ('song_mood', 'song') in links
    assert ('song_mood', 'mood') in links
    assert ('favourites', 'users') in links
    assert ('favourites', 'song') in links


def test_tables_hold_the_data(db):
    # the csv files hold 10 genres, 8 moods, 21 users and 100 songs
    counts = {table: fetch_all(db, "select count(*) from " + table)[0][0] for table in EXPECTED_TABLES}
    assert counts['genre'] == 10
    assert counts['mood'] == 8
    assert counts['users'] >= 21
    assert counts['song'] == 100
    assert counts['song_mood'] > 100
    assert counts['favourites'] > 0


def test_passwords_are_hashed(db):
    # no stored password may equal a password from users.csv, and every one must look like a hash
    plain_passwords = {row[2] for row in populate_db.read_csv('users.csv')}
    hashes = [row[0] for row in fetch_all(db, "select password_hash from users")]
    assert hashes
    for stored in hashes:
        assert stored not in plain_passwords
        assert stored.startswith(('scrypt:', 'pbkdf2:'))


def test_every_song_has_a_genre_and_a_mood(db):
    assert fetch_all(db, "select count(*) from song where genre_id is null")[0][0] == 0
    assert fetch_all(db, "select count(*) from song s where not exists "
                         "(select 1 from song_mood sm where sm.song_id = s.song_id)")[0][0] == 0


def test_populate_skips_when_data_exists():
    # running the script again must not add duplicate rows
    assert populate_db.populate() is False


def test_populate_reset_reloads_the_data(db):
    # --reset empties the tables and loads the csv files again
    assert populate_db.populate(reset=True) is True
    assert fetch_all(db, "select count(*) from song")[0][0] == 100
