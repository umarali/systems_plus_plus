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
