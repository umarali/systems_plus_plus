import sqlite3
from flask import current_app, g

def get_db_connection():
    """Create a database connection for the current request.
    
    If a connection was closed earlier in the request, recreate it so downstream
    calls don't blow up with 'Cannot operate on a closed database.'
    """
    if 'db' in g:
        try:
            g.db.execute("SELECT 1")
            return g.db
        except sqlite3.ProgrammingError:
            # Connection was closed elsewhere; drop it so we can reopen.
            g.pop('db', None)

    g.db = sqlite3.connect(current_app.config['DATABASE_PATH'])
    g.db.row_factory = sqlite3.Row
    return g.db

def close_db(e=None):
    """Close the database connection at the end of the request."""
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    """Initialize the database tables if they don't exist."""
    conn = get_db_connection()
    c = conn.cursor()
    
    # Create users table
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    ''')
    
    # Create sessions table
    c.execute('''
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            current_phase TEXT NOT NULL,
            business_idea TEXT,
            expires_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (username)
        )
    ''')
    
    # Create phase_data table
    c.execute('''
        CREATE TABLE IF NOT EXISTS phase_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            phase TEXT NOT NULL,
            inputs TEXT NOT NULL,
            outputs TEXT NOT NULL,
            completed_at TEXT NOT NULL,
            FOREIGN KEY (session_id) REFERENCES sessions (id)
        )
    ''')
    
    conn.commit()
    conn.close()

def init_app(app):
    """Register database functions with the Flask app."""
    app.teardown_appcontext(close_db)
