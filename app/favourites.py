# Feature: a signed-in user saves songs to a favourites list and removes them again.
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from app.auth import is_safe_next, login_required
from app.db import get_db

# a blueprint groups the routes of this feature; app/__init__.py registers it
bp = Blueprint('favourites', __name__)


def redirect_back():
    """After adding or removing a song, return to the page the form was on (or to the list)."""
    target = request.form.get('next')
    return redirect(target if is_safe_next(target) else url_for('favourites.my_favourites'))


# create an association for the URL /favourites, the list of the signed-in user's songs
@bp.route('/favourites')
@login_required
def my_favourites():
    cur = get_db().cursor()
    # join favourites to song and genre; the user id comes from the session, not from the web address
    cur.execute("select s.song_id, s.title, s.artist_name, g.name, f.added_at "
                "from favourites f "
                "join song s on f.song_id = s.song_id "
                "join genre g on s.genre_id = g.genre_id "
                "where f.user_id = %s "
                "order by f.added_at desc, s.title", (session['user_id'],))
    songs = [{'id': row[0], 'title': row[1], 'artist': row[2], 'genre': row[3], 'added': row[4]}
             for row in cur.fetchall()]
    cur.close()
    return render_template('favourites.html', title='My Favourites', songs=songs)


# create an association for the URL /favourites/add/<song id>. POST only, because it changes data.
@bp.route('/favourites/add/<int:song_id>', methods=['POST'])
@login_required
def add_favourite(song_id):
    conn = get_db()
    cur = conn.cursor()

    # the song must exist
    cur.execute("select title from song where song_id = %s", (song_id,))
    song = cur.fetchone()
    if song is None:
        cur.close()
        abort(404)

    # "on conflict do nothing" means saving the same song twice is harmless
    cur.execute("insert into favourites (user_id, song_id) values (%s, %s) on conflict do nothing",
                (session['user_id'], song_id))
    conn.commit()
    cur.close()

    flash('Saved "' + song[0] + '" to your favourites.')
    return redirect_back()


# create an association for the URL /favourites/remove/<song id>. POST only, because it changes data.
@bp.route('/favourites/remove/<int:song_id>', methods=['POST'])
@login_required
def remove_favourite(song_id):
    conn = get_db()
    cur = conn.cursor()

    # only the row that belongs to the signed-in user is deleted
    cur.execute("delete from favourites where user_id = %s and song_id = %s", (session['user_id'], song_id))
    conn.commit()
    cur.close()

    flash('Removed the song from your favourites.')
    return redirect_back()
