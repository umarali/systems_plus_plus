from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import os
from threading import Timer
import webbrowser

from config import Config
from models.db import init_db
from api import register_blueprints
from ta_asks_p.task import init_celery

def create_app(config_class=Config):
    app = Flask(__name__, static_folder='static')
    app.config.from_object(config_class)
    
    # Initialize extensions
    jwt = JWTManager(app)
    limiter = Limiter(
        get_remote_address,
        app=app,
        storage_uri=Config.CELERY_BROKER_URL
    )
    
    # Register CORS
    CORS(app, resources={
        r"/api/*": {"origins": app.config['ALLOWED_ORIGINS'].split(",")},
    }, supports_credentials=True)
    
    # Initialize database
    with app.app_context():
        init_db()
    
    # Register blueprints
    register_blueprints(app)
    
    # Initialize Celery
    celery = init_celery(app)
    
    @app.route('/', methods=['GET'])
    def index():
        from flask import send_from_directory
        return send_from_directory('static', 'index.html')
    
    return app, celery

def open_browser(port):
    webbrowser.open(f'http://localhost:{port}')

if __name__ == '__main__':
    app, _ = create_app()
    port = int(os.getenv('PORT', 5050))
    debug = os.getenv('DEBUG', 'False').lower() == 'true'
    
    if not debug:
        Timer(1.5, lambda: open_browser(port)).start()
    
    app.run(host='0.0.0.0', port=port, debug=debug)