import json
from flask import jsonify
from flask_jwt_extended import get_jwt_identity
from models.session import Session
from schemas.phase_schemas import PHASE_SCHEMAS
from ta_asks_p.generate import generate_ai_content

class PhaseService:
    """Service for processing strategic planning phases."""
    
    @staticmethod
    def process_phase(phase_name, session_id, inputs):
        """
        Process a strategic planning phase.
        
        Args:
            phase_name: The name of the phase to process
            session_id: The ID of the session
            inputs: The inputs for the phase
            
        Returns:
            Flask JSON response with results
        """
        username = get_jwt_identity()
        
        if phase_name not in PHASE_SCHEMAS:
            return jsonify({"error": f"Invalid phase: {phase_name}"}), 400
        
        session = Session.get_session(session_id)
        
        if not session:
            return jsonify({"error": "Invalid session"}), 400
        
        if session['user_id'] != username:
            return jsonify({"error": "Unauthorized access to session"}), 403
        
        business_idea = session['business_idea']
        
        inputs_with_business = {**inputs, "business_idea": business_idea or "N/A"}

        formatted_inputs = {}
        schema = PHASE_SCHEMAS[phase_name]['inputs']
        
        # Validate inputs against schema
        for key, config in schema.items():
            if key not in inputs_with_business and config.get('required', False):
                return jsonify({"error": f"Missing required input: {key}"}), 400
                
            value = inputs_with_business.get(key)
            
            if isinstance(value, list):
                formatted_inputs[key] = json.dumps(value, indent=2)
            else:
                formatted_inputs[key] = value
        
        formatted_inputs['business_idea'] = business_idea
        
        # Generate prompt from template
        prompt = PHASE_SCHEMAS[phase_name]['prompt_template'].format(**formatted_inputs)
        
        # Generate AI content
        task = generate_ai_content.delay(prompt)
        result = task.get(timeout=300)
        
        # Update session phase
        next_phase = PHASE_SCHEMAS[phase_name]['next_phase']
        Session.update_phase(session_id, next_phase)
        
        # Store phase data
        Session.store_phase_data(session_id, phase_name, inputs, result)
        
        # Build response
        response = {
            "result": result,
        }
        
        if next_phase != "complete":
            response["next_phase"] = next_phase
        else:
            response["status"] = "complete"
            
        return jsonify(response)