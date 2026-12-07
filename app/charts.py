# Feature: a bar chart that shows how many songs there are in each genre.
# The chart is an inline SVG drawn by the template, so no JavaScript library is needed.
from flask import Blueprint, jsonify, render_template

from app.db import get_db

# a blueprint groups the routes of this feature; app/__init__.py registers it
bp = Blueprint('charts', __name__)

# size of the chart in SVG units (the browser scales the whole picture to fit the page)
LABEL_WIDTH = 170      # space on the left for the genre names
BAR_MAX_WIDTH = 460    # length of the longest bar
BAR_HEIGHT = 26
BAR_GAP = 12
TOP_MARGIN = 10
AXIS_HEIGHT = 34       # space at the bottom for the numbers under the axis
RIGHT_MARGIN = 60      # space on the right for the number written after the longest bar


def genre_counts():
    """Return [(genre_id, genre name, number of songs)], the biggest genre first.

    A left join keeps a genre that has no songs yet, with a count of 0.
    """
    cur = get_db().cursor()
    cur.execute("select g.genre_id, g.name, count(s.song_id) "
                "from genre g left join song s on s.genre_id = g.genre_id "
                "group by g.genre_id, g.name "
                "order by count(s.song_id) desc, g.name")
    rows = cur.fetchall()
    cur.close()
    return rows


def nice_step(largest):
    """Pick a round step (1, 2, 5, 10, 20, 50, 100...) so the axis has no more than about 6 gridlines."""
    for power in (1, 10, 100, 1000, 10000, 100000):
        for multiple in (1, 2, 5):
            if largest / (power * multiple) <= 6:
                return power * multiple
    return 1000000


def build_chart(rows):
    """Turn the rows from the database into the shapes the template draws.

    Returns a dictionary with the size of the picture, one entry per bar and the axis gridlines.
    """
    largest = max([row[2] for row in rows] + [1])
    step = nice_step(largest)
    scale = BAR_MAX_WIDTH / (((largest + step - 1) // step) * step)

    bars = []
    for index, (genre_id, name, count) in enumerate(rows):
        bars.append({'genre_id': genre_id, 'name': name, 'count': count,
                     'y': TOP_MARGIN + index * (BAR_HEIGHT + BAR_GAP),
                     'width': round(count * scale, 1)})

    plot_height = TOP_MARGIN + len(rows) * (BAR_HEIGHT + BAR_GAP)
    ticks = [{'value': value, 'x': LABEL_WIDTH + round(value * scale, 1)}
             for value in range(0, ((largest + step - 1) // step) * step + 1, step)]

    return {'bars': bars, 'ticks': ticks, 'label_width': LABEL_WIDTH, 'bar_height': BAR_HEIGHT,
            'plot_height': plot_height, 'height': plot_height + AXIS_HEIGHT,
            'width': LABEL_WIDTH + BAR_MAX_WIDTH + RIGHT_MARGIN}


# create an association for the URL /chart, the page with the bar chart
@bp.route('/chart')
def chart():
    rows = genre_counts()
    total = sum(row[2] for row in rows)
    return render_template('chart.html', title='Genre Chart', chart=build_chart(rows), total=total,
                           genres=len(rows), top=rows[0] if rows else None)


# create an association for the URL /chart/data, the same numbers as JSON (useful for other programs)
@bp.route('/chart/data')
def chart_data():
    return jsonify([{'genre_id': genre_id, 'genre': name, 'songs': count}
                    for genre_id, name, count in genre_counts()])
