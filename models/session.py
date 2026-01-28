import json
import uuid
from datetime import datetime, timedelta
from models.db import get_db_connection

class Session:
    """Session model for managing strategic planning sessions."""
    
    @staticmethod
    def create(username):
        """Create a new planning session for a user."""
        session_id = str(uuid.uuid4())
        conn = get_db_connection()
        c = conn.cursor()
        
        expiry_date = (datetime.now() + timedelta(days=7)).isoformat()
        
        c.execute(
            "INSERT INTO sessions (id, user_id, created_at, current_phase, expires_at) VALUES (?, ?, ?, ?, ?)",
            (session_id, username, datetime.now().isoformat(), "discover", expiry_date)
        )
        
        conn.commit()
        conn.close()
        
        return session_id
    
    @staticmethod
    def get_user_sessions(username):
        """Get all active sessions for a user."""
        conn = get_db_connection()
        c = conn.cursor()
        
        c.execute(
            "SELECT id, created_at, current_phase, business_idea FROM sessions WHERE user_id = ? AND expires_at > ?", 
            (username, datetime.now().isoformat())
        )
        
        sessions = c.fetchall()
        conn.close()
        
        user_sessions = []
        for session in sessions:
            user_sessions.append({
                "session_id": session['id'],
                "created_at": session['created_at'],
                "current_phase": session['current_phase'],
                "business_idea": session['business_idea'],
                "username": username
            })
        
        return user_sessions
    
    @staticmethod
    def get_session(session_id):
        """Get a session by ID."""
        conn = get_db_connection()
        c = conn.cursor()
        
        c.execute("SELECT * FROM sessions WHERE id = ?", (session_id,))
        session = c.fetchone()
        conn.close()
        
        return session
    
    @staticmethod
    def update_business_idea(session_id, business_idea):
        """Update the business idea for a session."""
        conn = get_db_connection()
        c = conn.cursor()
        
        c.execute(
            "UPDATE sessions SET business_idea = ? WHERE id = ?",
            (business_idea, session_id)
        )
        
        conn.commit()
        conn.close()
        
        return True
    
    @staticmethod
    def update_phase(session_id, new_phase):
        """Update the current phase of a session."""
        conn = get_db_connection()
        c = conn.cursor()
        
        c.execute(
            "UPDATE sessions SET current_phase = ? WHERE id = ?", 
            (new_phase, session_id)
        )
        
        conn.commit()
        conn.close()
        
        return True
    
    @staticmethod
    def store_phase_data(session_id, phase_name, inputs, outputs):
        """Store the results of a completed phase."""
        conn = get_db_connection()
        c = conn.cursor()
        
        c.execute(
            "INSERT INTO phase_data (session_id, phase, inputs, outputs, completed_at) VALUES (?, ?, ?, ?, ?)",
            (session_id, phase_name, json.dumps(inputs), outputs, datetime.now().isoformat())
        )
        
        conn.commit()
        conn.close()
        
        return True
    
    @staticmethod
    def export_session(session_id):
        """Export all data for a session."""
        conn = get_db_connection()
        c = conn.cursor()
        
        c.execute("SELECT * FROM sessions WHERE id = ?", (session_id,))
        session = c.fetchone()
        
        if not session:
            conn.close()
            return None
        
        c.execute("SELECT phase, inputs, outputs, completed_at FROM phase_data WHERE session_id = ? ORDER BY completed_at", (session_id,))
        phases = c.fetchall()
        
        conn.close()
        
        full_session_data = {
            "id": session['id'],
            "user": session['user_id'],
            "created_at": session['created_at'],
            "current_phase": session['current_phase'],
            "business_idea": session['business_idea']
        }
        
        for phase in phases:
            phase_name = phase['phase']
            if phase_name not in full_session_data:
                full_session_data[phase_name] = {}
                
            full_session_data[phase_name]["inputs"] = json.loads(phase['inputs'])
            full_session_data[phase_name]["outputs"] = phase['outputs']
            full_session_data[phase_name]["completed_at"] = phase['completed_at']
            
        return full_session_data
    
    @staticmethod
    def cleanup_expired():
        """Delete expired sessions and their data."""
        conn = get_db_connection()
        c = conn.cursor()
        
        current_time = datetime.now().isoformat()
        
        c.execute("SELECT id FROM sessions WHERE expires_at < ?", (current_time,))
        expired_sessions = [row[0] for row in c.fetchall()]
        
        for session_id in expired_sessions:
            c.execute("DELETE FROM phase_data WHERE session_id = ?", (session_id,))
        
        c.execute("DELETE FROM sessions WHERE expires_at < ?", (current_time,))
        
        conn.commit()
        conn.close()
        
        return len(expired_sessions)