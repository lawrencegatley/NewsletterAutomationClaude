"""
Queries xAI Grok API for research on a given topic.
Returns structured content: summary, key points, statistics, and infographic specs.

Usage:
    python tools/grok_research.py --topic "AI in healthcare"

Output:
    JSON written to .tmp/research_{slug}.json
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

XAI_API_KEY = os.getenv("XAI_API_KEY")
API_URL = "https://api.x.ai/v1/chat/completions"
MODEL = "grok-3"


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def research_topic(topic: str) -> dict:
    if not XAI_API_KEY:
        print("ERROR: XAI_API_KEY not set in .env", file=sys.stderr)
        sys.exit(1)

    prompt = f"""Research the topic: "{topic}"

Return a JSON object with this exact structure:
{{
  "topic": "{topic}",
  "summary": "2-3 sentence overview of the topic",
  "sections": [
    {{
      "title": "Section title",
      "body": "2-3 paragraph body copy for this section",
      "key_points": ["bullet point 1", "bullet point 2", "bullet point 3"],
      "infographic": {{
        "type": "bar|pie|line|stat_block|comparison",
        "title": "Infographic title",
        "description": "What this infographic should show",
        "data": {{}}
      }}
    }}
  ],
  "call_to_action": "Closing sentence or action for readers",
  "sources": ["source 1", "source 2"]
}}

Generate 3-4 sections. For each infographic, populate the data field with real numbers/percentages appropriate for the chart type:
- bar: {{"labels": [...], "values": [...], "x_label": "...", "y_label": "..."}}
- pie: {{"labels": [...], "values": [...]}}
- line: {{"x": [...], "y": [...], "x_label": "...", "y_label": "..."}}
- stat_block: {{"stats": [{{"label": "...", "value": "...", "unit": "..."}}]}}
- comparison: {{"items": [{{"name": "...", "metrics": [{{"label": "...", "value": ...}}]}}]}}

Return only valid JSON, no markdown fences."""

    headers = {
        "Authorization": f"Bearer {XAI_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You are a research assistant that returns structured JSON for newsletter generation. Always return valid JSON only, no markdown.",
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }

    response = requests.post(API_URL, headers=headers, json=payload, timeout=60)
    response.raise_for_status()

    raw = response.json()["choices"][0]["message"]["content"].strip()

    # Strip markdown fences if model adds them despite instructions
    if raw.startswith("```"):
        raw = re.sub(r"^```[a-z]*\n?", "", raw)
        raw = re.sub(r"\n?```$", "", raw)

    research = json.loads(raw)
    return research


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--topic", required=True, help="Newsletter topic")
    args = parser.parse_args()

    print(f"Researching: {args.topic}")
    research = research_topic(args.topic)

    out_path = Path(".tmp") / f"research_{slugify(args.topic)}.json"
    out_path.parent.mkdir(exist_ok=True)
    out_path.write_text(json.dumps(research, indent=2))

    print(f"Research saved to {out_path}")
    print(f"Sections: {len(research.get('sections', []))}")
    return str(out_path)


if __name__ == "__main__":
    main()
