import hashlib
from datetime import datetime
from flask_jwt_extended import create_access_token
from models.db import get_db_connection

class User:
    """User model for authentication and account management."""
    
    @staticmethod
    def get_by_username(username):
        """Retrieve a user by username."""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        user = cursor.fetchone()
        conn.close()
        
        return user
    
    @staticmethod
    def create(username, password):
        """Create a new user account."""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if user already exists
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        if cursor.fetchone() is not None:
            conn.close()
            return False, "Username already exists"
        
        # Create password hash
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        # Insert new user
        cursor.execute(
            "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
            (username, password_hash, datetime.now().isoformat())
        )
        conn.commit()
        conn.close()
        
        # Generate access token
        access_token = create_access_token(identity=username)
        
        return True, access_token
    
    @staticmethod
    def authenticate(username, password):
        """Authenticate a user and return an access token."""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        user = cursor.fetchone()
        conn.close()
        
        if not user:
            return False, "Invalid credentials"
        
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        if password_hash != user['password_hash']:
            return False, "Invalid credentials"
        
        access_token = create_access_token(identity=username)
        
        return True, access_token