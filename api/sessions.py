from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.session import Session
from services.suggestion_service import SuggestionService
from ta_asks_p.generate import generate_ai_content

sessions_bp = Blueprint('sessions', __name__)

@sessions_bp.route('/create_session', methods=['POST'])
@jwt_required()
def create_session():
    """Create a new strategic planning session."""
    username = get_jwt_identity()
    session_id = Session.create(username)
    
    return jsonify({"session_id": session_id})

@sessions_bp.route('/sessions', methods=['GET'])
@jwt_required()
def get_user_sessions():
    """Get all active sessions for the current user."""
    username = get_jwt_identity()
    sessions = Session.get_user_sessions(username)
    
    return jsonify({"sessions": sessions})

@sessions_bp.route('/suggest', methods=['POST'])
@jwt_required()
def suggest_factors():
    """Generate AI-powered suggestions for session inputs."""
    data = request.json
    business_description = data.get('business_description', '')
    phase = data.get('phase', 'all')
    session_id = data.get('session_id')
    
    if not business_description:
        return jsonify({"error": "Business description is required"}), 400
    
    if session_id:
        Session.update_business_idea(session_id, business_description)
    
    suggestions = SuggestionService.generate_suggestions(
        business_description,
        phase,
        generate_ai_content.delay,
        session_id=session_id,
    )
    
    if phase != 'all':
        return jsonify({phase: suggestions[phase]})
    
    return jsonify(suggestions)

@sessions_bp.route('/business_idea', methods=['GET'])
@jwt_required()
def get_business_idea():
    """Get the business idea for a session."""
    session_id = request.args.get('session_id')
    
    session = Session.get_session(session_id)
    
    if session and session['business_idea']:
        return jsonify({"business_idea": session['business_idea']})
    else:
        return jsonify({"error": "No business idea found for this session"}), 404

@sessions_bp.route('/export', methods=['GET'])
@jwt_required()
def export_session():
    """Export all data for a session."""
    session_id = request.args.get('session_id')
    username = get_jwt_identity()
    
    session = Session.get_session(session_id)
    
    if not session:
        return jsonify({"error": "Invalid session"}), 400
    
    if session['user_id'] != username:
        return jsonify({"error": "Unauthorized access to session"}), 403
    
    full_session_data = Session.export_session(session_id)
    
    return jsonify(full_session_data)
