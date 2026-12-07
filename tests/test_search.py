# Tests for the search feature: one or more test methods for the GET /search route.
import re


def scalar(db, query, params=()):
    # run a select that returns one value
    cur = db.cursor()
    cur.execute(query, params)
    value = cur.fetchone()[0]
    cur.close()
    return value


def lookup_id(db, table, name):
    # find the id of a genre or a mood by its name
    return scalar(db, "select " + table + "_id from " + table + " where name = %s", (name,))


def titles(html):
    # the song titles shown in the results table
    return re.findall(r'<td class="title">(.*?)</td>', html)


def popularities(html):
    # the popularity numbers shown in the results table
    return [int(n) for n in re.findall(r'<td class="popularity">(\d+)</td>', html)]


def test_search_page_loads(client):
    response = client.get('/search')
    assert response.status_code == 200
    assert b'Search Music' in response.data


def test_search_is_in_the_navigation(client):
    assert 'href="/search"' in client.get('/').get_data(as_text=True)


def test_dropdowns_list_every_genre_and_mood(client, db):
    html = client.get('/search').get_data(as_text=True)
    assert html.count('<option') == 2 + scalar(db, "select count(*) from genre") + scalar(db, "select count(*) from mood")
    assert 'Hip-Hop' in html and 'Chill' in html


def test_no_filter_shows_all_songs_on_pages(client, db):
    html = client.get('/search').get_data(as_text=True)
    assert '100 songs found.' in html
    assert len(titles(html)) == 20
    assert 'Page 1 of 5' in html
    assert 'page=2' in html


def test_results_are_sorted_by_popularity(client):
    values = popularities(client.get('/search').get_data(as_text=True))
    assert values == sorted(values, reverse=True)


def test_filter_by_genre(client, db):
    genre_id = lookup_id(db, 'genre', 'Hip-Hop')
    expected = scalar(db, "select count(*) from song where genre_id = %s", (genre_id,))
    html = client.get('/search?genre=' + str(genre_id)).get_data(as_text=True)
    assert str(expected) + ' song' in html
    # every row in the table is a Hip-Hop song
    rows = re.findall(r'<td>(Hip-Hop|[A-Za-z/&;\-]+)</td>\s*<td>[^<]*</td>\s*<td>\d{4}</td>', html)
    assert rows and set(rows) == {'Hip-Hop'}


def test_filter_by_mood(client, db):
    mood_id = lookup_id(db, 'mood', 'Chill')
    expected = scalar(db, "select count(*) from song_mood where mood_id = %s", (mood_id,))
    html = client.get('/search?mood=' + str(mood_id)).get_data(as_text=True)
    assert str(expected) + ' song' in html


def test_filter_by_genre_and_mood_together(client, db):
    genre_id = lookup_id(db, 'genre', 'Pop')
    mood_id = lookup_id(db, 'mood', 'Happy')
    expected = scalar(db, "select count(*) from song s join song_mood sm on s.song_id = sm.song_id "
                          "where s.genre_id = %s and sm.mood_id = %s", (genre_id, mood_id))
    html = client.get('/search?genre=' + str(genre_id) + '&mood=' + str(mood_id)).get_data(as_text=True)
    assert str(expected) + ' song' in html


def test_chosen_filters_stay_selected_in_the_form(client, db):
    genre_id = lookup_id(db, 'genre', 'Rock')
    html = client.get('/search?genre=' + str(genre_id)).get_data(as_text=True)
    assert 'value="' + str(genre_id) + '" selected' in html


def test_unknown_genre_shows_no_songs_message(client):
    html = client.get('/search?genre=99999').get_data(as_text=True)
    assert 'No songs found' in html


def test_invalid_values_are_ignored(client):
    # text that is not a plain number is ignored, so all 100 songs are shown
    for query in ('?genre=abc', '?mood=1;drop table song', '?genre=%C2%B2', '?genre=-1', '?page=abc'):
        response = client.get('/search' + query)
        assert response.status_code == 200
        assert b'100 songs found.' in response.data


def test_sql_injection_attempt_does_not_change_the_data(client, db):
    client.get("/search?genre=1 or 1=1; drop table song; --")
    assert scalar(db, "select count(*) from song") == 100


def test_second_page_shows_different_songs(client):
    first = titles(client.get('/search?page=1').get_data(as_text=True))
    second = titles(client.get('/search?page=2').get_data(as_text=True))
    assert second and not set(first) & set(second)


def test_page_number_outside_the_range_is_moved_inside(client):
    assert b'Page 5 of 5' in client.get('/search?page=999').data
    assert b'Page 1 of 5' in client.get('/search?page=0').data


def test_single_page_has_no_pagination(client, db):
    genre_id = lookup_id(db, 'genre', 'Country')
    html = client.get('/search?genre=' + str(genre_id)).get_data(as_text=True)
    assert 'class="pagination"' not in html


def test_search_does_not_need_a_login(client):
    assert client.get('/search').status_code == 200
