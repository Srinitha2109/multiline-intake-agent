import json
import re
from google.adk.agents import Agent
from google.adk.tools import FunctionTool
from agents.validator import classify_line_of_business as _classify_line_of_business
from agents.validator import validate_completeness as _validate_completeness

def _parse_json(raw: str) -> list:
    s = raw.strip()
    match = re.search(r'```(?:json)?(.*?)```', s, re.DOTALL | re.IGNORECASE)
    if match:
        s = match.group(1).strip()
    else:
        first_brace = s.find('{')
        first_bracket = s.find('[')
        start_idx = min(first_brace, first_bracket) if first_brace != -1 and first_bracket != -1 else max(first_brace, first_bracket)
        
        last_brace = s.rfind('}')
        last_bracket = s.rfind(']')
        end_idx = max(last_brace, last_bracket)
        
        if start_idx != -1 and end_idx != -1 and end_idx >= start_idx:
            s = s[start_idx:end_idx+1].strip()
    try:
        obj = json.loads(s)
        return obj if isinstance(obj, list) else [obj]
    except:
        return []

async def classify_line_of_business(parsed_data_json: str) -> dict:
    """Classify the line of business."""
    return await _classify_line_of_business(_parse_json(parsed_data_json))

async def validate_completeness(parsed_data_json: str, line_of_business: str) -> dict:
    """Validate completeness."""
    return await _validate_completeness(_parse_json(parsed_data_json), line_of_business)

root_agent = Agent(
    name="validator",
    model="gemini-2.5-pro",
    instruction="""
    You are a validation and classification specialist.
    When given parsed document data:
    1. Call classify_line_of_business with the parsed data
    2. Call validate_completeness with parsed data and the classified line
    3. Return both results combined in EXACTLY this JSON format:
    {
      "classification": <results from classify_line_of_business>,
      "validation": <results from validate_completeness>
    }
    Do not add markdown formatting or text outside the JSON.
    Never invent data. Only return tool outputs.
    """,
    tools=[FunctionTool(classify_line_of_business),
           FunctionTool(validate_completeness)]
)
