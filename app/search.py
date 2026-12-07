# Feature: search the songs by genre and filter them by mood, with paging.
import math

from flask import Blueprint, render_template, request, session

from app.db import get_db

# a blueprint groups the routes of this feature; app/__init__.py registers it
bp = Blueprint('search', __name__)

# number of songs shown on one page of results
PAGE_SIZE = 20


def parse_id(value):
    """Turn text from the web address into a whole number, or None if it is not one.

    Only plain digits are accepted, so anything else typed into the address is ignored.
    """
    if value and value.isascii() and value.isdigit():
        return int(value)
    return None


def build_where(genre_id, mood_id):
    """Build the WHERE part of the query and its values for the filters that were chosen.

    The values are returned separately and passed to the database as parameters (%s),
    never joined into the text, because they come from the web address.
    """
    conditions = []
    values = []
    if genre_id is not None:
        conditions.append("s.genre_id = %s")
        values.append(genre_id)
    if mood_id is not None:
        # a subquery keeps every mood of the song in the result, not only the chosen one
        conditions.append("s.song_id in (select song_id from song_mood where mood_id = %s)")
        values.append(mood_id)
    where = " where " + " and ".join(conditions) if conditions else ""
    return where, values


def find_songs(genre_id, mood_id, page):
    """Return (songs on this page, total number of songs found, number of pages, page used)."""
    cur = get_db().cursor()
    where, values = build_where(genre_id, mood_id)

    # how many songs match, so the number of pages is known
    cur.execute("select count(*) from song s" + where, values)
    total = cur.fetchone()[0]
    pages = max(1, math.ceil(total / PAGE_SIZE))

    # a page number outside the range is moved back inside it
    page = min(max(page, 1), pages)

    # the songs of this page, with all the moods of each song joined into one text,
    # most popular songs first
    cur.execute("select s.song_id, s.title, s.artist_name, g.name, string_agg(m.name, ', ' order by m.name), "
                "s.release_date, s.spotify_popularity "
                "from song s "
                "join genre g on s.genre_id = g.genre_id "
                "left join song_mood sm on s.song_id = sm.song_id "
                "left join mood m on sm.mood_id = m.mood_id"
                + where +
                " group by s.song_id, g.name "
                "order by s.spotify_popularity desc, s.title "
                "limit %s offset %s", values + [PAGE_SIZE, (page - 1) * PAGE_SIZE])
    songs = [{'id': row[0], 'title': row[1], 'artist': row[2], 'genre': row[3], 'moods': row[4] or '',
              'year': row[5].year if row[5] else '', 'popularity': row[6]} for row in cur.fetchall()]
    cur.close()
    return songs, total, pages, page


# create an association for the URL /search, the chosen genre, mood and page come from the
# web address (?genre=3&mood=2&page=2)
@bp.route('/search')
def search():
    genre_id = parse_id(request.args.get('genre', ''))
    mood_id = parse_id(request.args.get('mood', ''))
    page = parse_id(request.args.get('page', '')) or 1

    # get the genres and the moods to fill the two drop-down lists
    cur = get_db().cursor()
    cur.execute("select genre_id, name from genre order by name")
    genres = cur.fetchall()
    cur.execute("select mood_id, name from mood order by name")
    moods = cur.fetchall()
    cur.close()

    songs, total, pages, page = find_songs(genre_id, mood_id, page)

    # the ids of the songs this user already saved, so each row shows Save or Remove
    favourite_ids = set()
    if 'user_id' in session:
        cur = get_db().cursor()
        cur.execute("select song_id from favourites where user_id = %s", (session['user_id'],))
        favourite_ids = {row[0] for row in cur.fetchall()}
        cur.close()

    return render_template('search.html', title='Search', genres=genres, moods=moods, songs=songs,
                           total=total, pages=pages, page=page, favourite_ids=favourite_ids,
                           selected_genre=genre_id, selected_mood=mood_id)
