from flask import Blueprint, request, jsonify
from models.user import User

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user account."""
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({"error": "Username and password are required"}), 400
    
    success, result = User.create(username, password)
    
    if success:
        return jsonify({
            "message": "User registered successfully",
            "access_token": result
        }), 201
    else:
        return jsonify({"error": result}), 409

@auth_bp.route('/login', methods=['POST'])
def login():
    """Authenticate a user and return an access token."""
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({"error": "Username and password are required"}), 400
    
    success, result = User.authenticate(username, password)
    
    if success:
        return jsonify({
            "message": "Login successful",
            "access_token": result
        })
    else:
        return jsonify({"error": result}), 401