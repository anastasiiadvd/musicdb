# Tests for the favourites feature: each route (GET /favourites, POST add, POST remove) is tested
# signed in, signed out and with bad input.
import pytest

FAN = {'username': 'pytest_fan', 'email': 'pytest_fan@example.com',
       'password': 'FanPassw0rd!', 'password2': 'FanPassw0rd!'}


def one_song(db, offset=0):
    # return (song_id, title) of a song, taken in id order
    cur = db.cursor()
    cur.execute("select song_id, title from song order by song_id limit 1 offset %s", (offset,))
    row = cur.fetchone()
    cur.close()
    return row


def saved_ids(db, username='pytest_fan'):
    # the song ids that a user has saved, read straight from the favourites table
    cur = db.cursor()
    cur.execute("select f.song_id from favourites f join users u on u.user_id = f.user_id "
                "where u.username = %s", (username,))
    ids = {row[0] for row in cur.fetchall()}
    cur.close()
    return ids


@pytest.fixture()
def fan(client, login):
    """Register a brand new user with no favourites and sign them in."""
    client.post('/register', data=FAN)
    login(username=FAN['username'], password=FAN['password'])
    return FAN['username']


# ---------- GET /favourites ----------

def test_favourites_page_needs_login(client):
    response = client.get('/favourites')
    assert response.status_code == 302
    assert '/login?next=/favourites' in response.headers['Location']


def test_empty_favourites_page(client, fan):
    html = client.get('/favourites').get_data(as_text=True)
    assert 'You have no favourites yet' in html


def test_favourites_page_lists_the_songs_of_the_user(client, db, fan):
    song_id, title = one_song(db)
    client.post('/favourites/add/' + str(song_id))
    html = client.get('/favourites').get_data(as_text=True)
    assert 'You have saved 1 song.' in html
    assert title in html or title.replace("'", '&#39;') in html


def test_favourites_page_only_shows_own_songs(client, db, fan):
    # the demo user maya_k has favourites from data/favourites.csv, the new user has none
    assert saved_ids(db, 'maya_k')
    assert b'You have no favourites yet' in client.get('/favourites').data


def test_demo_user_sees_the_loaded_favourites(client, login):
    login()
    assert b'You have saved' in client.get('/favourites').data


def test_favourites_link_only_for_signed_in_users(client, fan):
    assert 'href="/favourites"' in client.get('/').get_data(as_text=True)
    client.post('/logout')
    assert 'href="/favourites"' not in client.get('/').get_data(as_text=True)


# ---------- POST /favourites/add/<id> ----------

def test_add_saves_the_song(client, db, fan):
    song_id, _ = one_song(db)
    response = client.post('/favourites/add/' + str(song_id))
    assert response.status_code == 302
    assert song_id in saved_ids(db)


def test_add_twice_keeps_one_row(client, db, fan):
    song_id, _ = one_song(db)
    client.post('/favourites/add/' + str(song_id))
    response = client.post('/favourites/add/' + str(song_id))
    assert response.status_code == 302
    assert len(saved_ids(db)) == 1


def test_add_unknown_song_is_404(client, fan):
    assert client.post('/favourites/add/999999').status_code == 404


def test_add_needs_login_and_saves_nothing(client, db):
    song_id, _ = one_song(db)
    response = client.post('/favourites/add/' + str(song_id))
    assert response.status_code == 302
    assert '/login' in response.headers['Location']
    # a POST address cannot be opened again with GET, so no "next" page is remembered
    assert 'next=' not in response.headers['Location']
    assert saved_ids(db) == set()


def test_add_refuses_get_requests(client, fan):
    assert client.get('/favourites/add/1').status_code == 405


def test_add_needs_a_csrf_token(client, db, fan):
    from app import app
    song_id, _ = one_song(db)
    app.config['WTF_CSRF_ENABLED'] = True
    try:
        assert client.post('/favourites/add/' + str(song_id)).status_code == 400
    finally:
        app.config['WTF_CSRF_ENABLED'] = False
    assert saved_ids(db) == set()


def test_add_returns_to_the_page_it_came_from(client, db, fan):
    song_id, _ = one_song(db)
    response = client.post('/favourites/add/' + str(song_id), data={'next': '/search?genre=1'})
    assert response.headers['Location'].endswith('/search?genre=1')


def test_add_ignores_a_redirect_to_another_site(client, db, fan):
    song_id, _ = one_song(db)
    response = client.post('/favourites/add/' + str(song_id), data={'next': '//evil.example.com'})
    assert 'evil.example.com' not in response.headers['Location']
    assert response.headers['Location'].endswith('/favourites')


# ---------- POST /favourites/remove/<id> ----------

def test_remove_deletes_the_row(client, db, fan):
    song_id, _ = one_song(db)
    client.post('/favourites/add/' + str(song_id))
    response = client.post('/favourites/remove/' + str(song_id))
    assert response.status_code == 302
    assert saved_ids(db) == set()


def test_remove_keeps_the_other_songs(client, db, fan):
    first, _ = one_song(db, 0)
    second, _ = one_song(db, 1)
    client.post('/favourites/add/' + str(first))
    client.post('/favourites/add/' + str(second))
    client.post('/favourites/remove/' + str(first))
    assert saved_ids(db) == {second}


def test_remove_song_that_was_not_saved_is_harmless(client, fan):
    assert client.post('/favourites/remove/1').status_code == 302


def test_remove_cannot_delete_another_users_favourite(client, db, fan):
    # maya_k's favourites must survive when the new user "removes" the same song ids
    before = saved_ids(db, 'maya_k')
    for song_id in before:
        client.post('/favourites/remove/' + str(song_id))
    assert saved_ids(db, 'maya_k') == before


def test_remove_needs_login(client):
    response = client.post('/favourites/remove/1')
    assert response.status_code == 302 and '/login' in response.headers['Location']


def test_remove_refuses_get_requests(client, fan):
    assert client.get('/favourites/remove/1').status_code == 405


# ---------- the Save / Remove buttons on the search page ----------

def test_search_shows_save_buttons_when_signed_in(client, fan):
    html = client.get('/search').get_data(as_text=True)
    assert '/favourites/add/' in html
    assert html.count('Save</button>') == 20


def test_search_shows_saved_state(client, db, fan):
    song_id, _ = one_song(db)
    client.post('/favourites/add/' + str(song_id))
    html = client.get('/search?page=1').get_data(as_text=True)
    assert '/favourites/remove/' in html


def test_search_has_no_buttons_when_signed_out(client):
    html = client.get('/search').get_data(as_text=True)
    assert '/favourites/add/' not in html
    assert 'to save songs to your favourites' in html


def test_cascade_removes_favourites_with_the_user(client, db, fan):
    # deleting a user also deletes their favourites (ON DELETE CASCADE in the table definition)
    song_id, _ = one_song(db)
    client.post('/favourites/add/' + str(song_id))
    cur = db.cursor()
    cur.execute("delete from users where username = %s", (FAN['username'],))
    db.commit()
    cur.execute("select count(*) from favourites f where not exists "
                "(select 1 from users u where u.user_id = f.user_id)")
    assert cur.fetchone()[0] == 0
    cur.close()
