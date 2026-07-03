from app import db
from app.models import User
from flask import url_for
from unittest.mock import patch

# landing page test
def test_index_route_loads(client):
    response = client.get('/')
    
    assert response.status_code == 200
    
    assert b"TRACK." in response.data
    assert b"COLLECT." in response.data
    assert b"EVOLVE." in response.data

#logged user simulate test
def test_account_route_requires_login(client):
    response = client.get('/account')
    
    assert response.status_code == 302
    
    assert "/login" in response.headers["Location"]

#form test
def test_change_sort_route(client, app):
    with client.session_transaction() as sess:
        sess['sort'] = 'asc'
        
    with app.app_context():
        target_url = url_for('main.set_sort', sort='dsc')

    response = client.get(target_url)
    
    assert response.status_code == 302
    
    with client.session_transaction() as sess:
        assert sess['sort'] == 'dsc'