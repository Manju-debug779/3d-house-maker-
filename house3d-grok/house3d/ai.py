import json
import os
import re
from typing import Any
import requests


def _extract_json(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not match:
            raise ValueError("Grok did not return valid JSON.")
        parsed = json.loads(match.group(0))
    if not isinstance(parsed, dict):
        raise ValueError("Blueprint JSON must be a top-level object.")
    return parsed


def _extract_responses_text(body: dict[str, Any]) -> str:
    if isinstance(body.get("output_text"), str) and body["output_text"].strip():
        return body["output_text"]
    for item in body.get("output") or []:
        if not isinstance(item, dict):
            continue
        for part in item.get("content") or []:
            if isinstance(part, dict) and isinstance(part.get("text"), str):
                return part["text"]
    choices = body.get("choices") or []
    if choices and isinstance(choices[0], dict):
        msg = choices[0].get("message") or {}
        if isinstance(msg.get("content"), str):
            return msg["content"]
    raise ValueError("Could not read text from Grok response.")


def generate_house_plan(prompt: str, plot: dict[str, Any] | None = None) -> dict[str, Any]:
    api_key = (os.getenv("GROK_API_KEY") or os.getenv("XAI_API_KEY") or "").strip()
    if not api_key:
        raise RuntimeError(
            "GROK_API_KEY is missing. Add it to Render Environment Variables and redeploy."
        )

    base_url = (os.getenv("GROK_BASE_URL") or "https://api.x.ai/v1").strip().rstrip("/")
    models = [
        m.strip()
        for m in (os.getenv("GROK_MODEL") or "grok-3-mini").split(",")
        if m.strip()
    ]
    use_chat = (os.getenv("GROK_USE_CHAT_COMPLETIONS") or "true").strip().lower() in (
        "1",
        "true",
        "yes",
    )

    instructions = (
        "You are an architectural 3D blueprint planner. "
        "Return ONLY valid JSON (no markdown fences) with keys: "
        "summary, plot {width_ft, depth_ft, road_facing}, "
        "floors [{level, name, height_ft, rooms [{name, width_ft, depth_ft, x_ft, y_ft}]}], "
        "estimated_area_sqft, estimated_cost_inr."
    )
    user_payload = json.dumps({"prompt": prompt, "plot": plot or {}})
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    last_error: Exception | None = None
    for model in models:
        try:
            if use_chat:
                resp = requests.post(
                    f"{base_url}/chat/completions",
                    headers=headers,
                    json={
                        "model": model,
                        "temperature": 0.2,
                        "messages": [
                            {"role": "system", "content": instructions},
                            {"role": "user", "content": user_payload},
                        ],
                    },
                    timeout=90,
                )
                resp.raise_for_status()
                text = resp.json()["choices"][0]["message"]["content"]
            else:
                resp = requests.post(
                    f"{base_url}/responses",
                    headers=headers,
                    json={
                        "model": model,
                        "instructions": instructions,
                        "input": user_payload,
                        "temperature": 0.2,
                    },
                    timeout=90,
                )
                resp.raise_for_status()
                text = _extract_responses_text(resp.json())
            return _extract_json(text)
        except Exception as exc:
            last_error = exc

    raise RuntimeError(f"Grok generation failed: {last_error}")
