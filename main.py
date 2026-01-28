from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, get_jwt_identity, jwt_required
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import openai
import os
import json
import sqlite3
from datetime import datetime, timedelta
import uuid
from dotenv import load_dotenv
import webbrowser
from threading import Timer
import redis
from celery import Celery
import hashlib
import re

load_dotenv()

app = Flask(__name__, static_folder='static')
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', os.urandom(24))
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)
app.config['CELERY_BROKER_URL'] = os.getenv("REDIS_URL", "redis://localhost:6379")
app.config['DATABASE'] = os.getenv('DATABASE_PATH', 'strategic_planner.db')

limiter = Limiter(
    get_remote_address,
    app=app,
    storage_uri=os.getenv("REDIS_URL", "redis://localhost:6379")
)

jwt = JWTManager(app)

redis_client = redis.Redis.from_url(
    os.getenv("REDIS_URL", "redis://localhost:6379"),
    decode_responses=True
)

CORS(app, resources={
    r"/api/*": {"origins": os.getenv("ALLOWED_ORIGINS", "http://localhost:5050").split(",")},
}, supports_credentials=True)

openai.api_key = os.getenv("OPENAI_API_KEY")

celery = Celery(
    'main',
    broker=os.getenv("REDIS_URL", "redis://localhost:6379"),
    backend=os.getenv("REDIS_URL", "redis://localhost:6379")
)
celery.conf.update(app.config)

PHASE_SCHEMAS = {
    "discover": {
        "inputs": {
            "business_idea": {"type": "string", "required": True},
            "pestle": {"type": "array", "required": True},
            "competitors": {"type": "array", "required": True},
            "stakeholders": {"type": "array", "required": True},
            "signals": {"type": "array", "required": True}
        },
        "prompt_template": """Use the following data to generate a strategic summary based on PESTLE, SWOT, and Cynefin complexity model.
    
Business Description:
{business_idea}

PESTLE Data:
{pestle}

Competitors:
{competitors}

Stakeholders:
{stakeholders}

Signals:
{signals}

Generate:
1. A structured PESTLE summary
2. External SWOT analysis (formatted in a table)
3. Cynefin complexity classification with reasoning
4. Stakeholder power/interest matrix
5. Opportunity signal map
""",
        "next_phase": "define"
    },
    "define": {
        "inputs": {
            "business_idea": {"type": "string", "required": True},
            "challenge": {"type": "string", "required": True},
            "assumptions": {"type": "array", "required": True},
            "goalDefinition": {"type": "string", "required": True}
        },
        "prompt_template": """Based on the challenge and assumptions, define the strategic problem clearly. Surface leverage points and generate a draft Theory of Change and 3 initial OKRs.

Business Description:
{business_idea}

Core Challenge:
{challenge}

Key Assumptions:
{assumptions}

Goal Definition:
{goalDefinition}

Generate:
1. A clear Problem Reframing Statement
2. Theory of Change (input → output → outcome)
3. Draft OKRs (3 key results)
4. Tension summary + polarity mapping
""",
        "next_phase": "develop"
    },
    "develop": {
        "inputs": {
            "business_idea": {"type": "string", "required": True},
            "model": {"type": "string", "required": True},
            "scenarios": {"type": "array", "required": True},
            "esgTags": {"type": "array", "required": True},
            "riskLevel": {"type": "string", "required": True}
        },
        "prompt_template": """Map current and future business models. Generate two strategic prototypes (Three Horizons) and a 150-word narrative pitch aligned to stakeholder goals. Score ESG/EDI/SDG relevance and risk.

Business Description:
{business_idea}

Business Model:
{model}

Scenarios:
{scenarios}

ESG Tags:
{esgTags}

Risk Level:
{riskLevel}

Generate:
1. Business Model Canvas snapshot (formatted as a table)
2. Two strategic horizon outlines (Horizon 1: Now, Horizon 2: Next, Horizon 3: Future)
3. A compelling 150-word narrative pitch
4. ESG/EDI/SDG alignment score on a scale of 1-10
5. Strategic risk matrix identifying key risks and mitigations
""",
        "next_phase": "deliver"
    },
    "deliver": {
        "inputs": {
            "business_idea": {"type": "string", "required": True},
            "actions": {"type": "array", "required": True},
            "owners": {"type": "array", "required": True},
            "risks": {"type": "array", "required": True},
            "feedbackSystem": {"type": "string", "required": True}
        },
        "prompt_template": """Generate a full 90-day roadmap based on actions, owners, and risk data. Output OKRs, a pre-mortem risk index, and RAG status dashboard for each strategic domain.

Business Description:
{business_idea}

Actions:
{actions}

Owners:
{owners}

Risks:
{risks}

Feedback System:
{feedbackSystem}

Generate:
1. 90-Day Action Plan with timeline
2. OKRs (validated and prioritized)
3. Pre-Mortem Risk Index
4. RAG status dashboard setup
5. Feedback loop triggers and schedule
""",
        "next_phase": "complete"
    }
}

def get_db_connection():
    conn = sqlite3.connect(app.config['DATABASE'])
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    c = conn.cursor()
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    ''')
    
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

with app.app_context():
    init_db()

@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({"error": "Username and password are required"}), 400
    
    conn = get_db_connection()
    c = conn.cursor()
    
    c.execute("SELECT * FROM users WHERE username = ?", (username,))
    if c.fetchone() is not None:
        conn.close()
        return jsonify({"error": "Username already exists"}), 409
    
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    
    c.execute(
        "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
        (username, password_hash, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()
    
    access_token = create_access_token(identity=username)
    
    return jsonify({
        "message": "User registered successfully",
        "access_token": access_token
    }), 201

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({"error": "Username and password are required"}), 400
    
    conn = get_db_connection()
    c = conn.cursor()
    
    c.execute("SELECT * FROM users WHERE username = ?", (username,))
    user = c.fetchone()
    conn.close()
    
    if not user:
        return jsonify({"error": "Invalid credentials"}), 401
    
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    if password_hash != user['password_hash']:
        return jsonify({"error": "Invalid credentials"}), 401
    
    access_token = create_access_token(identity=username)
    
    return jsonify({
        "message": "Login successful",
        "access_token": access_token
    })

@app.route('/api/create_session', methods=['POST'])
@jwt_required()
def create_session():
    username = get_jwt_identity()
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
    
    return jsonify({"session_id": session_id})

@app.route('/api/sessions', methods=['GET'])
@jwt_required()
def get_user_sessions():
    username = get_jwt_identity()
    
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
    
    return jsonify({"sessions": user_sessions})

def fix_truncated_json(response: str) -> str:
    cleaned_response = re.sub(r'```(json)?\s*|\s*```', '', response)
    
    try:
        json.loads(cleaned_response)
        return cleaned_response
    except json.JSONDecodeError:
        try:
            json_pattern = r'\{(?:[^{}]|(?:\{(?:[^{}]|(?:\{(?:[^{}])*\}))*\}))*\}'
            matches = list(re.finditer(json_pattern, cleaned_response, re.DOTALL))
            if matches:
                largest_match = max(matches, key=lambda m: len(m.group(0)))
                potential_json = largest_match.group(0)
                json.loads(potential_json)
                return potential_json
        except:
            pass
        
        try:
            open_braces = cleaned_response.count('{')
            close_braces = cleaned_response.count('}')
            
            if open_braces > close_braces:
                missing_braces = open_braces - close_braces
                repaired_json = cleaned_response + '}' * missing_braces
                
                json.loads(repaired_json)
                return repaired_json
        except:
            pass
            
        try:
            last_opening_brace = cleaned_response.rfind('{')
            if last_opening_brace >= 0:
                partial_json = cleaned_response[last_opening_brace:]
                minimal_json = partial_json + '}'
                json.loads(minimal_json)
                return minimal_json
        except:
            pass
            
        try:
            match = re.search(r'\{.*?\}', cleaned_response, re.DOTALL)
            if match:
                potential_json = match.group(0)
                json.loads(potential_json)
                return potential_json
        except:
            pass
            
        return response

@celery.task
def generate_ai_content(prompt, model="gpt-4-turbo"):
    try:
        response = openai.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "You are a strategic business analyst expert. Always respond with valid, complete JSON."},
                {"role": "user", "content": prompt + "\n\nIMPORTANT: Format your entire response as a valid JSON object without markdown code blocks."}
            ],
            temperature=0.7,
            max_tokens=4096,
        )
        parsed = response.choices[0].message.content
        fixed_json = fix_truncated_json(parsed)
        
        try:
            json.loads(fixed_json)
            return fixed_json
        except:
            error_msg = {"error": "Unable to parse response as JSON. The API response might be corrupted."}
            return json.dumps(error_msg)
            
    except Exception as e:
        error_response = {"error": f"API error: {str(e)}"}
        return json.dumps(error_response)

@app.route('/api/suggest', methods=['POST'])
@jwt_required()
def suggest_factors():
    data = request.json
    business_description = data.get('business_description', '')
    phase = data.get('phase', 'all')
    session_id = data.get('session_id')
    
    if not business_description:
        return jsonify({"error": "Business description is required"}), 400
    
    if session_id:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute(
            "UPDATE sessions SET business_idea = ? WHERE id = ?",
            (business_description, session_id)
        )
        conn.commit()
        conn.close()
    
    suggestions = {}
    
    if phase == 'discover' or phase == 'all':
        discover_prompt = f"""
Based on this business description: "{business_description}", 
generate practical suggestions for the Discover phase of strategic planning.

Please provide:
1. 5-8 key PESTLE factors (Political, Economic, Social, Technological, Legal, Environmental)
2. 3-5 possible competitors with their strategic positions
3. 4-6 key stakeholders with their influence (High/Medium/Low) and interest (High/Medium/Low) levels
4. 5-7 emerging trends or signals that could affect this business

Format your response as valid JSON with these exact keys:
{{
  "pestle": ["factor1", "factor2", ...],
  "competitors": [
    {{"name": "Competitor Name", "position": "Strategic position description"}},
    ...
  ],
  "stakeholders": [
    {{"name": "Stakeholder Name", "influence": "High/Medium/Low", "interest": "High/Medium/Low"}},
    ...
  ],
  "signals": ["signal1", "signal2", ...]
}}
"""
        discover_task = generate_ai_content.delay(discover_prompt)
        discover_result = discover_task.get(timeout=60)
        try:
            suggestions["discover"] = json.loads(discover_result)
        except:
            suggestions["discover"] = {
                "error": "Failed to parse discover suggestions. Please try again."
            }
    
    if phase == 'define' or phase == 'all':
        define_prompt = f"""
Based on this business description: "{business_description}", 
generate practical suggestions for the Define phase of strategic planning.

Please provide:
1. A concise core challenge statement that the business might face
2. 5-7 key assumptions that might underlie their strategy
3. A clear goal definition that aligns with the business description

Format your response as valid JSON with these exact keys:
{{
  "challenge": "Core challenge statement",
  "assumptions": ["assumption1", "assumption2", ...],
  "goalDefinition": "Clear goal definition"
}}
"""
        define_task = generate_ai_content.delay(define_prompt)
        define_result = define_task.get(timeout=60)
        try:
            suggestions["define"] = json.loads(define_result)
        except:
            suggestions["define"] = {
                "error": "Failed to parse define suggestions. Please try again."
            }
    
    if phase == 'develop' or phase == 'all':
        develop_prompt = f"""
Based on this business description: "{business_description}", 
generate practical suggestions for the Develop phase of strategic planning.

Please provide:
1. A concise business model description
2. 3-4 potential future scenarios with brief descriptions
3. 3-5 relevant ESG/SDG tags from this list: Environmental, Social, Governance, SDG-Climate, SDG-Poverty, SDG-Health, SDG-Education, SDG-Equality, SDG-Innovation
4. An appropriate risk level (Low/Medium/High)

Format your response as valid JSON with these exact keys:
{{
  "model": "Business model description",
  "scenarios": [
    {{"name": "Scenario Name", "description": "Brief description"}},
    ...
  ],
  "esgTags": ["tag1", "tag2", ...],
  "riskLevel": "Low/Medium/High"
}}
"""
        develop_task = generate_ai_content.delay(develop_prompt)
        develop_result = develop_task.get(timeout=60)
        try:
            suggestions["develop"] = json.loads(develop_result)
        except:
            suggestions["develop"] = {
                "error": "Failed to parse develop suggestions. Please try again."
            }
    
    if phase == 'deliver' or phase == 'all':
        deliver_prompt = f"""
Based on this business description: "{business_description}", 
generate practical suggestions for the Deliver phase of strategic planning.

Please provide:
1. 5-7 key actions with priority levels (High/Medium/Low)
2. 3-5 potential action owners with their roles
3. 4-6 implementation risks with impact (High/Medium/Low) and likelihood (High/Medium/Low)
4. A recommended feedback system frequency (Weekly/Monthly/Quarterly)

Format your response as valid JSON with these exact keys:
{{
  "actions": [
    {{"name": "Action Name", "priority": "High/Medium/Low"}},
    ...
  ],
  "owners": [
    {{"name": "Owner Name", "role": "Role description"}},
    ...
  ],
  "risks": [
    {{"name": "Risk description", "impact": "High/Medium/Low", "likelihood": "High/Medium/Low"}},
    ...
  ],
  "feedbackSystem": "Weekly/Monthly/Quarterly"
}}
"""
        deliver_task = generate_ai_content.delay(deliver_prompt)
        deliver_result = deliver_task.get(timeout=60)
        try:
            suggestions["deliver"] = json.loads(deliver_result)
        except:
            suggestions["deliver"] = {
                "error": "Failed to parse deliver suggestions. Please try again."
            }
    
    if phase != 'all':
        return jsonify({phase: suggestions[phase]})
    
    return jsonify(suggestions)

def process_phase(phase_name, session_id, inputs):
    username = get_jwt_identity()
    
    if phase_name not in PHASE_SCHEMAS:
        return jsonify({"error": f"Invalid phase: {phase_name}"}), 400
    
    conn = get_db_connection()
    c = conn.cursor()
    
    c.execute("SELECT * FROM sessions WHERE id = ?", (session_id,))
    session = c.fetchone()
    
    if not session:
        conn.close()
        return jsonify({"error": "Invalid session"}), 400
    
    if session['user_id'] != username:
        conn.close()
        return jsonify({"error": "Unauthorized access to session"}), 403
    
    business_idea = session['business_idea']
    
    inputs_with_business = {**inputs, "business_idea": business_idea or "N/A"}

    formatted_inputs = {}
    schema = PHASE_SCHEMAS[phase_name]['inputs']
    
    for key, config in schema.items():
        if key not in inputs_with_business and config.get('required', False):
            conn.close()
            return jsonify({"error": f"Missing required input: {key}"}), 400
            
        value = inputs_with_business.get(key)
        
        if isinstance(value, list):
            formatted_inputs[key] = json.dumps(value, indent=2)
        else:
            formatted_inputs[key] = value
    formatted_inputs['business_idea'] = business_idea
    
    prompt = PHASE_SCHEMAS[phase_name]['prompt_template'].format(**formatted_inputs)
    
    
    task = generate_ai_content.delay(prompt)
    result = task.get(timeout=300)
    
    next_phase = PHASE_SCHEMAS[phase_name]['next_phase']
    c.execute(
        "UPDATE sessions SET current_phase = ? WHERE id = ?", 
        (next_phase, session_id)
    )
    
    c.execute(
        "INSERT INTO phase_data (session_id, phase, inputs, outputs, completed_at) VALUES (?, ?, ?, ?, ?)",
        (session_id, phase_name, json.dumps(inputs), result, datetime.now().isoformat())
    )
    
    conn.commit()
    conn.close()
    
    response = {
        "result": result,
    }
    
    if next_phase != "complete":
        response["next_phase"] = next_phase
    else:
        response["status"] = "complete"
        
    return jsonify(response)

@app.route('/api/discover', methods=['POST'])
@jwt_required()
def discover_phase():
    data = request.json
    session_id = data.get('session_id')
    input_data = data.get('inputs', {})

    
    inputs = {
        "pestle": input_data.get('pestle', []),
        "competitors": input_data.get('competitors', []),
        "stakeholders": input_data.get('stakeholders', []),
        "signals": input_data.get('signals', [])
    }
    
    return process_phase("discover", session_id, inputs)

@app.route('/api/define', methods=['POST'])
@jwt_required()
def define_phase():
    data = request.json
    session_id = data.get('session_id')
    input_data = data.get('inputs', {})
    
    inputs = {
        "challenge": input_data.get('challenge', ""),
        "assumptions": input_data.get('assumptions', []),
        "goalDefinition": input_data.get('goalDefinition', "")
    }
    
    return process_phase("define", session_id, inputs)

@app.route('/api/develop', methods=['POST'])
@jwt_required()
def develop_phase():
    data = request.json
    session_id = data.get('session_id')
    input_data = data.get('inputs', {})
    
    inputs = {
        "model": input_data.get('model', ""),
        "scenarios": input_data.get('scenarios', []),
        "esgTags": input_data.get('esgTags', []),
        "riskLevel": input_data.get('riskLevel', "Medium")
    }
    
    return process_phase("develop", session_id, inputs)

@app.route('/api/deliver', methods=['POST'])
@jwt_required()
def deliver_phase():
    data = request.json
    session_id = data.get('session_id')
    input_data = data.get('inputs', {})
    
    inputs = {
        "actions": input_data.get('actions', []),
        "owners": input_data.get('owners', []),
        "risks": input_data.get('risks', []),
        "feedbackSystem": input_data.get('feedbackSystem', "Monthly")
    }
    
    return process_phase("deliver", session_id, inputs)

@app.route('/api/business_idea', methods=['GET'])
@jwt_required()
def get_business_idea():
    session_id = request.args.get('session_id')
    
    conn = get_db_connection()
    c = conn.cursor()

    cur_session = c.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
    session = cur_session if cur_session else None
    conn.close()
    
    if session and session['business_idea']:
        return jsonify({"business_idea": session['business_idea']})
    else:
        return jsonify({"error": "No business idea found for this session"}), 404

@app.route('/api/export', methods=['GET'])
@jwt_required()
def export_session():
    session_id = request.args.get('session_id')
    username = get_jwt_identity()
    
    conn = get_db_connection()
    c = conn.cursor()
    
    c.execute("SELECT * FROM sessions WHERE id = ?", (session_id,))
    session = c.fetchone()
    
    if not session:
        conn.close()
        return jsonify({"error": "Invalid session"}), 400
    
    if session['user_id'] != username:
        conn.close()
        return jsonify({"error": "Unauthorized access to session"}), 403
    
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
        
    return jsonify(full_session_data)

@app.route('/', methods=['GET'])
def index():
    return send_from_directory('static', 'index.html')

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        "status": "ok",
        "timestamp": datetime.now().isoformat()
    })

@celery.task
def cleanup_expired_sessions():
    conn = sqlite3.connect(app.config['DATABASE'])
    c = conn.cursor()
    
    current_time = datetime.now().isoformat()
    
    c.execute("SELECT id FROM sessions WHERE expires_at < ?", (current_time,))
    expired_sessions = [row[0] for row in c.fetchall()]
    
    for session_id in expired_sessions:
        c.execute("DELETE FROM phase_data WHERE session_id = ?", (session_id,))
    
    c.execute("DELETE FROM sessions WHERE expires_at < ?", (current_time,))
    
    conn.commit()
    conn.close()
    
    return f"Deleted {len(expired_sessions)} expired sessions"

def open_browser():
    port = int(os.getenv('PORT', 5050))
    webbrowser.open(f'http://localhost:{port}')

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5050))
    debug = os.getenv('DEBUG', 'False').lower() == 'true'
    
    if not debug:
        Timer(1.5, open_browser).start()
    
    if os.getenv("ENVIRONMENT") == "production":
        pass
    else:
        app.run(host='0.0.0.0', port=port, debug=debug)