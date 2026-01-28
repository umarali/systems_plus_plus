from flask import Blueprint, jsonify
from datetime import datetime

# Import blueprints
from api.auth import auth_bp
from api.sessions import sessions_bp
from api.phases import phases_bp

# Create API main blueprint
api_bp = Blueprint('api', __name__, url_prefix='/api')

@api_bp.route('/health', methods=['GET'])
def health_check():
    """API health check endpoint."""
    return jsonify({
        "status": "ok",
        "timestamp": datetime.now().isoformat()
    })

def register_blueprints(app):
    """Register all API blueprints with the Flask app."""
    # Register blueprints with the main API blueprint
    api_bp.register_blueprint(auth_bp)
    api_bp.register_blueprint(sessions_bp)
    api_bp.register_blueprint(phases_bp)
    
    # Register the main API blueprint with the app
    app.register_blueprint(api_bp)