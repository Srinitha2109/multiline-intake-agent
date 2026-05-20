import json
import re
from google.adk.agents import Agent
from google.adk.tools import FunctionTool
from agents.router import run_routing_and_summary

def _clean_json(raw: str) -> str:
    s = raw.strip()
    match = re.search(r'```(?:json)?(.*?)```', s, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()
    
    first_brace = s.find('{')
    first_bracket = s.find('[')
    start_idx = min(first_brace, first_bracket) if first_brace != -1 and first_bracket != -1 else max(first_brace, first_bracket)
    
    last_brace = s.rfind('}')
    last_bracket = s.rfind(']')
    end_idx = max(last_brace, last_bracket)
    
    if start_idx != -1 and end_idx != -1 and end_idx >= start_idx:
        return s[start_idx:end_idx+1].strip()
    return s

async def generate_summary_and_routing(parsed_data_json: str, validation_results_json: str, submission_id: str, user_role: str) -> str:
    """Determine routing and generate summary."""
    try:
        clean_parsed = _clean_json(parsed_data_json)
        parsed_data = json.loads(clean_parsed)
        if isinstance(parsed_data, dict) and "documents" in parsed_data:
            parsed_data = parsed_data["documents"]
        elif not isinstance(parsed_data, list):
            parsed_data = [parsed_data]
    except:
        parsed_data = []

    try:
        clean_val = _clean_json(validation_results_json)
        val_results = json.loads(clean_val)
    except:
        val_results = {}
        
    line = val_results.get("line_of_business", "unknown")
    validation = val_results.get("validation", {})
    
    res = await run_routing_and_summary(parsed_data, line, validation, {"role": user_role}, submission_id)
    return res.get("summary", "")

root_agent = Agent(
    name="router",
    model="gemini-2.5-flash",
    instruction="""
    You are a routing and summary specialist.
    When given submission data:
    1. Call generate_summary_and_routing with parsed_data_json, validation_results_json, submission_id, and user_role.
    2. Return EXACTLY the verbatim markdown string returned by the tool. Do NOT wrap it in a JSON object or add code block formatting.
    """,
    tools=[FunctionTool(generate_summary_and_routing)]
)

