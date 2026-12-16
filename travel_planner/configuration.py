"""Environment settings shared by the application and connection checker."""
import os
from sqlalchemy.engine import URL


def database_url():
    backend = os.getenv('DB_BACKEND', 'auto').strip().lower()
    if backend == 'auto':
        return os.getenv('DATABASE_URL') or 'sqlite:///travel_planner.db'
    if backend != 'mysql':
        raise ValueError('DB_BACKEND must be auto or mysql.')
    username = os.getenv('MYSQL_USER', '').strip()
    password = os.getenv('MYSQL_PASSWORD', '')
    if not username or not password:
        raise ValueError('MySQL requires MYSQL_USER and MYSQL_PASSWORD in .env.')
    try:
        port = int(os.getenv('MYSQL_PORT', '3306'))
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        raise ValueError('MYSQL_PORT must be a number between 1 and 65535.') from None
    return URL.create('mysql+pymysql', username=username, password=password,
                      host=os.getenv('MYSQL_HOST', 'localhost').strip(), port=port,
                      database=os.getenv('MYSQL_DATABASE', 'travel_planner').strip(),
                      query={'charset': 'utf8mb4'})


def ai_settings(require_model=True):
    provider = os.getenv('AI_PROVIDER', 'openai').strip().lower()
    if provider == 'gemini':
        prefix = 'GEMINI'
        base_url = 'https://generativelanguage.googleapis.com/v1beta/openai'
    elif provider == 'openai':
        prefix = 'OPENAI'
        base_url = os.getenv('OPENAI_BASE_URL') or 'https://api.openai.com/v1'
    else:
        raise ValueError('AI_PROVIDER must be gemini or openai.')
    key = os.getenv(prefix + '_API_KEY', '').strip()
    model = os.getenv(prefix + '_MODEL', '').strip()
    if not key or (require_model and not model):
        fields = prefix + '_API_KEY' + (' and ' + prefix + '_MODEL' if require_model else '')
        raise ValueError('Live AI requires ' + fields + ' in .env.')
    if provider == 'gemini':
        model = model.removeprefix('models/')
    return {'provider': provider, 'key': key, 'model': model, 'base_url': base_url.rstrip('/')}
