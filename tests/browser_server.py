"""Isolated server for browser tests; never opens the application's user database."""
import os
from werkzeug.security import generate_password_hash
from waitress import serve
from travel_planner import create_app
from travel_planner.models import db, User

if __name__ == '__main__':
    if not os.getenv('BROWSER_TEST_DATABASE'):
        raise RuntimeError('BROWSER_TEST_DATABASE is required for the isolated test server.')
    app = create_app({
        'SQLALCHEMY_DATABASE_URI': os.environ['BROWSER_TEST_DATABASE'],
        'SECRET_KEY': os.environ['BROWSER_TEST_SECRET'], 'AI_MODE': 'demo',
    })
    with app.app_context():
        db.session.add(User(name='Test administrator', email='admin@browser.test',
                            password_hash=generate_password_hash('Browser-test-123'), role='admin'))
        db.session.commit()
    serve(app, host='127.0.0.1', port=int(os.getenv('BROWSER_TEST_PORT', '5051')))
