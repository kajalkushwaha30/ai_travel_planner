import copy
import json
from pathlib import Path
from unittest.mock import patch
from decimal import Decimal
import pytest
from werkzeug.security import generate_password_hash
from travel_planner.models import db, User, Destination
from travel_planner.services.planner import validate_request, demo_plan, normalize_plan, generate, PlanningError
from conftest import csrf,register,saved_trip

def catalogue():
    return json.loads((Path(__file__).parents[1]/'travel_planner/static/destinations.json').read_text())

def test_home_and_configuration(client):
    assert client.get('/').status_code==200
    assert client.get('/api/session').json['mode']=='demo'
    assert len(client.get('/api/destinations').json['destinations'])==6

def test_csrf_required(client,payload):
    assert client.post('/api/generate',json=payload).status_code==403

def test_password_hash_and_duplicate(app,client):
    assert register(client).status_code==201
    with app.app_context():
        account=db.session.scalar(db.select(User))
        assert account.password_hash!='Test-password-123'
        assert account.role=='user'
    assert register(client).status_code==422

def test_login_logout(client):
    register(client)
    assert client.post('/api/logout',headers=csrf(client)).status_code==200
    assert client.get('/api/trips').status_code==401
    assert client.post('/api/login',json={'email':'traveller@example.com','password':'wrong'},headers=csrf(client)).status_code==401
    assert client.post('/api/login',json={'email':'traveller@example.com','password':'Test-password-123'},headers=csrf(client)).status_code==200

@pytest.mark.parametrize('field,value',[('days',0),('days',15),('days',True),('days',2.5),('travellers',0),('budget',-1),('budget','NaN'),('destination','Unknown'),('interests',[]),('start_date','bad-date')])
def test_invalid_input(client,payload,field,value):
    payload[field]=value
    assert client.post('/api/generate',json=payload,headers=csrf(client)).status_code==422

@pytest.mark.parametrize('dest',catalogue(),ids=lambda x:x['name'])
@pytest.mark.parametrize('days',[1,3,14])
def test_all_destinations_and_totals(payload,dest,days):
    payload.update(destination=dest['name'],days=days,budget=100000)
    req=validate_request(payload,[dest['name']])
    plan=generate(req,dest)
    assert len(plan['days'])==days
    assert plan['days'][-1]['accommodation']==0
    assert sum(Decimal(str(v)) for v in plan['budget']['categories'].values())==Decimal(str(plan['budget']['total']))
    assert sum(Decimal(str(d['total'])) for d in plan['days'])==Decimal(str(plan['budget']['total']))

def test_infeasible_budget(client,payload):
    payload['budget']=500
    response=client.post('/api/generate',json=payload,headers=csrf(client))
    assert response.status_code==200
    assert response.json['plan']['budget']['status']=='infeasible'
    assert response.json['plan']['budget']['remaining']<0

@pytest.mark.parametrize('problem',['overlap','negative','unknown_place','day_count','boolean_day','invalid_packing'])
def test_output_validation(payload,problem):
    dest=catalogue()[0]
    req=validate_request(payload,[dest['name']])
    raw=demo_plan(req,dest)
    if problem=='overlap': raw['days'][0]['activities'][1]['start']='10:00'
    if problem=='negative': raw['days'][0]['food']=-20
    if problem=='unknown_place': raw['days'][0]['activities'][0]['place_id']='invented'
    if problem=='day_count': raw['days'].pop()
    if problem=='boolean_day': raw['days'][0]['day']=True
    if problem=='invalid_packing': raw['packing']='not-a-list'
    with pytest.raises(PlanningError): normalize_plan(raw,req,dest)

def test_save_reload_delete(client,payload):
    trip=saved_trip(client,payload)
    assert client.get('/api/trips').json['trips'][0]['id']==trip['id']
    assert client.get('/api/trips/'+str(trip['id'])).json['trip']['plan']['budget']['total']==trip['total']
    assert client.delete('/api/trips/'+str(trip['id']),headers=csrf(client)).status_code==200
    assert client.get('/api/trips').json['trips']==[]

def test_tampered_draft(client,payload):
    register(client)
    assert client.post('/api/trips',json={'draft_token':'forged-token'},headers=csrf(client)).status_code==422

def test_trip_ownership(app,client,payload):
    trip=saved_trip(client,payload)
    other=app.test_client()
    register(other,'other@example.com')
    for method in ['get','delete']:
        assert getattr(other,method)('/api/trips/'+str(trip['id']),headers=csrf(other)).status_code==404
    assert other.post('/api/trips/'+str(trip['id'])+'/chat',json={'message':'budget'},headers=csrf(other)).status_code==404

def test_revision_is_draft_until_accepted(client,payload):
    trip=saved_trip(client,payload)
    url='/api/trips/'+str(trip['id'])
    revision=client.post(url+'/revise',json={'preset':'economy','change':'Reduce cost'},headers=csrf(client))
    assert revision.status_code==200
    assert client.get(url).json['trip']['version']==1
    response=client.patch(url,json={'draft_token':revision.json['draft_token']},headers=csrf(client))
    assert response.json['trip']['version']==2
    assert response.json['trip']['total']<=trip['total']
    assert client.get(url+'?version=1').json['trip']['plan']['budget']['total']==trip['total']

def test_chat_and_feedback(client,payload):
    trip=saved_trip(client,payload)
    url='/api/trips/'+str(trip['id'])
    result=client.post(url+'/chat',json={'message':'What is my budget?'},headers=csrf(client))
    assert 'Demo assistant' in result.json['answer']
    assert len(client.get(url+'/chat').json['messages'])==2
    assert client.post(url+'/feedback',json={'rating':5,'comment':'Useful'},headers=csrf(client)).status_code==200
    assert client.post(url+'/feedback',json={'rating':6},headers=csrf(client)).status_code==422

def test_admin_protection_and_management(app,client,payload):
    trip=saved_trip(client,payload)
    assert client.get('/api/admin').status_code==403
    with app.app_context():
        db.session.add(User(name='Admin',email='admin@example.com',password_hash=generate_password_hash('Admin-password-123'),role='admin'))
        db.session.commit()
    admin=app.test_client()
    assert admin.post('/api/login',json={'email':'admin@example.com','password':'Admin-password-123'},headers=csrf(admin)).status_code==200
    result=admin.get('/api/admin').json
    assert result['stats']['users']==2 and result['stats']['trips']==1
    traveller=next(u for u in result['users'] if u['role']=='user')
    assert admin.patch('/api/admin/users/'+str(traveller['id']),json={'active':False},headers=csrf(admin)).status_code==200
    assert client.get('/api/trips').status_code==401
    assert admin.patch('/api/admin/destinations/Jaipur',json={'description':'Updated description','room_economy':1100},headers=csrf(admin)).status_code==200
    assert admin.delete('/api/admin/trips/'+str(trip['id']),headers=csrf(admin)).status_code==200

def test_weather_outside_window(client,payload):
    from datetime import date,timedelta
    payload['start_date']=(date.today()+timedelta(days=40)).isoformat()
    r=client.get('/api/weather',query_string={k:payload[k] for k in ['destination','start_date','days']})
    assert r.status_code==200 and not r.json['available']

def test_weather_timeout(client,payload):
    import requests
    with patch('travel_planner.requests.get',side_effect=requests.Timeout):
        response=client.get('/api/weather',query_string={k:payload[k] for k in ['destination','start_date','days']})
    assert not response.json['available']

def test_live_ai_validated_and_repaired(payload):
    dest=catalogue()[0]
    req=validate_request(payload,[dest['name']])
    raw=demo_plan(req,dest,True)
    invalid=copy.deepcopy(raw)
    invalid['days'].pop()
    with patch('travel_planner.services.planner.ai_json',side_effect=[invalid,raw]) as provider:
        plan=generate(req,dest,'live')
        assert plan['mode']=='live' and provider.call_count==2

def test_live_ai_failure_not_silently_demo(payload):
    dest=catalogue()[0]
    req=validate_request(payload,[dest['name']])
    with patch('travel_planner.services.planner.ai_json',side_effect=PlanningError('Provider timeout')):
        with pytest.raises(PlanningError,match='Provider timeout'):generate(req,dest,'live')

def test_live_nonobject_rejected(payload):
    dest=catalogue()[0]
    req=validate_request(payload,[dest['name']])
    with patch('travel_planner.services.planner.ai_json',return_value=[]):
        with pytest.raises(PlanningError):generate(req,dest,'live')

def test_error_messages_escape_in_frontend(client):
    page=client.get('/static/app.js').text
    assert 'textContent=text' in page
    assert 'esc(m.content)' in page
