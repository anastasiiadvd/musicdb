# Tests for the genre chart feature: the GET /chart page, the GET /chart/data route and the
# functions that calculate the bars.
import re
from html import escape

import pytest

from app.charts import BAR_MAX_WIDTH, build_chart, nice_step


def counts_from_db(db):
    # the genre names and song counts, worked out directly from the tables
    cur = db.cursor()
    cur.execute("select g.genre_id, g.name, count(s.song_id) from genre g "
                "left join song s on s.genre_id = g.genre_id group by g.genre_id, g.name "
                "order by count(s.song_id) desc, g.name")
    rows = cur.fetchall()
    cur.close()
    return rows


# ---------- GET /chart ----------

def test_chart_page_loads(client):
    response = client.get('/chart')
    assert response.status_code == 200
    assert b'<svg' in response.data
    assert b'Songs by Genre' in response.data


def test_chart_does_not_need_a_login(client):
    assert client.get('/chart').status_code == 200


def test_chart_is_in_the_navigation(client):
    assert 'href="/chart"' in client.get('/').get_data(as_text=True)


def test_chart_shows_every_genre_with_its_count(client, db):
    html = client.get('/chart').get_data(as_text=True)
    for genre_id, name, count in counts_from_db(db):
        assert '<title>' + escape(name) + ': ' + str(count) + ' song' in html


def test_bars_are_sorted_biggest_first(client):
    html = client.get('/chart').get_data(as_text=True)
    widths = [float(w) for w in re.findall(r'<rect class="bar"[^>]*width="([\d.]+)"', html)]
    assert len(widths) == 10
    assert widths == sorted(widths, reverse=True)


def test_bars_link_to_the_search_page_of_the_genre(client, db):
    html = client.get('/chart').get_data(as_text=True)
    for genre_id, name, count in counts_from_db(db):
        assert 'href="/search?genre=' + str(genre_id) + '"' in html


def test_summary_line_adds_up_to_all_songs(client):
    assert b'100 songs in 10 genres' in client.get('/chart').data


def test_chart_page_refuses_post(client):
    assert client.post('/chart').status_code == 405


def test_genre_without_songs_is_drawn_with_a_zero_bar(client, db):
    cur = db.cursor()
    cur.execute("insert into genre (name) values ('pytest empty genre')")
    db.commit()
    try:
        html = client.get('/chart').get_data(as_text=True)
        assert '<title>pytest empty genre: 0 songs</title>' in html
    finally:
        cur.execute("delete from genre where name = 'pytest empty genre'")
        db.commit()
        cur.close()


# ---------- GET /chart/data ----------

def test_chart_data_returns_json(client, db):
    response = client.get('/chart/data')
    assert response.status_code == 200
    assert response.is_json
    data = response.get_json()
    assert [(row['genre_id'], row['genre'], row['songs']) for row in data] == counts_from_db(db)


def test_chart_data_adds_up_to_all_songs(client):
    data = client.get('/chart/data').get_json()
    assert sum(row['songs'] for row in data) == 100
    assert [row['songs'] for row in data] == sorted((row['songs'] for row in data), reverse=True)


def test_chart_data_refuses_post(client):
    assert client.post('/chart/data').status_code == 405


# ---------- the functions that calculate the bars ----------

def test_longest_bar_is_the_widest_in_the_picture():
    chart = build_chart([(1, 'Pop', 20), (2, 'Rock', 10)])
    assert chart['bars'][0]['width'] > chart['bars'][1]['width']
    assert chart['bars'][0]['width'] <= BAR_MAX_WIDTH


def test_bar_width_is_proportional_to_the_count():
    chart = build_chart([(1, 'Pop', 20), (2, 'Rock', 10)])
    assert chart['bars'][0]['width'] == pytest.approx(chart['bars'][1]['width'] * 2, abs=0.2)


def test_bars_do_not_overlap():
    chart = build_chart([(i, 'Genre ' + str(i), 10 - i) for i in range(5)])
    ys = [bar['y'] for bar in chart['bars']]
    assert all(b - a >= chart['bar_height'] for a, b in zip(ys, ys[1:]))


def test_empty_chart_does_not_crash():
    chart = build_chart([])
    assert chart['bars'] == []
    assert chart['ticks'][0]['value'] == 0


def test_all_zero_counts_do_not_divide_by_zero():
    chart = build_chart([(1, 'Pop', 0), (2, 'Rock', 0)])
    assert [bar['width'] for bar in chart['bars']] == [0, 0]


@pytest.mark.parametrize('largest, step', [(1, 1), (6, 1), (7, 2), (13, 5), (31, 10), (61, 20), (300, 50)])
def test_nice_step_gives_round_gridline_steps(largest, step):
    assert nice_step(largest) == step
