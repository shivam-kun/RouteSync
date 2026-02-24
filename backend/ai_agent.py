"""
Generative AI agent powered by Groq (LLaMA 3 70B).

Parses natural-language route-planning prompts into structured JSON
that the VRP solver can consume. Also generates driver briefings.
"""

from __future__ import annotations

import json
import os
import logging
from typing import List, Dict, Any

from groq import Groq

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# System prompts
# ---------------------------------------------------------------------------

_INTENT_SYSTEM_PROMPT = """\
You are a logistics routing assistant. The user will describe a route-planning
scenario in natural language. Extract the following fields and return ONLY a
JSON object (no markdown, no explanation):

{
  "vehicle_count": <integer – number of vehicles/trucks requested, default 1>,
  "constraints": [<list of constraint strings, e.g. "avoid city center">],
  "locations": [<list of location name strings mentioned, or null if none>]
}

Rules:
- vehicle_count must be a positive integer (minimum 1).
- constraints should capture any restrictions, preferences, or special
  instructions (time windows, avoid zones, priority stops, etc.).
- locations should list place names / addresses mentioned in the prompt.
  If no specific locations are mentioned, set locations to null.
- Always return valid JSON. No extra keys.
"""

_BRIEFING_SYSTEM_PROMPT = """\
You are a logistics dispatcher. Analyze this route data. Identify high-traffic areas (>8000 volume) and warn the driver. Summarize the route conditions in 2 short sentences.
"""

# ---------------------------------------------------------------------------
# Functions
# ---------------------------------------------------------------------------

def parse_user_intent(prompt: str) -> dict:
    """Parse a natural-language route request into structured JSON."""
    default_result = {
        "vehicle_count": 1,
        "constraints": [],
        "locations": None,
    }

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        logger.warning("GROQ_API_KEY not set – skipping AI intent parsing.")
        return default_result

    try:
        client = Groq(api_key=api_key)

        chat_completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": _INTENT_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
        )

        raw_text = chat_completion.choices[0].message.content
        parsed = json.loads(raw_text)

        # Validate / sanitise the returned fields
        result: dict = {}
        result["vehicle_count"] = max(1, int(parsed.get("vehicle_count", 1)))
        result["constraints"] = [
            str(c) for c in parsed.get("constraints", [])
        ]
        raw_locations = parsed.get("locations")
        result["locations"] = (
            [str(loc) for loc in raw_locations]
            if isinstance(raw_locations, list)
            else None
        )

        return result

    except Exception as exc:
        logger.error("Groq intent parsing failed: %s", exc)
        return default_result


def generate_driver_briefing(route_data: List[Dict[str, Any]]) -> str:
    """Generate a short driver briefing based on traffic data.

    Parameters
    ----------
    route_data : List[Dict]
        List of dictionaries containing 'road_name' and 'traffic_volume'.
    
    Returns
    -------
    str
        A short briefing text.
    """
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key or not route_data:
        return "Traffic data analysis unavailable."

    try:
        client = Groq(api_key=api_key)
        
        # Format data for the LLM
        data_summary = "\n".join([
            f"- {item.get('road_name', 'Unknown Road')}: {item.get('traffic_volume', 0)} volume"
            for item in route_data
        ])

        chat_completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": _BRIEFING_SYSTEM_PROMPT},
                {"role": "user", "content": f"Route Data:\n{data_summary}"},
            ],
            temperature=0.5,
            max_tokens=150,
        )

        return chat_completion.choices[0].message.content.strip()

    except Exception as exc:
        logger.error("Groq briefing generation failed: %s", exc)
        return "Unable to generate driver briefing at this time."
