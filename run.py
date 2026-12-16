from dotenv import load_dotenv
import os
load_dotenv()
from travel_planner import create_app
app = create_app()
if __name__ == '__main__':
    from waitress import serve
    port = int(os.getenv('PORT', '5000'))
    print(f'AI Travel Planner is ready at http://127.0.0.1:{port}', flush=True)
    serve(app, host='127.0.0.1', port=port, threads=8)