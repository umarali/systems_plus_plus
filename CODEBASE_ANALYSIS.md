# Comprehensive Codebase Analysis
## Strategic Planning Tool - systems_plus_plus

---

## 1. HIGH-LEVEL ARCHITECTURE OVERVIEW

### What Does This Application Do?

**Purpose**: This is a **Strategic Business Planning Tool** that guides users through a structured 4-phase strategic planning process using AI-powered analysis. It helps businesses develop comprehensive strategic plans by:

1. **Discover Phase**: Analyzing external environment (PESTLE, competitors, stakeholders, signals)
2. **Define Phase**: Framing strategic problems, defining goals, and creating Theory of Change
3. **Develop Phase**: Developing business models, scenarios, and ESG assessments
4. **Deliver Phase**: Creating implementation roadmaps with actions, owners, and risk mitigation

**Main Functionality**:
- User authentication and session management
- Multi-phase strategic planning workflow
- AI-powered content generation (using OpenAI GPT-4)
- Session persistence and export capabilities
- AI suggestions for each phase

### Architecture Pattern

**Pattern**: **Layered Monolithic Architecture** with clear separation of concerns

```
┌─────────────────────────────────────┐
│         Frontend (Static HTML)      │
│      (Single Page Application)      │
└──────────────┬──────────────────────┘
               │ HTTP/REST API
┌──────────────▼──────────────────────┐
│      API Layer (Flask Blueprints)    │
│  - auth.py, phases.py, sessions.py   │
└──────────────┬──────────────────────┘
               │
┌──────────────▼──────────────────────┐
│      Service Layer                   │
│  - PhaseService, SuggestionService  │
└──────────────┬──────────────────────┘
               │
┌──────────────▼──────────────────────┐
│      Model Layer                      │
│  - User, Session, Database            │
└──────────────┬──────────────────────┘
               │
┌──────────────▼──────────────────────┐
│   Background Tasks (Celery)          │
│   - AI Content Generation            │
└──────────────────────────────────────┘
```

### Tech Stack Breakdown

**Backend**:
- **Flask** (Python web framework) - Main application server
- **Flask-JWT-Extended** - Authentication via JSON Web Tokens
- **Flask-CORS** - Cross-Origin Resource Sharing
- **Flask-Limiter** - Rate limiting (using Redis)
- **SQLite** - Relational database
- **Celery** - Asynchronous task queue for AI processing
- **Redis** - Message broker for Celery + rate limiting storage
- **OpenAI API** - GPT-4 for AI content generation

**Frontend**:
- **Vanilla JavaScript** (no framework)
- **Tailwind CSS** - Utility-first CSS framework
- **Font Awesome** - Icons

**Infrastructure**:
- **Python 3.11+** (based on __pycache__ files)
- **Redis** - Required for Celery and rate limiting

### How Components Communicate

1. **Client → Server**: HTTP REST API calls with JWT authentication
2. **API → Services**: Direct function calls (synchronous)
3. **Services → AI**: Celery tasks (asynchronous) via Redis broker
4. **Services → Database**: Direct SQLite connections via models
5. **Frontend State**: Managed in JavaScript (localStorage for auth token, in-memory for form data)

---

## 2. DETAILED COMPONENT ANALYSIS

### 2.1 Application Entry Point (`app.py`)

**Purpose**: Application factory pattern - creates and configures the Flask app

**Key Functions**:
- `create_app(config_class=Config)`: Factory function that:
  - Initializes Flask app with configuration
  - Sets up JWT authentication
  - Configures rate limiting (using Redis)
  - Enables CORS
  - Initializes database
  - Registers API blueprints
  - Initializes Celery for async tasks
  - Returns app and celery instances

**Dependencies**:
- Flask, Flask-CORS, Flask-JWT-Extended, Flask-Limiter
- Config class
- Database initialization
- Blueprint registration
- Celery initialization

**Interactions**:
- Called by `main.py` or can be used with WSGI server
- Registers all blueprints from `api/__init__.py`
- Initializes database schema on startup

---

### 2.2 Configuration (`config.py`)

**Purpose**: Centralized configuration management using environment variables

**Key Settings**:
- Flask: SECRET_KEY, DEBUG, PORT
- Database: DATABASE_PATH
- JWT: JWT_SECRET_KEY, token expiration (24 hours)
- Celery: Broker URL (Redis), serialization settings
- CORS: ALLOWED_ORIGINS
- OpenAI: API key

**Environment Variables Required**:
- `SECRET_KEY` - Flask secret key
- `JWT_SECRET_KEY` - JWT signing key
- `REDIS_URL` - Redis connection string
- `OPENAI_API_KEY` - OpenAI API key
- `ALLOWED_ORIGINS` - Comma-separated allowed origins
- `DATABASE_PATH` - SQLite database file path
- `PORT` - Server port (default: 5050)
- `DEBUG` - Debug mode (True/False)
- `ENVIRONMENT` - Environment name (development/production)

---

### 2.3 API Layer

#### 2.3.1 API Blueprint Registration (`api/__init__.py`)

**Purpose**: Central registration point for all API endpoints

**Structure**:
- Creates main `api_bp` blueprint with `/api` prefix
- Registers sub-blueprints: `auth_bp`, `sessions_bp`, `phases_bp`
- Provides `/api/health` endpoint

**Key Function**: `register_blueprints(app)` - Called during app initialization

---

#### 2.3.2 Authentication API (`api/auth.py`)

**Purpose**: User registration and login

**Endpoints**:
- `POST /api/register`: Create new user account
  - Validates username/password
  - Hashes password (SHA-256)
  - Creates user in database
  - Returns JWT access token
  
- `POST /api/login`: Authenticate user
  - Validates credentials
  - Returns JWT access token

**Dependencies**:
- `models.user.User` - User model for database operations
- Flask-JWT-Extended for token generation

**Security Notes**:
- ⚠️ **WEAKNESS**: Uses SHA-256 for password hashing (not bcrypt/argon2)
- Passwords stored as hexdigest (vulnerable to rainbow tables)
- No password complexity requirements
- JWT tokens expire after 24 hours

---

#### 2.3.3 Sessions API (`api/sessions.py`)

**Purpose**: Manage strategic planning sessions

**Endpoints**:
- `POST /api/create_session`: Create new planning session
  - Requires JWT authentication
  - Creates session with UUID
  - Sets initial phase to "discover"
  - Sets expiration (7 days)
  
- `GET /api/sessions`: Get all active sessions for user
  - Returns sessions with metadata (phase, created_at, business_idea)
  - Filters expired sessions
  
- `POST /api/suggest`: Generate AI suggestions for phase inputs
  - Takes business description and phase name
  - Uses SuggestionService to generate phase-specific suggestions
  - Can update session's business_idea
  
- `GET /api/business_idea`: Get business idea for a session
  
- `GET /api/export`: Export complete session data
  - Returns all phases with inputs and outputs
  - Validates session ownership

**Dependencies**:
- `models.session.Session` - Session model
- `services.suggestion_service.SuggestionService` - AI suggestion generation
- `ta_asks_p.generate.generate_ai_content` - Celery task

---

#### 2.3.4 Phases API (`api/phases.py`)

**Purpose**: Process each strategic planning phase

**Endpoints**:
- `POST /api/discover`: Process Discover phase
- `POST /api/define`: Process Define phase
- `POST /api/develop`: Process Develop phase
- `POST /api/deliver`: Process Deliver phase

**Common Flow for Each Endpoint**:
1. Validate JWT token
2. Extract session_id and inputs from request
3. Validate session ownership
4. Call `PhaseService.process_phase()`
5. Return AI-generated results

**Dependencies**:
- `services.phase_service.PhaseService` - Phase processing logic
- `models.session.Session` - Session validation

---

### 2.4 Service Layer

#### 2.4.1 Phase Service (`services/phase_service.py`)

**Purpose**: Core business logic for processing strategic planning phases

**Key Method**: `process_phase(phase_name, session_id, inputs)`

**Process Flow**:
1. Validates phase name against `PHASE_SCHEMAS`
2. Validates session exists and user owns it
3. Retrieves business_idea from session
4. Validates inputs against phase schema
5. Formats inputs (JSON for arrays)
6. Generates prompt from template
7. Calls Celery task `generate_ai_content.delay()`
8. Waits for result (timeout: 300 seconds)
9. Updates session to next phase
10. Stores phase data (inputs + outputs)
11. Returns response with results and next phase

**Dependencies**:
- `schemas.phase_schemas.PHASE_SCHEMAS` - Phase definitions
- `models.session.Session` - Session operations
- `ta_asks_p.generate.generate_ai_content` - AI task

**Business Rules**:
- Phases must be completed sequentially
- Each phase has required inputs (validated)
- Phase progression: discover → define → develop → deliver → complete
- AI generation is synchronous (waits for result)

---

#### 2.4.2 Suggestion Service (`services/suggestion_service.py`)

**Purpose**: Generate AI-powered suggestions for phase inputs

**Key Methods**:
- `generate_discover_suggestions()`: PESTLE, competitors, stakeholders, signals
- `generate_define_suggestions()`: Challenge, assumptions, goal definition
- `generate_develop_suggestions()`: Business model, scenarios, ESG tags, risk level
- `generate_deliver_suggestions()`: Actions, owners, risks, feedback system
- `generate_suggestions()`: Orchestrates all phase suggestions

**Process**:
1. Takes business description
2. Generates phase-specific prompts
3. Calls Celery task for each phase (if phase='all' or specific phase)
4. Parses JSON responses
5. Returns structured suggestions

**Dependencies**:
- Celery task function (passed as parameter)
- `models.session.Session` - For updating business_idea

---

### 2.5 Model Layer

#### 2.5.1 Database (`models/db.py`)

**Purpose**: Database connection management and initialization

**Key Functions**:
- `get_db_connection()`: Gets or creates database connection
  - Uses Flask's `g` for request-scoped connections
  - Handles closed connections gracefully
  - Returns connection with Row factory
  
- `init_db()`: Creates database schema
  - Creates `users` table
  - Creates `sessions` table
  - Creates `phase_data` table
  
- `close_db()`: Closes connection on request teardown

**Database Schema**:

```sql
users:
  - username (TEXT PRIMARY KEY)
  - password_hash (TEXT NOT NULL)
  - created_at (TEXT NOT NULL)

sessions:
  - id (TEXT PRIMARY KEY) -- UUID
  - user_id (TEXT NOT NULL) -- FK to users.username
  - created_at (TEXT NOT NULL)
  - current_phase (TEXT NOT NULL)
  - business_idea (TEXT)
  - expires_at (TEXT NOT NULL)

phase_data:
  - id (INTEGER PRIMARY KEY AUTOINCREMENT)
  - session_id (TEXT NOT NULL) -- FK to sessions.id
  - phase (TEXT NOT NULL)
  - inputs (TEXT NOT NULL) -- JSON string
  - outputs (TEXT NOT NULL) -- JSON string
  - completed_at (TEXT NOT NULL)
```

**Dependencies**: SQLite3, Flask's `g` and `current_app`

---

#### 2.5.2 User Model (`models/user.py`)

**Purpose**: User authentication and management

**Key Methods**:
- `get_by_username(username)`: Retrieve user by username
- `create(username, password)`: Create new user
  - Checks for duplicate username
  - Hashes password (SHA-256)
  - Creates JWT token
  - Returns (success: bool, result: token/error)
  
- `authenticate(username, password)`: Verify credentials
  - Validates password hash
  - Returns JWT token on success

**Dependencies**:
- `models.db.get_db_connection()` - Database access
- `flask_jwt_extended.create_access_token` - Token generation
- `hashlib` - Password hashing

---

#### 2.5.3 Session Model (`models/session.py`)

**Purpose**: Strategic planning session management

**Key Methods**:
- `create(username)`: Create new session
  - Generates UUID
  - Sets initial phase to "discover"
  - Sets 7-day expiration
  
- `get_user_sessions(username)`: Get all active sessions
  - Filters expired sessions
  
- `get_session(session_id)`: Get session by ID
  
- `update_business_idea(session_id, business_idea)`: Update business idea
  
- `update_phase(session_id, new_phase)`: Update current phase
  
- `store_phase_data(session_id, phase_name, inputs, outputs)`: Store phase results
  
- `export_session(session_id)`: Export complete session data
  
- `cleanup_expired()`: Delete expired sessions and their data

**Dependencies**:
- `models.db.get_db_connection()` - Database access
- `uuid` - Session ID generation
- `json` - Input/output serialization

---

### 2.6 Schemas (`schemas/phase_schemas.py`)

**Purpose**: Defines the structure and prompts for each strategic planning phase

**Structure**: `PHASE_SCHEMAS` dictionary with 4 phases:

1. **discover**:
   - Inputs: business_idea, pestle (array), competitors (array), stakeholders (array), signals (array)
   - Output: PESTLE summary, SWOT analysis, Cynefin classification, stakeholder matrix, signal map
   - Next phase: "define"

2. **define**:
   - Inputs: business_idea, challenge, assumptions (array), goalDefinition
   - Output: Problem reframing, Theory of Change, OKRs, tension summary
   - Next phase: "develop"

3. **develop**:
   - Inputs: business_idea, model, scenarios (array), esgTags (array), riskLevel
   - Output: Business Model Canvas, Three Horizons, narrative pitch, ESG score, risk matrix
   - Next phase: "deliver"

4. **deliver**:
   - Inputs: business_idea, actions (array), owners (array), risks (array), feedbackSystem
   - Output: 90-day roadmap, OKRs, pre-mortem risk index, RAG dashboard, feedback triggers
   - Next phase: "complete"

**Usage**: Referenced by `PhaseService` for validation and prompt generation

---

## 2A. DETAILED 4-PHASE WORKFLOW ANALYSIS

This section provides an in-depth breakdown of each strategic planning phase: what functions they perform, how they're internally achieved, and how they connect together.

---

### Phase 1: DISCOVER - External Environment Analysis

#### Functions Performed

**Primary Purpose**: Analyze the external business environment to understand context, opportunities, and threats before defining strategy.

**Specific Functions**:
1. **PESTLE Analysis**: Evaluates Political, Economic, Social, Technological, Legal, and Environmental factors affecting the business
2. **Competitor Analysis**: Identifies key competitors and their strategic positions
3. **Stakeholder Mapping**: Maps stakeholders by influence and interest levels
4. **Signal Scanning**: Identifies emerging trends, opportunities, or threats
5. **SWOT Analysis (External)**: Analyzes external opportunities and threats
6. **Cynefin Classification**: Categorizes the business problem's complexity (Simple, Complicated, Complex, Chaotic)
7. **Opportunity Mapping**: Creates a visual map of identified opportunities

#### How It's Internally Achieved

**Input Collection** (Frontend → API):
```
User Input Form (static/index.html)
├── PESTLE Factors: Array of strings (e.g., ["Rising interest rates", "GDPR compliance"])
├── Competitors: Array of objects [{name: "Competitor A", position: "Market leader"}]
├── Stakeholders: Array of objects [{name: "Investors", influence: "High", interest: "High"}]
└── Signals: Array of strings (e.g., ["AI adoption trend", "Remote work shift"])
```

**API Processing** (`api/phases.py`):
```python
@phases_bp.route('/discover', methods=['POST'])
@jwt_required()
def discover_phase():
    # 1. Extract inputs from request
    inputs = {
        "pestle": input_data.get('pestle', []),
        "competitors": input_data.get('competitors', []),
        "stakeholders": input_data.get('stakeholders', []),
        "signals": input_data.get('signals', [])
    }
    # 2. Validate session ownership
    # 3. Call PhaseService
    return PhaseService.process_phase("discover", session_id, inputs)
```

**Service Layer Processing** (`services/phase_service.py`):
```python
def process_phase("discover", session_id, inputs):
    # 1. Validate phase name exists in PHASE_SCHEMAS
    # 2. Retrieve session from database
    # 3. Validate session belongs to user
    # 4. Get business_idea from session
    # 5. Merge business_idea into inputs
    # 6. Validate required inputs against schema
    # 7. Format inputs (convert arrays to JSON strings)
    # 8. Generate prompt from template
```

**Prompt Generation**:
```
Template: PHASE_SCHEMAS["discover"]["prompt_template"]
Variables filled:
  - {business_idea}: From session.business_idea
  - {pestle}: JSON-formatted array
  - {competitors}: JSON-formatted array
  - {stakeholders}: JSON-formatted array
  - {signals}: JSON-formatted array

Result: Complete prompt string sent to AI
```

**AI Processing** (`ta_asks_p/generate.py`):
```python
@shared_task
def generate_ai_content(prompt):
    # 1. Call OpenAI Chat Completions API
    # 2. System prompt: "You are a strategic business analyst expert..."
    # 3. User prompt: Generated template with filled variables
    # 4. Model: gpt-4-turbo
    # 5. Temperature: 0.7 (balanced creativity)
    # 6. Max tokens: 4096
    # 7. Receive response
    # 8. Fix truncated JSON if needed
    # 9. Return JSON string
```

**Response Processing**:
```python
# AI returns JSON with:
{
  "pestle_summary": {...},
  "swot_analysis": {
    "opportunities": [...],
    "threats": [...]
  },
  "cynefin_classification": {
    "category": "Complex",
    "reasoning": "..."
  },
  "stakeholder_matrix": [...],
  "opportunity_signal_map": [...]
}
```

**Data Persistence**:
```python
# Store in phase_data table:
- session_id: Links to session
- phase: "discover"
- inputs: JSON string of user inputs
- outputs: JSON string of AI response
- completed_at: Timestamp

# Update session:
- current_phase: "discover" → "define"
```

**Frontend Display**:
- Parse JSON response
- Convert to markdown HTML
- Display in results section
- Show "Continue to Define Phase" button

#### Internal Data Flow

```
User Input
    ↓
Frontend Form Validation
    ↓
POST /api/discover (JWT auth)
    ↓
api/phases.py: discover_phase()
    ├─ Validate JWT token
    ├─ Extract session_id, inputs
    └─ Validate session ownership
    ↓
services/phase_service.py: process_phase()
    ├─ Validate phase schema
    ├─ Get session from DB
    ├─ Get business_idea from session
    ├─ Validate inputs
    ├─ Format inputs (arrays → JSON)
    └─ Generate prompt from template
    ↓
ta_asks_p/generate.py: generate_ai_content.delay()
    ├─ Queue task in Redis (Celery)
    └─ Wait for result (synchronous wait, timeout 300s)
    ↓
Celery Worker Process
    ├─ Pick task from Redis queue
    ├─ Call OpenAI API
    ├─ Receive response
    ├─ Fix truncated JSON
    └─ Return JSON string
    ↓
PhaseService receives result
    ├─ Update session.current_phase = "define"
    ├─ Store phase_data (inputs + outputs)
    └─ Return response to API
    ↓
API returns JSON response
    ↓
Frontend displays results
    └─ Update UI, show next phase button
```

---

### Phase 2: DEFINE - Strategic Problem Framing

#### Functions Performed

**Primary Purpose**: Frame the strategic problem clearly, identify leverage points, and establish clear goals and success metrics.

**Specific Functions**:
1. **Problem Reframing**: Restates the core challenge in a way that reveals new solutions
2. **Theory of Change**: Maps inputs → outputs → outcomes (causal logic chain)
3. **OKR Generation**: Creates 3 initial Objectives and Key Results
4. **Tension Analysis**: Identifies competing priorities and polarities
5. **Leverage Point Identification**: Finds strategic intervention points with maximum impact

#### How It's Internally Achieved

**Input Collection**:
```
User Input Form
├── Challenge: String (core strategic problem description)
├── Assumptions: Array of strings (key assumptions underlying strategy)
└── Goal Definition: String (what success looks like)
```

**Processing Flow**:
```python
# Similar to Discover phase, but:
1. Inputs extracted: challenge, assumptions, goalDefinition
2. Business idea retrieved from session (carried forward)
3. Prompt template: PHASE_SCHEMAS["define"]["prompt_template"]
4. AI generates:
   - Problem Reframing Statement
   - Theory of Change (structured)
   - 3 OKRs with key results
   - Tension summary + polarity mapping
```

**Key Differences from Discover**:
- **Input Type**: More narrative (challenge, goal) vs. structured lists
- **AI Focus**: Problem-solving and goal-setting vs. environmental analysis
- **Output Format**: More structured (OKRs, Theory of Change) vs. analytical summaries

**Data Flow**:
```
User Input (challenge, assumptions, goal)
    ↓
POST /api/define
    ↓
PhaseService.process_phase("define", ...)
    ├─ Get business_idea from session
    ├─ Get discover phase outputs (if available) for context
    └─ Generate prompt with challenge + assumptions + goal
    ↓
AI generates Theory of Change + OKRs
    ↓
Store outputs, update phase to "develop"
```

**Connection to Discover Phase**:
- Uses `business_idea` from session (set in Discover or suggestions)
- May reference Discover outputs (PESTLE, SWOT) in prompt context
- Builds on external analysis to define internal strategy

---

### Phase 3: DEVELOP - Strategic Options Development

#### Functions Performed

**Primary Purpose**: Develop strategic options, model future scenarios, and assess business model viability with ESG considerations.

**Specific Functions**:
1. **Business Model Canvas**: Maps 9 key components (value proposition, customer segments, channels, etc.)
2. **Three Horizons Planning**: 
   - Horizon 1: Current business (now)
   - Horizon 2: Emerging opportunities (next 2-3 years)
   - Horizon 3: Future vision (5+ years)
3. **Scenario Planning**: Models different future scenarios
4. **ESG/EDI/SDG Assessment**: Scores alignment with Environmental, Social, Governance factors and UN SDGs
5. **Risk Matrix**: Identifies strategic risks and mitigation strategies
6. **Narrative Pitch**: Creates 150-word compelling narrative

#### How It's Internally Achieved

**Input Collection**:
```
User Input Form
├── Model: String (current business model description)
├── Scenarios: Array of objects [{name: "Scenario A", description: "..."}]
├── ESG Tags: Array of selected tags ["Environmental", "SDG-Climate", ...]
└── Risk Level: String ("Low", "Medium", "High")
```

**Processing Flow**:
```python
# Unique aspects:
1. Business model description (narrative input)
2. Multiple scenarios (array of future states)
3. ESG tag selection (predefined tags)
4. Risk appetite selection (dropdown)

# AI Processing:
- Generates Business Model Canvas (9 components as table)
- Creates Three Horizons outline (structured timeline)
- Scores ESG alignment (1-10 scale)
- Creates risk matrix (risks × mitigations)
- Generates narrative pitch (150 words)
```

**ESG Tag Processing**:
```python
# Frontend: User clicks tags to select
selectedEsgTags = ["Environmental", "SDG-Climate", "Social"]

# Stored in formData.develop.esgTags
# Sent to API as array
# Included in prompt: "ESG Tags: {esgTags}"
# AI uses to assess alignment and score
```

**Three Horizons Generation**:
```
AI generates structured output:
{
  "horizon_1_now": {
    "description": "Current business model...",
    "timeline": "0-12 months",
    "focus": "..."
  },
  "horizon_2_next": {
    "description": "Emerging opportunities...",
    "timeline": "2-3 years",
    "focus": "..."
  },
  "horizon_3_future": {
    "description": "Future vision...",
    "timeline": "5+ years",
    "focus": "..."
  }
}
```

**Data Flow**:
```
User Input (model, scenarios, ESG tags, risk level)
    ↓
POST /api/develop
    ↓
PhaseService.process_phase("develop", ...)
    ├─ Get business_idea
    ├─ Get define phase outputs (OKRs, Theory of Change) for context
    └─ Generate prompt with business model + scenarios + ESG
    ↓
AI generates Business Model Canvas + Three Horizons + ESG score
    ↓
Store outputs, update phase to "deliver"
```

**Connection to Previous Phases**:
- **Uses Discover**: External environment context (competitors, PESTLE)
- **Uses Define**: OKRs and Theory of Change inform business model design
- **Builds On**: Strategic goals → Business model → Implementation plan

---

### Phase 4: DELIVER - Implementation Planning

#### Functions Performed

**Primary Purpose**: Create actionable implementation roadmap with clear ownership, timelines, and risk mitigation.

**Specific Functions**:
1. **90-Day Action Plan**: Detailed timeline with specific actions
2. **OKR Validation**: Refines and prioritizes OKRs from Define phase
3. **Pre-Mortem Risk Index**: Identifies what could go wrong before it happens
4. **RAG Status Dashboard**: Red-Amber-Green status for each strategic domain
5. **Feedback Loop Design**: Defines triggers and schedule for progress reviews

#### How It's Internally Achieved

**Input Collection**:
```
User Input Form
├── Actions: Array of objects [{name: "Action 1", priority: "High"}]
├── Owners: Array of objects [{name: "John", role: "Product Manager"}]
├── Risks: Array of objects [{name: "Risk 1", impact: "High", likelihood: "Medium"}]
└── Feedback System: String ("Weekly", "Monthly", "Quarterly")
```

**Processing Flow**:
```python
# Final phase - most actionable:
1. Actions with priorities (what to do)
2. Owners with roles (who does it)
3. Risks with impact/likelihood (what could go wrong)
4. Feedback frequency (how to track progress)

# AI Processing:
- Creates 90-day timeline (structured by week/month)
- Validates OKRs against actions (alignment check)
- Pre-mortem analysis (failure scenarios)
- RAG dashboard (status tracking framework)
- Feedback triggers (when to review)
```

**90-Day Roadmap Generation**:
```
AI generates structured timeline:
{
  "week_1_4": {
    "actions": [...],
    "owners": [...],
    "milestones": [...]
  },
  "week_5_8": {...},
  "week_9_12": {...}
}
```

**Pre-Mortem Analysis**:
```
AI generates:
{
  "pre_mortem_risks": [
    {
      "scenario": "What if X fails?",
      "probability": "Medium",
      "impact": "High",
      "prevention": "...",
      "mitigation": "..."
    }
  ],
  "risk_index": 7.5  // Overall risk score
}
```

**RAG Dashboard Setup**:
```
AI generates:
{
  "rag_dashboard": {
    "strategic_domains": [
      {
        "domain": "Market Entry",
        "status": "Green",
        "rationale": "...",
        "next_review": "2025-02-01"
      },
      {
        "domain": "Technology",
        "status": "Amber",
        "rationale": "...",
        "next_review": "2025-01-15"
      }
    ]
  }
}
```

**Data Flow**:
```
User Input (actions, owners, risks, feedback frequency)
    ↓
POST /api/deliver
    ↓
PhaseService.process_phase("deliver", ...)
    ├─ Get business_idea
    ├─ Get all previous phase outputs for context
    └─ Generate comprehensive prompt
    ↓
AI generates 90-day roadmap + OKRs + Risk index + RAG dashboard
    ↓
Store outputs, update phase to "complete"
    ↓
Session marked as complete
```

**Connection to All Previous Phases**:
- **Uses Discover**: External factors inform risk assessment
- **Uses Define**: OKRs refined and validated
- **Uses Develop**: Business model informs action priorities
- **Synthesizes**: All phases into actionable implementation plan

---

### How the 4 Phases Connect Together

#### Sequential Flow

```
┌─────────────┐
│   DISCOVER  │  External Environment Analysis
│             │  - PESTLE, Competitors, Stakeholders, Signals
│  Outputs:   │  - SWOT, Cynefin, Opportunity Map
└──────┬──────┘
       │ Provides context for problem definition
       ↓
┌─────────────┐
│   DEFINE    │  Strategic Problem Framing
│             │  - Challenge, Assumptions, Goals
│  Outputs:   │  - Theory of Change, OKRs, Problem Reframing
└──────┬──────┘
       │ Provides goals and success metrics
       ↓
┌─────────────┐
│   DEVELOP   │  Strategic Options Development
│             │  - Business Model, Scenarios, ESG
│  Outputs:   │  - Business Model Canvas, Three Horizons, ESG Score
└──────┬──────┘
       │ Provides strategic direction
       ↓
┌─────────────┐
│   DELIVER   │  Implementation Planning
│             │  - Actions, Owners, Risks, Feedback
│  Outputs:   │  - 90-Day Roadmap, OKRs, Risk Index, RAG Dashboard
└─────────────┘
```

#### Data Dependencies

**Session-Level Data (Persists Across Phases)**:
```python
session = {
    "id": "uuid",
    "user_id": "username",
    "business_idea": "Core business description",  # Set in Discover/suggestions
    "current_phase": "discover|define|develop|deliver|complete"
}
```

**Phase Data (Stored Per Phase)**:
```python
phase_data = {
    "session_id": "uuid",
    "phase": "discover|define|develop|deliver",
    "inputs": {...},  # User-provided data
    "outputs": {...}  # AI-generated analysis
}
```

**Data Flow Between Phases**:

1. **Discover → Define**:
   - `business_idea` carried forward
   - Discover outputs (PESTLE, SWOT) provide context for challenge definition
   - External threats inform problem framing

2. **Define → Develop**:
   - `business_idea` continues
   - OKRs from Define inform business model priorities
   - Theory of Change guides strategic option development

3. **Develop → Deliver**:
   - `business_idea` continues
   - Business Model Canvas informs action priorities
   - Three Horizons timeline guides 90-day roadmap
   - ESG considerations inform risk assessment

4. **All Phases → Export**:
   - All phase data retrieved from `phase_data` table
   - Combined into comprehensive strategic plan document
   - Exportable as JSON or Markdown

#### Internal Connection Mechanisms

**1. Session State Management**:
```python
# After each phase completion:
Session.update_phase(session_id, next_phase)
# Updates: sessions.current_phase = "define" | "develop" | "deliver" | "complete"
```

**2. Business Idea Propagation**:
```python
# Retrieved in every phase:
business_idea = session['business_idea']
# Included in every prompt:
inputs_with_business = {**inputs, "business_idea": business_idea}
```

**3. Phase Data Retrieval**:
```python
# When exporting or loading session:
c.execute("SELECT * FROM phase_data WHERE session_id = ?", (session_id,))
# All phases retrieved together for context
```

**4. Prompt Context Building**:
```python
# Each phase prompt includes:
- business_idea (from session)
- Current phase inputs (from user)
- Previous phase outputs (optional, for context)
```

#### Complete End-to-End Flow

```
User Creates Session
    ↓
Session created: current_phase = "discover", business_idea = null
    ↓
┌─────────────────────────────────────────┐
│ PHASE 1: DISCOVER                       │
│ User enters: PESTLE, competitors, etc. │
│ AI generates: SWOT, Cynefin, etc.       │
│ Stored: phase_data for "discover"       │
│ Updated: session.current_phase = "define"│
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ PHASE 2: DEFINE                          │
│ User enters: Challenge, assumptions     │
│ AI generates: Theory of Change, OKRs   │
│ Stored: phase_data for "define"         │
│ Updated: session.current_phase = "develop"│
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ PHASE 3: DEVELOP                         │
│ User enters: Business model, scenarios  │
│ AI generates: Canvas, Horizons, ESG    │
│ Stored: phase_data for "develop"         │
│ Updated: session.current_phase = "deliver"│
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ PHASE 4: DELIVER                         │
│ User enters: Actions, owners, risks      │
│ AI generates: Roadmap, OKRs, RAG        │
│ Stored: phase_data for "deliver"         │
│ Updated: session.current_phase = "complete"│
└─────────────────────────────────────────┘
    ↓
Session Complete
All phase_data retrieved for export
```

#### Key Integration Points

1. **Database Schema**:
   - `sessions` table tracks current phase
   - `phase_data` table stores all phase inputs/outputs
   - Foreign key relationships ensure data integrity

2. **Service Layer**:
   - `PhaseService.process_phase()` handles all phases uniformly
   - Uses `PHASE_SCHEMAS` for phase-specific logic
   - Validates phase progression (can't skip phases)

3. **AI Prompt Engineering**:
   - Each phase has specialized prompt template
   - Templates include `{business_idea}` variable
   - Prompts designed to build on previous phases

4. **Frontend State**:
   - `currentPhase` tracks user's position
   - `formData` stores inputs per phase
   - Progress indicator shows phase completion

5. **Export Functionality**:
   - Retrieves all `phase_data` for session
   - Combines into single document
   - Preserves phase sequence and relationships

---

### 2.7 Background Tasks (`ta_asks_p/`)

#### 2.7.1 Celery Task (`ta_asks_p/task.py`)

**Purpose**: Initialize Celery with Flask app

**Key Function**: `init_celery(app)`
- Creates Celery instance
- Configures broker (Redis) and backend
- Sets serialization (JSON)
- Returns configured Celery instance

---

#### 2.7.2 AI Generation (`ta_asks_p/generate.py`)

**Purpose**: Celery task for OpenAI API calls

**Key Function**: `generate_ai_content(prompt, model="gpt-4-turbo")`

**Process**:
1. Calls OpenAI Chat Completions API
2. Uses system prompt: "You are a strategic business analyst expert. Always respond with valid, complete JSON."
3. Requests JSON response (no markdown)
4. Fixes truncated JSON using `fix_truncated_json()`
5. Validates JSON
6. Returns JSON string or error

**Features**:
- Retry logic (3 retries with backoff on OpenAI errors)
- JSON repair for truncated responses
- Error handling

**Dependencies**:
- `openai` - OpenAI Python client
- `utils.json_utils.fix_truncated_json` - JSON repair utility
- `celery.shared_task` - Celery decorator

---

#### 2.7.3 Celery Worker (`ta_asks_p/celery_worker.py`)

**Purpose**: Entry point for Celery worker process

**Structure**: Imports app and initializes Celery

**Usage**: Run with `celery -A ta_asks_p.celery_worker worker --loglevel=info`

---

### 2.8 Utilities (`utils/json_utils.py`)

**Purpose**: JSON repair utility for handling truncated AI responses

**Key Function**: `fix_truncated_json(response: str) -> str`

**Repair Strategies** (in order):
1. Remove markdown code blocks (```json)
2. Try parsing as-is
3. Extract largest JSON object using regex
4. Add missing closing braces
5. Extract JSON from last opening brace
6. Extract first JSON object match
7. Return original if all fail

**Why Needed**: OpenAI responses sometimes get truncated, breaking JSON structure

---

### 2.9 Frontend (`static/index.html`)

**Purpose**: Single-page application for strategic planning

**Key Features**:
- Authentication UI (login/register)
- Session management (list, create, continue)
- Phase-based forms (discover, define, develop, deliver)
- Progress indicator
- AI suggestion buttons
- Export functionality
- Toast notifications
- Loading indicators

**State Management**:
- `authToken`: Stored in localStorage
- `currentSession`: In-memory session ID
- `currentPhase`: Current phase name
- `formData`: Object with phase-specific data
- `selectedEsgTags`: Array of selected ESG tags

**Key Functions**:
- `checkAuth()`: Validates token on page load
- `loadSessions()`: Fetches user sessions
- `loadSession(sessionId)`: Loads session data
- `submitPhase(phase)`: Submits phase form
- `applySuggestionToPhase()`: Applies AI suggestions to forms
- `renderFormData()`: Renders saved form data

**API Integration**:
- All API calls use `Authorization: Bearer {token}` header
- Handles errors with toast notifications
- Shows loading states during async operations

---

## 3. DATA FLOW & BUSINESS LOGIC

### Complete Data Flow: User Input to Response

#### Example: Submitting Discover Phase

```
1. User fills Discover form (PESTLE, competitors, stakeholders, signals)
   ↓
2. Frontend: submitPhase('discover') called
   ↓
3. POST /api/discover
   Headers: Authorization: Bearer {token}
   Body: {session_id, inputs: {...}}
   ↓
4. api/phases.py: discover_phase()
   - Validates JWT token
   - Extracts session_id and inputs
   - Validates session ownership
   ↓
5. services/phase_service.py: process_phase('discover', session_id, inputs)
   - Validates phase name
   - Validates session exists and user owns it
   - Retrieves business_idea from session
   - Validates required inputs
   - Formats inputs (JSON for arrays)
   ↓
6. Generates prompt from PHASE_SCHEMAS['discover']['prompt_template']
   Template variables filled with formatted inputs
   ↓
7. ta_asks_p/generate.py: generate_ai_content.delay(prompt)
   Celery task queued in Redis
   ↓
8. Celery worker picks up task
   - Calls OpenAI API (GPT-4-turbo)
   - Receives response
   - Fixes truncated JSON if needed
   - Returns JSON string
   ↓
9. PhaseService waits for result (timeout: 300s)
   ↓
10. Session updated: current_phase = "define"
    ↓
11. Phase data stored: inputs + outputs saved to phase_data table
    ↓
12. Response returned: {result: JSON, next_phase: "define"}
    ↓
13. Frontend receives response
    - Displays results in markdown format
    - Updates progress indicator
    - Shows "Continue to Define Phase" button
```

### Key Business Rules

1. **Phase Progression**: Strict sequential flow
   - discover → define → develop → deliver → complete
   - Cannot skip phases
   - Session tracks `current_phase`

2. **Session Ownership**: Users can only access their own sessions
   - Validated on every phase operation
   - JWT token contains username
   - Database enforces foreign key relationship

3. **Session Expiration**: Sessions expire after 7 days
   - `expires_at` field in sessions table
   - Expired sessions filtered from user's session list
   - Cleanup task can delete expired sessions

4. **Input Validation**: Each phase has required inputs
   - Defined in `PHASE_SCHEMAS`
   - Validated before AI generation
   - Missing required inputs return 400 error

5. **AI Response Format**: All AI responses must be valid JSON
   - System prompt enforces JSON format
   - JSON repair utility handles truncation
   - Invalid JSON returns error message

6. **Business Idea Persistence**: Business idea stored at session level
   - Updated when suggestions are generated
   - Included in all phase prompts
   - Can be retrieved via `/api/business_idea`

### State Management

**Server-Side State**:
- Database: Users, sessions, phase data
- Redis: Celery task queue, rate limiting counters
- JWT tokens: Stateless authentication (stored client-side)

**Client-Side State**:
- `localStorage`: Auth token
- In-memory: Current session, phase, form data
- No state persistence between page refreshes (except auth token)

---

## 4. DATABASE & DATA MODELS

### Database Schema

**Database**: SQLite (`strategic_planner.db`)

**Tables**:

#### `users`
```sql
CREATE TABLE users (
    username TEXT PRIMARY KEY,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
)
```
- **username**: Unique identifier (primary key)
- **password_hash**: SHA-256 hex digest
- **created_at**: ISO format timestamp

#### `sessions`
```sql
CREATE TABLE sessions (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    current_phase TEXT NOT NULL,
    business_idea TEXT,
    expires_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (username)
)
```
- **id**: UUID string (primary key)
- **user_id**: Foreign key to users.username
- **created_at**: ISO format timestamp
- **current_phase**: One of: "discover", "define", "develop", "deliver", "complete"
- **business_idea**: Optional business description
- **expires_at**: ISO format timestamp (7 days from creation)

#### `phase_data`
```sql
CREATE TABLE phase_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    phase TEXT NOT NULL,
    inputs TEXT NOT NULL,
    outputs TEXT NOT NULL,
    completed_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions (id)
)
```
- **id**: Auto-incrementing integer (primary key)
- **session_id**: Foreign key to sessions.id
- **phase**: Phase name ("discover", "define", "develop", "deliver")
- **inputs**: JSON string of phase inputs
- **outputs**: JSON string of AI-generated outputs
- **completed_at**: ISO format timestamp

### Relationships

```
users (1) ──< (many) sessions
sessions (1) ──< (many) phase_data
```

- One user can have many sessions
- One session can have many phase_data entries (one per completed phase)
- Cascade deletion: If session deleted, phase_data should be deleted (handled in cleanup)

### Key Fields and Purposes

**User Management**:
- `username`: Login identifier
- `password_hash`: Authentication (SHA-256)

**Session Management**:
- `session_id`: Unique session identifier
- `current_phase`: Tracks workflow progress
- `business_idea`: Core business description (used in all phases)
- `expires_at`: Automatic cleanup mechanism

**Phase Data**:
- `inputs`: User-provided data for phase
- `outputs`: AI-generated strategic analysis
- `completed_at`: Audit trail

---

## 5. CRITICAL CODE SECTIONS

### 5.1 Most Important Files

1. **`app.py`**: Application factory - entry point, configuration, initialization
2. **`api/phases.py`**: Phase processing endpoints - core business logic entry
3. **`services/phase_service.py`**: Phase processing orchestration
4. **`schemas/phase_schemas.py`**: Phase definitions and prompts
5. **`ta_asks_p/generate.py`**: AI integration - critical for functionality
6. **`models/session.py`**: Session management - data persistence
7. **`static/index.html`**: Frontend - user interface

### 5.2 Complex Algorithms/Logic

#### 5.2.1 JSON Repair Algorithm (`utils/json_utils.py`)

**Complexity**: Multiple fallback strategies for handling truncated JSON

**Why Complex**: Must handle various truncation scenarios:
- Missing closing braces
- Truncated in middle of object
- Markdown code blocks
- Multiple JSON objects in response

**Strategy**: Progressive fallback from simple to complex repairs

---

#### 5.2.2 Phase Processing Flow (`services/phase_service.py`)

**Complexity**: Multi-step orchestration with error handling

**Steps**:
1. Validation (phase, session, ownership, inputs)
2. Data preparation (formatting, merging business_idea)
3. Prompt generation (template substitution)
4. Async task execution (Celery)
5. Result processing (JSON parsing, error handling)
6. State updates (phase progression, data storage)
7. Response formatting

**Error Handling**: Validates at each step, returns appropriate HTTP status codes

---

#### 5.2.3 Frontend State Management (`static/index.html`)

**Complexity**: Manual state management without framework

**Challenges**:
- Form data synchronization
- Phase progression tracking
- Session persistence
- UI state updates
- Error handling

**Pattern**: Event-driven with manual DOM manipulation

---

### 5.3 Security Implementations

#### Authentication & Authorization

**JWT-Based Authentication**:
- Tokens expire after 24 hours
- Stored client-side (localStorage)
- Validated on every protected endpoint
- Username embedded in token (used for ownership checks)

**Session Ownership Validation**:
- Every phase operation validates session belongs to user
- Export endpoint validates ownership
- Prevents unauthorized access to sessions

**Rate Limiting**:
- Flask-Limiter configured
- Uses Redis for storage
- Limits based on remote address

#### Security Weaknesses

⚠️ **CRITICAL**: Password Hashing
- Uses SHA-256 (not bcrypt/argon2)
- Vulnerable to rainbow table attacks
- No salt
- Should use: `bcrypt` or `argon2`

⚠️ **MEDIUM**: No Input Sanitization
- SQL injection risk (though SQLite parameterized queries help)
- XSS risk in frontend (though outputs are JSON)
- No validation of input lengths

⚠️ **MEDIUM**: JWT Secret Key
- Defaults to random if not set (good)
- But should be persistent across restarts
- No token refresh mechanism

⚠️ **LOW**: CORS Configuration
- Allows credentials
- Should restrict origins in production

---

## 6. EXTERNAL INTEGRATIONS

### 6.1 OpenAI API

**Purpose**: Generate strategic planning content

**Integration Points**:
- `ta_asks_p/generate.py`: Direct API calls
- Model: `gpt-4-turbo`
- Temperature: 0.7 (balanced creativity)
- Max tokens: 4096

**Configuration**:
- API key from `OPENAI_API_KEY` environment variable
- Retry logic: 3 retries with exponential backoff
- Error handling: Returns error JSON on failure

**Usage**:
- Phase processing: Generates strategic analysis
- Suggestions: Generates input suggestions

**Cost Considerations**:
- Each phase generates one API call
- Suggestions can generate 1-4 calls (depending on phase parameter)
- Token usage: ~2000-4000 tokens per call

---

### 6.2 Redis

**Purpose**: 
1. Celery message broker (task queue)
2. Rate limiting storage
3. Celery result backend

**Configuration**:
- URL from `REDIS_URL` environment variable
- Default: `redis://localhost:6379`
- Decode responses: True (for rate limiting)

**Usage**:
- Celery: Queues AI generation tasks
- Flask-Limiter: Stores rate limit counters
- No direct Redis operations in application code

**Dependencies**:
- Redis server must be running
- Required for application to function

---

## 7. CONFIGURATION & ENVIRONMENT

### Environment Variables

**Required**:
- `OPENAI_API_KEY`: OpenAI API key (required for AI features)
- `REDIS_URL`: Redis connection string (required for Celery)

**Optional (with defaults)**:
- `SECRET_KEY`: Flask secret key (defaults to random)
- `JWT_SECRET_KEY`: JWT signing key (defaults to random)
- `DATABASE_PATH`: SQLite database path (default: `strategic_planner.db`)
- `PORT`: Server port (default: 5050)
- `DEBUG`: Debug mode (default: False)
- `ALLOWED_ORIGINS`: CORS origins (default: `http://localhost:5050`)
- `ENVIRONMENT`: Environment name (default: development)

### Environment-Specific Configuration

**Development**:
- Debug mode enabled
- Auto-opens browser
- Local database
- Local Redis

**Production**:
- Debug mode disabled
- Persistent secret keys
- Production database path
- Production Redis URL
- Restricted CORS origins

**Configuration Loading**:
- Uses `python-dotenv` to load `.env` file
- Falls back to defaults if not set
- No separate config files per environment

---

## 8. PREREQUISITES & CONCEPTS TO KNOW

### Technical Concepts

1. **Flask Application Factory Pattern**
   - Why: Allows multiple app instances, testing, configuration flexibility
   - Key: `create_app()` function returns configured app

2. **JWT (JSON Web Tokens)**
   - Stateless authentication
   - Token contains user identity
   - Validated on each request
   - Expiration handling

3. **Celery Task Queue**
   - Asynchronous task execution
   - Redis as message broker
   - Task decorators (`@shared_task`)
   - Synchronous waiting (`task.get(timeout=300)`)

4. **Blueprint Pattern (Flask)**
   - Modular route organization
   - URL prefixes
   - Nested blueprints

5. **SQLite Row Factory**
   - Dictionary-like row access
   - `conn.row_factory = sqlite3.Row`

6. **Request Context (Flask)**
   - `g` object for request-scoped data
   - Database connections per request
   - Teardown handlers

### Design Patterns Used

1. **Factory Pattern**: `create_app()` in `app.py`
2. **Repository Pattern**: Model classes (User, Session)
3. **Service Layer Pattern**: PhaseService, SuggestionService
4. **Template Method**: Phase schemas with prompt templates
5. **Singleton Pattern**: Database connections (via Flask `g`)

### Frameworks and Key Features

**Flask**:
- Blueprints for modular routes
- Application context (`current_app`, `g`)
- Request lifecycle hooks
- JSON responses

**Flask-JWT-Extended**:
- Token creation (`create_access_token`)
- Token validation (`@jwt_required`)
- Identity extraction (`get_jwt_identity`)

**Flask-Limiter**:
- Rate limiting decorators
- Redis backend
- Per-IP limiting

**Celery**:
- Task decorators
- Async execution
- Result backends
- Retry mechanisms

### Domain-Specific Knowledge

1. **Strategic Planning Frameworks**:
   - PESTLE Analysis (Political, Economic, Social, Technological, Legal, Environmental)
   - SWOT Analysis (Strengths, Weaknesses, Opportunities, Threats)
   - Cynefin Framework (Complexity classification)
   - Theory of Change
   - OKRs (Objectives and Key Results)
   - Three Horizons Model
   - Business Model Canvas
   - RAG Status (Red, Amber, Green)

2. **ESG/SDG**:
   - Environmental, Social, Governance factors
   - UN Sustainable Development Goals
   - ESG scoring (1-10 scale)

3. **Strategic Planning Workflow**:
   - Discover → Define → Develop → Deliver
   - Sequential phase progression
   - Phase-specific inputs/outputs

---

## 9. POTENTIAL DISCUSSION POINTS

### Strengths of Implementation

1. **Clear Separation of Concerns**
   - API, Service, Model layers well-defined
   - Easy to test and maintain

2. **Modular Architecture**
   - Blueprints for route organization
   - Services for business logic
   - Models for data access

3. **AI Integration**
   - Robust JSON repair for handling API quirks
   - Retry logic for reliability
   - Clear prompt templates

4. **User Experience**
   - Single-page application
   - Progress tracking
   - AI suggestions
   - Export functionality

5. **Session Management**
   - Expiration handling
   - Ownership validation
   - Data persistence

### Weaknesses & Areas for Improvement

#### Critical

1. **Password Security**
   - ⚠️ SHA-256 is insecure for passwords
   - Should use bcrypt or argon2
   - No password complexity requirements
   - No password reset mechanism

2. **Error Handling**
   - Limited error messages to users
   - No logging system
   - Errors not tracked/monitored

3. **Database**
   - SQLite not suitable for production scale
   - No connection pooling
   - No migrations system
   - No backup strategy

#### High Priority

4. **Testing**
   - No unit tests
   - No integration tests
   - No test coverage

5. **Documentation**
   - Limited inline documentation
   - No API documentation
   - No deployment guide

6. **Scalability**
   - Synchronous AI calls (blocks request)
   - No caching
   - Single SQLite database
   - No load balancing support

7. **Security**
   - No input validation/sanitization
   - No CSRF protection
   - JWT tokens in localStorage (XSS risk)
   - No rate limiting on endpoints (only configured, not applied)

#### Medium Priority

8. **Code Quality**
   - Duplicate code (main.py vs app.py)
   - Inconsistent error handling
   - No type hints
   - Magic strings (phase names)

9. **Frontend**
   - No framework (maintenance burden)
   - Manual DOM manipulation
   - No state management library
   - Large single file (1720+ lines)

10. **Configuration**
    - No environment-specific configs
    - Secrets in environment variables (good) but no secrets management
    - Hardcoded values (timeouts, expiration days)

### Questions a Solution Architect Might Ask

1. **Scalability**:
   - "How does this scale to 1000 concurrent users?"
   - "What's the bottleneck? (AI API calls are synchronous)"
   - "Can we cache AI responses?"

2. **Reliability**:
   - "What happens if OpenAI API is down?"
   - "How do we handle partial failures?"
   - "What's the backup strategy?"

3. **Security**:
   - "Why SHA-256 for passwords?"
   - "How do we prevent session hijacking?"
   - "What's the rate limiting strategy?"

4. **Performance**:
   - "Why wait synchronously for AI responses?"
   - "Can we make phase processing async?"
   - "What's the database query performance?"

5. **Maintainability**:
   - "How do we add a new phase?"
   - "How do we update prompts?"
   - "What's the testing strategy?"

6. **Cost**:
   - "What's the OpenAI API cost per user?"
   - "Can we optimize token usage?"
   - "What's the Redis hosting cost?"

7. **Data**:
   - "How do we backup user data?"
   - "What's the data retention policy?"
   - "How do we export user data (GDPR)?"

8. **Monitoring**:
   - "How do we track errors?"
   - "What metrics do we monitor?"
   - "How do we alert on failures?"

---

## 10. ARCHITECT QUESTIONS & ANSWERS

### Scalability Questions

**Q: How does this scale to 1000 concurrent users?**

**A**: Current implementation has significant scalability limitations:
- **Bottleneck**: Synchronous AI API calls block request threads (300s timeout)
- **Database**: SQLite doesn't support concurrent writes well (max ~100 concurrent reads)
- **Solution**: 
  - Make AI calls truly async (return task ID, poll for results)
  - Migrate to PostgreSQL with connection pooling
  - Add horizontal scaling with load balancer
  - Implement request queuing for AI calls
- **Estimated capacity**: Current ~10-20 concurrent users max; with improvements: 1000+ users

**Q: What's the bottleneck?**

**A**: Primary bottleneck is **synchronous AI processing**:
- Each phase submission waits 300 seconds for AI response
- Blocks Flask worker thread during wait
- With 4 workers, only 4 users can process phases simultaneously
- **Secondary bottlenecks**: SQLite write contention, no caching

**Q: Can we cache AI responses?**

**A**: Yes, but with considerations:
- **Cache key**: Hash of (phase_name + business_idea + inputs)
- **Challenge**: Inputs vary per user, so cache hit rate may be low
- **Benefit**: Could cache common patterns (e.g., "SaaS startup" suggestions)
- **Implementation**: Redis cache with TTL (e.g., 24 hours)
- **Cost savings**: Reduce OpenAI API calls by 20-40% for common scenarios

---

### Reliability Questions

**Q: What happens if OpenAI API is down?**

**A**: Current behavior:
- Request fails after 300s timeout
- User sees generic error message
- No retry mechanism at application level (only Celery retries)
- **Improvements needed**:
  - Circuit breaker pattern (stop calling API after N failures)
  - Graceful degradation (show cached results or simplified analysis)
  - Queue requests for retry when API recovers
  - User notification: "AI service temporarily unavailable"

**Q: How do we handle partial failures?**

**A**: Current gaps:
- If phase processing fails mid-way, session state may be inconsistent
- No transaction rollback for phase updates
- **Solutions**:
  - Database transactions for atomic updates
  - Idempotent operations (retry-safe)
  - State machine for phase transitions
  - Audit log for failure tracking

**Q: What's the backup strategy?**

**A**: Currently **none**:
- SQLite file could be lost (no backups)
- No replication
- **Recommended**:
  - Daily automated backups (SQLite dump or PostgreSQL pg_dump)
  - Off-site storage (S3, Google Cloud Storage)
  - Point-in-time recovery capability
  - Test restore procedures monthly

---

### Security Questions

**Q: Why SHA-256 for passwords?**

**A**: **This is a critical security flaw**:
- SHA-256 is a cryptographic hash, not designed for passwords
- Vulnerable to rainbow table attacks
- No salt (same password = same hash)
- Fast computation (millions of hashes/second for brute force)
- **Should use**: bcrypt, argon2, or scrypt
- **Why**: Designed for passwords, slow computation, built-in salt, adaptive cost
- **Migration**: Re-hash on next login, or force password reset

**Q: How do we prevent session hijacking?**

**A**: Current protections:
- JWT tokens (stateless, can't be server-revoked)
- HTTPS should be enforced (not in code)
- **Gaps**:
  - No token refresh mechanism
  - Tokens in localStorage (XSS risk)
  - No IP binding
  - No device fingerprinting
- **Improvements**:
  - Use httpOnly cookies for tokens
  - Implement refresh tokens
  - Add IP validation
  - Shorten token expiration (1 hour, refresh every 15 min)

**Q: What's the rate limiting strategy?**

**A**: Current state:
- Flask-Limiter configured but **not applied to endpoints**
- No rate limits on phase submissions
- **Risk**: Users could spam AI API calls (cost explosion)
- **Recommended**:
  - 10 phase submissions per hour per user
  - 20 suggestion requests per hour per user
  - 100 API calls per day per user
  - Different limits for authenticated vs anonymous

---

### Performance Questions

**Q: Why wait synchronously for AI responses?**

**A**: Current implementation uses `task.get(timeout=300)` which blocks:
- **Problem**: Flask worker thread tied up for up to 5 minutes
- **Impact**: With 4 workers, only 4 concurrent phase processes
- **Better approach**:
  - Return immediately with task ID
  - Client polls `/api/task-status/{task_id}`
  - Or use WebSockets for real-time updates
  - Or email notification when complete
- **Benefit**: 10-100x more concurrent users

**Q: Can we make phase processing async?**

**A**: Yes, with architectural changes:
- **Current**: Request → Process → Wait → Response
- **Proposed**: Request → Queue → Response (202 Accepted) → Poll/WebSocket
- **Implementation**:
  - Store task status in database
  - Return task_id immediately
  - Background worker processes tasks
  - Client polls or uses WebSocket
- **Complexity**: Medium (requires frontend changes)

**Q: What's the database query performance?**

**A**: SQLite performance characteristics:
- **Reads**: Fast for small datasets (<1000 sessions/user)
- **Writes**: Single writer at a time (bottleneck)
- **Scaling**: Degrades with >100 concurrent users
- **Queries**: Simple SELECTs are fast, but no connection pooling
- **Production concern**: File I/O becomes bottleneck
- **Solution**: PostgreSQL with connection pool (pgBouncer)

---

### Maintainability Questions

**Q: How do we add a new phase?**

**A**: Current process:
1. Add phase to `PHASE_SCHEMAS` in `schemas/phase_schemas.py`
2. Add endpoint in `api/phases.py`
3. Add frontend form in `static/index.html`
4. Update progress indicator
5. Update phase progression logic
- **Complexity**: Medium (touches 3+ files)
- **Improvement**: Phase registry pattern, plugin architecture

**Q: How do we update prompts?**

**A**: Current:
- Edit `PHASE_SCHEMAS` in code
- Requires deployment
- **Better approach**:
  - Store prompts in database
  - Admin UI for prompt editing
  - A/B testing capability
  - Version control for prompts

**Q: What's the testing strategy?**

**A**: Currently **none**:
- No unit tests
- No integration tests
- No test coverage
- **Recommended**:
  - Unit tests for services (PhaseService, SuggestionService)
  - Integration tests for API endpoints
  - Mock OpenAI API for testing
  - Test coverage target: 80%+

---

### Cost Questions

**Q: What's the OpenAI API cost per user?**

**A**: Estimated costs:
- **GPT-4 Turbo**: ~$0.01-0.03 per phase (2000-4000 tokens)
- **Per complete session**: ~$0.04-0.12 (4 phases)
- **Suggestions**: ~$0.01-0.04 per request (1-4 phases)
- **Monthly (100 active users, 2 sessions/month)**: ~$8-24
- **At scale (1000 users)**: ~$80-240/month
- **Optimization**: Use GPT-3.5 for suggestions ($0.001/request), GPT-4 only for final phases

**Q: Can we optimize token usage?**

**A**: Yes, several strategies:
- **Shorter prompts**: Remove redundant instructions
- **Fewer examples**: Reduce context in system prompt
- **Response format**: Request structured JSON (already done)
- **Caching**: Cache common business type analyses
- **Model selection**: Use GPT-3.5 for suggestions, GPT-4 for final analysis
- **Potential savings**: 30-50% reduction in token usage

**Q: What's the Redis hosting cost?**

**A**: 
- **Development**: Free (local)
- **Production (small)**: $15-30/month (managed Redis, 1GB)
- **Production (medium)**: $50-100/month (managed Redis, 5GB)
- **Alternative**: Self-hosted (lower cost, more maintenance)

---

### Data Questions

**Q: How do we backup user data?**

**A**: Current: **No backup strategy**
- **Recommended**:
  - Automated daily backups (SQLite dump or PostgreSQL backup)
  - Retain 30 days of daily backups
  - Weekly backups retained for 3 months
  - Encrypted backups in cloud storage (S3, GCS)
  - Test restore monthly

**Q: What's the data retention policy?**

**A**: Current: Sessions expire after 7 days
- **Gap**: No policy for:
  - User accounts (never deleted)
  - Phase data (kept indefinitely if session active)
  - Audit logs (none exist)
- **Recommended**:
  - Inactive accounts: Delete after 2 years
  - Completed sessions: Archive after 1 year, delete after 3 years
  - Phase data: Keep with session lifecycle

**Q: How do we export user data (GDPR)?**

**A**: Current: `/api/export` endpoint exists
- **Gap**: No user data export (all user data)
- **Required for GDPR**:
  - Export all user data (sessions, phase data, account info)
  - Format: JSON or CSV
  - Include metadata (created_at, last_login, etc.)
  - Implement `/api/export-user-data` endpoint

---

### Monitoring Questions

**Q: How do we track errors?**

**A**: Current: **No error tracking**
- **Recommended**:
  - Structured logging (JSON format)
  - Log aggregation (ELK stack, Datadog, Sentry)
  - Error tracking service (Sentry, Rollbar)
  - Alert on error rate spikes
  - Log levels: ERROR, WARN, INFO, DEBUG

**Q: What metrics do we monitor?**

**A**: Critical metrics to track:
- **Application**: Request rate, response times, error rates
- **AI**: API call success rate, average response time, token usage, cost
- **Database**: Query performance, connection pool usage
- **Infrastructure**: CPU, memory, disk I/O
- **Business**: Active users, sessions created, phases completed
- **Tools**: Prometheus + Grafana, or Datadog, or CloudWatch

**Q: How do we alert on failures?**

**A**: Current: **No alerting**
- **Recommended**:
  - OpenAI API failures (>5% error rate)
  - Database connection failures
  - High error rate (>1% of requests)
  - High response time (>10s p95)
  - Disk space low (<20% free)
  - **Channels**: Email, Slack, PagerDuty

---

### AI Model Questions

**Q: Why OpenAI GPT-4? What are the alternatives?**

**A**: **Current choice: GPT-4 Turbo**

**Why OpenAI?**
- **Strengths**:
  - Best-in-class strategic analysis quality
  - Reliable JSON output (with repair utility)
  - Good prompt following
  - Established API with retry logic
  - Strong business/strategy domain knowledge
- **Weaknesses**:
  - Higher cost ($0.01-0.03 per request)
  - Rate limits (varies by tier)
  - Vendor lock-in
  - Privacy concerns (data sent to OpenAI)

**Alternatives to Consider**:

1. **Anthropic Claude (Claude 3 Opus/Sonnet)**
   - **Pros**: Better at long-form analysis, strong reasoning, better JSON structure
   - **Cons**: Similar cost, newer API
   - **Use case**: Better for complex strategic analysis
   - **Cost**: ~$0.015-0.03 per request

2. **Google Gemini Pro**
   - **Pros**: Lower cost, good performance, Google infrastructure
   - **Cons**: Less proven for business strategy, newer API
   - **Use case**: Cost-sensitive deployments
   - **Cost**: ~$0.005-0.01 per request

3. **OpenAI GPT-3.5 Turbo**
   - **Pros**: 10x cheaper, faster, good enough for suggestions
   - **Cons**: Lower quality for complex analysis
   - **Use case**: Use for suggestions, GPT-4 for final phases
   - **Cost**: ~$0.001-0.002 per request

4. **Self-hosted Models (Llama 2, Mistral)**
   - **Pros**: No API costs, data privacy, full control
   - **Cons**: Infrastructure costs, lower quality, maintenance burden
   - **Use case**: High privacy requirements, high volume
   - **Cost**: Infrastructure only (~$500-2000/month for GPU)

5. **Hybrid Approach (Recommended)**
   - GPT-3.5 for suggestions (fast, cheap)
   - GPT-4 for final phase analysis (quality)
   - Claude 3 as fallback (redundancy)
   - **Cost savings**: 40-60% reduction

**Recommendation**: 
- **Current**: Keep GPT-4 for phase processing (quality critical)
- **Optimization**: Use GPT-3.5 for suggestions (quality sufficient)
- **Future**: Consider Claude 3 for complex analyses, evaluate Gemini for cost optimization

---

### Database Questions

**Q: What to use instead of SQLite and why?**

**A**: **Current: SQLite**

**SQLite Limitations**:
- Single writer (concurrent write bottleneck)
- No network access (file-based)
- Limited scalability (~100 concurrent users)
- No built-in replication
- File I/O becomes bottleneck
- No connection pooling
- Limited data types

**Alternatives**:

1. **PostgreSQL (Recommended)**
   - **Why**: Industry standard, robust, scalable
   - **Pros**: 
     - Excellent concurrent write performance
     - ACID compliance
     - Rich data types (JSON, arrays)
     - Full-text search
     - Extensions (PostGIS, etc.)
     - Strong ecosystem
   - **Cons**: More complex setup, requires server
   - **Use case**: Production deployments, >100 users
   - **Migration**: Straightforward (SQLAlchemy ORM helps)

2. **MySQL/MariaDB**
   - **Why**: Widely used, good performance
   - **Pros**: Fast reads, good replication
   - **Cons**: Weaker JSON support, less feature-rich
   - **Use case**: If team has MySQL expertise
   - **Migration**: Similar to PostgreSQL

3. **MongoDB**
   - **Why**: Document store, flexible schema
   - **Pros**: Good for JSON data, flexible
   - **Cons**: No joins, eventual consistency concerns
   - **Use case**: If schema changes frequently
   - **Migration**: Requires data model rethink

4. **Cloud Databases (AWS RDS, Google Cloud SQL, Azure Database)**
   - **Why**: Managed service, less ops burden
   - **Pros**: Automatic backups, scaling, monitoring
   - **Cons**: Vendor lock-in, cost
   - **Use case**: Production deployments, small team
   - **Cost**: ~$50-200/month for small instance

**Recommendation**: 
- **Development**: Keep SQLite (simple, sufficient)
- **Production**: PostgreSQL (best balance of features, performance, cost)
- **Cloud option**: AWS RDS PostgreSQL (managed, reliable)

**Migration Path**:
1. Use SQLAlchemy ORM (abstracts database)
2. Test with PostgreSQL locally
3. Migrate data (SQLite dump → PostgreSQL import)
4. Update connection string
5. Test thoroughly

---

### Critical Improvements

**Q: What are the most critical improvements needed?**

**A**: Prioritized list:

#### **Critical (Security & Reliability)**

1. **Fix Password Hashing** ⚠️ **URGENT**
   - **Current**: SHA-256 (insecure)
   - **Fix**: bcrypt or argon2
   - **Impact**: Prevents password breaches
   - **Effort**: 2-4 hours
   - **Code**: 
     ```python
     # Replace in models/user.py
     import bcrypt
     password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
     ```

2. **Add Input Validation & Sanitization**
   - **Current**: Minimal validation
   - **Fix**: Validate all inputs, sanitize for XSS
   - **Impact**: Prevents injection attacks
   - **Effort**: 1-2 days
   - **Tools**: Flask-WTF, marshmallow, bleach

3. **Implement Rate Limiting**
   - **Current**: Configured but not applied
   - **Fix**: Apply to all endpoints
   - **Impact**: Prevents abuse, cost control
   - **Effort**: 2-4 hours
   - **Code**: Add `@limiter.limit()` decorators

#### **High Priority (Scalability)**

4. **Make AI Processing Async**
   - **Current**: Blocks for 300s
   - **Fix**: Return task ID, poll for results
   - **Impact**: 10-100x more concurrent users
   - **Effort**: 3-5 days
   - **Architecture**: Task queue + status endpoint

5. **Migrate to PostgreSQL**
   - **Current**: SQLite (single writer)
   - **Fix**: PostgreSQL with connection pooling
   - **Impact**: Supports 1000+ concurrent users
   - **Effort**: 2-3 days
   - **Tools**: SQLAlchemy, pgBouncer

6. **Add Caching Layer**
   - **Current**: No caching
   - **Fix**: Redis cache for AI responses
   - **Impact**: 20-40% cost reduction, faster responses
   - **Effort**: 1-2 days
   - **Implementation**: Cache common business type analyses

#### **Medium Priority (Operations)**

7. **Add Logging & Monitoring**
   - **Current**: No logging
   - **Fix**: Structured logging + error tracking
   - **Impact**: Debugging, alerting, observability
   - **Effort**: 2-3 days
   - **Tools**: Python logging, Sentry, Datadog

8. **Implement Backup Strategy**
   - **Current**: No backups
   - **Fix**: Automated daily backups
   - **Impact**: Data recovery capability
   - **Effort**: 1 day
   - **Tools**: pg_dump, S3, cron

9. **Add Testing**
   - **Current**: No tests
   - **Fix**: Unit + integration tests
   - **Impact**: Confidence in changes, regression prevention
   - **Effort**: 1-2 weeks
   - **Tools**: pytest, unittest.mock

#### **Nice to Have (Enhancements)**

10. **Add API Documentation**
    - **Current**: No docs
    - **Fix**: OpenAPI/Swagger docs
    - **Impact**: Developer experience
    - **Effort**: 1-2 days
    - **Tools**: Flask-RESTX, flasgger

11. **Optimize AI Costs**
    - **Current**: GPT-4 for everything
    - **Fix**: GPT-3.5 for suggestions
    - **Impact**: 40-60% cost reduction
    - **Effort**: 1 day
    - **Code**: Model selection logic

12. **Improve Frontend**
    - **Current**: Vanilla JS, large file
    - **Fix**: React/Vue framework
    - **Impact**: Maintainability, UX
    - **Effort**: 1-2 weeks
    - **Tools**: React, Vue, or Svelte

---

### Additional AI-Specific Questions

**Q: How do we handle AI API rate limits?**

**A**: Current: No rate limit handling
- **OpenAI Limits**: 
  - Free tier: 3 requests/minute
  - Pay-as-you-go: 500 requests/minute (GPT-4)
  - Higher tiers: Up to 10,000 requests/minute
- **Solutions**:
  - Request queuing (Celery already does this)
  - Exponential backoff on 429 errors
  - User-facing queue position indicator
  - Premium tier for higher limits
- **Implementation**: Celery rate limits, retry with backoff

**Q: How do we ensure AI response quality?**

**A**: Current: Basic JSON validation
- **Quality Issues**:
  - Truncated responses (handled with repair utility)
  - Off-topic responses (rare with good prompts)
  - Inconsistent format (system prompt helps)
- **Improvements**:
  - Response validation (schema checking)
  - Quality scoring (length, structure, completeness)
  - Human review sampling
  - A/B test different prompts
  - User feedback mechanism (thumbs up/down)

**Q: Can we fine-tune models for better results?**

**A**: Yes, but considerations:
- **Fine-tuning**: Train on domain-specific examples
- **Cost**: $0.008 per 1K tokens (training), then usage cost
- **Data needed**: 100-1000 high-quality examples
- **Benefit**: Better format consistency, domain knowledge
- **Alternative**: Better prompts (cheaper, faster)
- **Recommendation**: Optimize prompts first, fine-tune if needed

**Q: How do we handle AI hallucinations?**

**A**: Current: No detection
- **Risk**: AI may generate plausible but incorrect strategic advice
- **Mitigation**:
  - Clear prompts with examples
  - Response validation (check for required sections)
  - User review step (human in the loop)
  - Disclaimer: "AI-generated, review carefully"
  - Version control prompts (track what works)

**Q: What's the token usage optimization strategy?**

**A**: Current: ~2000-4000 tokens per phase
- **Optimization techniques**:
  1. **Shorter prompts**: Remove redundancy (save 20-30%)
  2. **Fewer examples**: Reduce context (save 10-20%)
  3. **Structured output**: Request JSON only (save 5-10%)
  4. **Model selection**: GPT-3.5 for suggestions (save 90%)
  5. **Caching**: Cache common patterns (save 20-40%)
  6. **Streaming**: Not applicable (need full response)
- **Potential savings**: 50-70% reduction in token usage

**Q: How do we handle multi-language support with AI?**

**A**: Current: English only
- **Options**:
  - Translate prompts to target language
  - Use multilingual models (GPT-4 supports 100+ languages)
  - Translate responses (if needed)
- **Implementation**: 
  - Detect user language preference
  - Adjust system prompt language
  - Test quality in target languages
- **Cost**: Same (no additional cost for multilingual)

**Q: What about AI privacy and data retention?**

**A**: Current: Data sent to OpenAI
- **Privacy concerns**:
  - Business ideas sent to OpenAI (may be used for training)
  - No data deletion guarantee
- **Solutions**:
  - Use OpenAI's data usage opt-out (for API)
  - Consider self-hosted models (full control)
  - Anonymize sensitive data before sending
  - Use enterprise OpenAI (data not used for training)
- **Compliance**: May need GDPR considerations for EU users

---

## SUMMARY

This is a **well-structured strategic planning application** with clear separation of concerns and a solid foundation. The main strengths are its modular architecture and AI integration. However, there are **critical security issues** (password hashing) and **scalability concerns** (synchronous AI calls, SQLite) that need to be addressed for production use.

**Key Takeaways for Your Client Call**:
1. Application guides users through 4-phase strategic planning
2. Uses AI (GPT-4) to generate strategic analysis
3. Modular architecture (API → Services → Models)
4. JWT authentication, session management
5. **Needs**: Password security fix, async AI processing, production database
6. **Tech Stack**: Flask, SQLite, Redis, Celery, OpenAI API

Good luck with your client call! 🚀

