# Tests for the basic website: one test method for each route (/, /index, /about) and the error page.


def test_home_page_at_root(client):
    # GET / returns the home page
    response = client.get('/')
    assert response.status_code == 200
    assert b'Music Discovery Database' in response.data


def test_home_page_at_index(client):
    # GET /index returns the same home page
    response = client.get('/index')
    assert response.status_code == 200
    assert b'Find music that fits how you feel' in response.data


def test_about_page(client):
    # GET /about returns the about us page
    response = client.get('/about')
    assert response.status_code == 200
    assert b'About Us' in response.data


def test_navigation_links_on_every_page(client):
    # the shared base template puts the navigation bar on each page
    for url in ('/', '/about'):
        html = client.get(url).get_data(as_text=True)
        assert 'href="/index"' in html
        assert 'href="/about"' in html


def test_unknown_page_returns_404(client):
    # a URL that does not exist gives the standard 404 error
    assert client.get('/this-page-does-not-exist').status_code == 404
