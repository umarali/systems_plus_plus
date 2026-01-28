import json
from models.session import Session

class SuggestionService:
    @staticmethod
    def generate_discover_suggestions(business_description, task_function):
        """Generate suggestions for the Discover phase"""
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
        task = task_function(discover_prompt)
        result = task.get(timeout=60)
        try:
            return json.loads(result)
        except:
            return {"error": "Failed to parse discover suggestions. Please try again."}

    @staticmethod
    def generate_define_suggestions(business_description, task_function):
        """Generate suggestions for the Define phase"""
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
        task = task_function(define_prompt)
        result = task.get(timeout=60)
        try:
            return json.loads(result)
        except:
            return {"error": "Failed to parse define suggestions. Please try again."}

    @staticmethod
    def generate_develop_suggestions(business_description, task_function):
        """Generate suggestions for the Develop phase"""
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
        task = task_function(develop_prompt)
        result = task.get(timeout=60)
        try:
            return json.loads(result)
        except:
            return {"error": "Failed to parse develop suggestions. Please try again."}

    @staticmethod
    def generate_deliver_suggestions(business_description, task_function):
        """Generate suggestions for the Deliver phase"""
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
        task = task_function(deliver_prompt)
        result = task.get(timeout=60)
        try:
            return json.loads(result)
        except:
            return {"error": "Failed to parse deliver suggestions. Please try again."}

    @staticmethod
    def generate_suggestions(business_description, phase, task_function, session_id=None):
        """Generate suggestions for a specific phase or all phases"""
        suggestions = {}
        
        # Update business idea if session_id is provided
        if session_id:
            Session.update_business_idea(session_id, business_description)
        
        # Generate suggestions based on phase
        if phase == 'discover' or phase == 'all':
            suggestions["discover"] = SuggestionService.generate_discover_suggestions(
                business_description, task_function
            )
        
        if phase == 'define' or phase == 'all':
            suggestions["define"] = SuggestionService.generate_define_suggestions(
                business_description, task_function
            )
        
        if phase == 'develop' or phase == 'all':
            suggestions["develop"] = SuggestionService.generate_develop_suggestions(
                business_description, task_function
            )
        
        if phase == 'deliver' or phase == 'all':
            suggestions["deliver"] = SuggestionService.generate_deliver_suggestions(
                business_description, task_function
            )
        
        return suggestions