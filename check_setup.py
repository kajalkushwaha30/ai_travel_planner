"""Check service connections without starting Flask or printing credentials."""
import argparse
import os
from pathlib import Path
import requests
from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError
from travel_planner.configuration import ai_settings, database_url
from travel_planner.services.planner import ai_json, PlanningError

ROOT = Path(__file__).resolve().parent


def check_database():
    url = make_url(database_url())
    if url.get_backend_name() == 'sqlite' and url.database and url.database != ':memory:':
        filename = Path(url.database)
        if not filename.is_absolute():
            filename = ROOT / 'instance' / filename
        if not filename.is_file():
            raise ValueError('Database file does not exist. Run the Flask init-db command first.')
        url = url.set(database=str(filename))
    options = {'connect_args': {'connect_timeout': 5}} if url.get_backend_name() == 'mysql' else {}
    engine = create_engine(url, pool_pre_ping=True, **options)
    try:
        with engine.connect() as connection:
            connection.execute(text('SELECT 1'))
        print('Database connection successful (' + url.get_backend_name() + ').')
        expected = {'user', 'destination', 'trip', 'itinerary_version', 'chat_message', 'feedback'}
        missing = expected - set(inspect(engine).get_table_names())
        if missing:
            print('Tables not initialized yet. Next run: python -m flask --app run:app init-db')
        else:
            print('All six application tables are present.')
    finally:
        engine.dispose()


def list_models():
    settings = ai_settings(require_model=False)
    try:
        response = requests.get(settings['base_url'] + '/models',
            headers={'Authorization': 'Bearer ' + settings['key']}, timeout=20)
        response.raise_for_status()
        models = response.json()['data']
        names = sorted({model['id'].removeprefix('models/') for model in models})
        if not names:
            raise ValueError
    except (requests.RequestException, ValueError, KeyError, TypeError):
        raise ValueError('Could not list models. Check provider, API key, network and API access.') from None
    print('Model IDs returned by ' + settings['provider'] + ':')
    for name in names:
        print('  ' + name)
    print('Choose a text-generation model with JSON output support, not an image, audio or embedding model.')


def check_ai():
    result = ai_json([{'role': 'user', 'content': 'Return only this JSON object: {"ok": true}'}], timeout=30)
    if not isinstance(result, dict) or result.get('ok') is not True:
        raise ValueError('The provider responded, but did not return the expected JSON object.')
    print('Live AI connection and JSON output successful (' + ai_settings()['provider'] + ').')
    if os.getenv('AI_MODE', 'demo') != 'live':
        print('The app is still in demo mode. Set AI_MODE=live and restart to use this provider in the app.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', action='store_true', help='Test database login and inspect application table names.')
    parser.add_argument('--list-models', action='store_true', help='Request available model IDs using your configured API key.')
    parser.add_argument('--ai', action='store_true', help='Make one small live AI request; provider quota or charges may apply.')
    args = parser.parse_args(argv)
    load_dotenv(ROOT / '.env')
    try:
        if args.database:
            check_database()
        if args.list_models:
            list_models()
        if args.ai:
            check_ai()
        if not any((args.database, args.list_models, args.ai)):
            print('Database backend: ' + make_url(database_url()).get_backend_name())
            print('AI mode: ' + os.getenv('AI_MODE', 'demo'))
            print('AI provider: ' + os.getenv('AI_PROVIDER', 'openai'))
            print('Use --database, --list-models or --ai to test a connection.')
    except SQLAlchemyError:
        print('Database connection failed. Check that MySQL Server is running and MYSQL_* settings match your database account.')
        return 1
    except ModuleNotFoundError:
        print('A dependency is missing. Run: python -m pip install -r requirements.txt')
        return 1
    except (ValueError, PlanningError) as error:
        print(str(error))
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
