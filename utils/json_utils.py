import re
import json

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