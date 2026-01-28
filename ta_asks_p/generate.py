import json
import openai
from utils.json_utils import fix_truncated_json
from celery import shared_task

@shared_task(bind=True, autoretry_for=(openai.OpenAIError,), retry_backoff=True, max_retries=3)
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