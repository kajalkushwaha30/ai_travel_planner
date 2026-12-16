import pytest
from travel_planner import create_app

@pytest.fixture
def app():
    return create_app({'TESTING':True,'SQLALCHEMY_DATABASE_URI':'sqlite://',
                       'SECRET_KEY':'test-only-secret','AI_MODE':'demo'})

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def payload():
    from datetime import date,timedelta
    return {'destination':'Jaipur','start_date':(date.today()+timedelta(days=1)).isoformat(),
            'days':3,'travellers':2,'budget':15000,'travel_type':'Friends','interests':['Culture','Food'],'notes':''}

def csrf(client):
    return {'X-CSRF-Token':client.get('/api/session').json['csrf']}

def register(client,email='traveller@example.com'):
    return client.post('/api/register',json={'name':'Traveller','email':email,'password':'Test-password-123'},headers=csrf(client))

def saved_trip(client,payload):
    register(client)
    draft=client.post('/api/generate',json=payload,headers=csrf(client)).json
    return client.post('/api/trips',json={'draft_token':draft['draft_token']},headers=csrf(client)).json['trip']
