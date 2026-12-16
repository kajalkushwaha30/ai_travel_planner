import json
from unittest.mock import Mock, patch
import pytest
import requests
from travel_planner import create_app
from travel_planner.configuration import ai_settings, database_url
from travel_planner.services.planner import ai_json, demo_plan, generate, validate_request, PlanningError


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    for name in ['DB_BACKEND', 'DATABASE_URL', 'MYSQL_HOST', 'MYSQL_PORT', 'MYSQL_DATABASE',
                 'MYSQL_USER', 'MYSQL_PASSWORD', 'AI_PROVIDER', 'GEMINI_API_KEY', 'GEMINI_MODEL',
                 'OPENAI_API_KEY', 'OPENAI_MODEL', 'OPENAI_BASE_URL']:
        monkeypatch.delenv(name, raising=False)


def gemini(monkeypatch):
    monkeypatch.setenv('AI_PROVIDER', 'gemini')
    monkeypatch.setenv('GEMINI_API_KEY', 'test-gemini-key')
    monkeypatch.setenv('GEMINI_MODEL', 'gemini-test-model')


def test_mysql_password_is_passed_without_url_encoding(monkeypatch):
    monkeypatch.setenv('DB_BACKEND', 'mysql')
    monkeypatch.setenv('MYSQL_USER', 'travel_user')
    monkeypatch.setenv('MYSQL_PASSWORD', 'Test@Password:/#%')
    monkeypatch.setenv('DATABASE_URL', 'sqlite:///old.db')
    url = database_url()
    assert url.drivername == 'mysql+pymysql'
    assert url.database == 'travel_planner' and url.port == 3306
    assert url.password == 'Test@Password:/#%'
    assert url.query['charset'] == 'utf8mb4'
    assert 'Test@Password' not in str(url)


def test_existing_database_url_remains_supported(monkeypatch):
    assert database_url() == 'sqlite:///travel_planner.db'
    monkeypatch.setenv('DATABASE_URL', 'mysql+pymysql://example:password@localhost/travel_planner')
    assert database_url().startswith('mysql+pymysql://')


@pytest.mark.parametrize('port', ['bad', '0', '65536'])
def test_mysql_port_validation(monkeypatch, port):
    monkeypatch.setenv('DB_BACKEND', 'mysql')
    monkeypatch.setenv('MYSQL_USER', 'travel_user')
    monkeypatch.setenv('MYSQL_PASSWORD', 'test-only')
    monkeypatch.setenv('MYSQL_PORT', port)
    with pytest.raises(ValueError, match='MYSQL_PORT'):
        database_url()


def test_mysql_credentials_required(monkeypatch):
    monkeypatch.setenv('DB_BACKEND', 'mysql')
    with pytest.raises(ValueError, match='MYSQL_USER and MYSQL_PASSWORD'):
        database_url()


def test_database_override_isolated_from_mysql_environment(monkeypatch):
    monkeypatch.setenv('DB_BACKEND', 'mysql')
    app = create_app({'SQLALCHEMY_DATABASE_URI': 'sqlite://', 'TESTING': True, 'SECRET_KEY': 'test'})
    assert app.test_client().get('/api/destinations').status_code == 200


def test_gemini_json_request_uses_google_endpoint(monkeypatch):
    gemini(monkeypatch)
    response = Mock()
    response.json.return_value = {'choices': [{'message': {'content': '{"ok":true}'}}]}
    with patch('travel_planner.services.planner.requests.post', return_value=response) as post:
        assert ai_json([{'role': 'user', 'content': 'Return JSON'}]) == {'ok': True}
    args, kwargs = post.call_args
    assert args[0] == 'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions'
    assert kwargs['headers']['Authorization'] == 'Bearer test-gemini-key'
    assert kwargs['json']['model'] == 'gemini-test-model'
    assert kwargs['json']['response_format'] == {'type': 'json_object'}


def test_gemini_generation_runs_existing_plan_validation(monkeypatch, payload, client):
    gemini(monkeypatch)
    destination = client.get('/api/destinations').json['destinations'][0]
    requirements = validate_request(payload, [destination['name']])
    raw = demo_plan(requirements, destination, True)
    response = Mock()
    response.json.return_value = {'choices': [{'message': {'content': json.dumps(raw)}}]}
    with patch('travel_planner.services.planner.requests.post', return_value=response):
        plan = generate(requirements, destination, 'live')
    assert plan['mode'] == 'live' and len(plan['days']) == requirements['days']
    assert plan['budget']['total'] == sum(plan['budget']['categories'].values())


def test_gemini_settings_do_not_use_openai_credentials(monkeypatch):
    monkeypatch.setenv('AI_PROVIDER', 'gemini')
    monkeypatch.setenv('OPENAI_API_KEY', 'test-openai-key')
    with pytest.raises(ValueError, match='GEMINI_API_KEY'):
        ai_settings()
    monkeypatch.setenv('GEMINI_API_KEY', 'test-gemini-key')
    assert ai_settings(require_model=False)['model'] == ''
    with pytest.raises(ValueError, match='GEMINI_MODEL'):
        ai_settings()


def test_gemini_accepts_models_prefix(monkeypatch):
    gemini(monkeypatch)
    monkeypatch.setenv('GEMINI_MODEL', 'models/gemini-test-model')
    assert ai_settings()['model'] == 'gemini-test-model'


def test_openai_configuration_remains_supported(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'test-openai-key')
    monkeypatch.setenv('OPENAI_MODEL', 'test-openai-model')
    monkeypatch.setenv('OPENAI_BASE_URL', 'https://example.invalid/v1/')
    settings = ai_settings()
    assert settings['provider'] == 'openai'
    assert settings['base_url'] == 'https://example.invalid/v1'


@pytest.mark.parametrize('status,message', [(400,'rejected its configuration'),(401,'access was denied'),(403,'access was denied'),
    (404,'model not found'),(429,'quota or rate limit'),(500,'rejected the request')])
def test_ai_http_errors_are_useful_without_leaking_keys(monkeypatch, status, message):
    gemini(monkeypatch)
    response = requests.Response()
    response.status_code = status
    with patch('travel_planner.services.planner.requests.post',
               side_effect=requests.HTTPError('test-gemini-key', response=response)):
        with pytest.raises(PlanningError, match=message) as error:
            ai_json([])
    assert 'test-gemini-key' not in str(error.value)


def test_ai_timeout(monkeypatch):
    gemini(monkeypatch)
    with patch('travel_planner.services.planner.requests.post', side_effect=requests.Timeout):
        with pytest.raises(PlanningError, match='timed out'):
            ai_json([])


def test_malformed_ai_response_is_rejected(monkeypatch):
    gemini(monkeypatch)
    response = Mock()
    response.json.return_value = {'choices': [{'message': {'content': 'invalid JSON'}}]}
    with patch('travel_planner.services.planner.requests.post', return_value=response):
        with pytest.raises(PlanningError, match='valid response'):
            ai_json([])
