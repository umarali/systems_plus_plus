from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from services.phase_service import PhaseService
from models.session import Session

phases_bp = Blueprint('phases', __name__)

@phases_bp.route('/discover', methods=['POST'])
@jwt_required()
def discover_phase():
    """Process the discover phase of strategic planning."""
    data = request.json
    session_id = data.get('session_id')
    input_data = data.get('inputs', {})
    username = get_jwt_identity()
    
    # Validate session ownership
    session = Session.get_session(session_id)
    if not session or session['user_id'] != username:
        return jsonify({"error": "Invalid session or unauthorized access"}), 403
    
    inputs = {
        "pestle": input_data.get('pestle', []),
        "competitors": input_data.get('competitors', []),
        "stakeholders": input_data.get('stakeholders', []),
        "signals": input_data.get('signals', [])
    }
    
    return PhaseService.process_phase("discover", session_id, inputs)

@phases_bp.route('/define', methods=['POST'])
@jwt_required()
def define_phase():
    """Process the define phase of strategic planning."""
    data = request.json
    session_id = data.get('session_id')
    input_data = data.get('inputs', {})
    username = get_jwt_identity()
    
    # Validate session ownership
    session = Session.get_session(session_id)
    if not session or session['user_id'] != username:
        return jsonify({"error": "Invalid session or unauthorized access"}), 403
    
    inputs = {
        "challenge": input_data.get('challenge', ""),
        "assumptions": input_data.get('assumptions', []),
        "goalDefinition": input_data.get('goalDefinition', "")
    }
    
    return PhaseService.process_phase("define", session_id, inputs)

@phases_bp.route('/develop', methods=['POST'])
@jwt_required()
def develop_phase():
    """Process the develop phase of strategic planning."""
    data = request.json
    session_id = data.get('session_id')
    input_data = data.get('inputs', {})
    username = get_jwt_identity()
    
    # Validate session ownership
    session = Session.get_session(session_id)
    if not session or session['user_id'] != username:
        return jsonify({"error": "Invalid session or unauthorized access"}), 403
    
    inputs = {
        "model": input_data.get('model', ""),
        "scenarios": input_data.get('scenarios', []),
        "esgTags": input_data.get('esgTags', []),
        "riskLevel": input_data.get('riskLevel', "Medium")
    }
    
    return PhaseService.process_phase("develop", session_id, inputs)

@phases_bp.route('/deliver', methods=['POST'])
@jwt_required()
def deliver_phase():
    """Process the deliver phase of strategic planning."""
    data = request.json
    session_id = data.get('session_id')
    input_data = data.get('inputs', {})
    username = get_jwt_identity()
    
    # Validate session ownership
    session = Session.get_session(session_id)
    if not session or session['user_id'] != username:
        return jsonify({"error": "Invalid session or unauthorized access"}), 403
    
    inputs = {
        "actions": input_data.get('actions', []),
        "owners": input_data.get('owners', []),
        "risks": input_data.get('risks', []),
        "feedbackSystem": input_data.get('feedbackSystem', "Monthly")
    }
    
    return PhaseService.process_phase("deliver", session_id, inputs)