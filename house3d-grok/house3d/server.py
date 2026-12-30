import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory
import requests

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

import ai  # noqa: E402
import db  # noqa: E402
from plan import fallback_plan, normalize_plan  # noqa: E402

app = Flask(__name__, static_folder=str(BASE_DIR / "static"), static_url_path="")
db.init_db()

MAX_PROMPT = 600


def err(message: str, status: int = 400):
    return jsonify({"error": message}), status


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/healthz")
def healthz():
    return jsonify({"status": "ok"}), 200


@app.get("/api/plans")
def list_plans():
    return jsonify({"plans": db.list_plans(20)}), 200


@app.post("/api/plan")
def create_plan():
    body = request.get_json(silent=True) or {}
    prompt = str(body.get("prompt") or "").strip()
    if not prompt:
        return err("Prompt is required.", 400)
    if len(prompt) > MAX_PROMPT:
        return err(f"Prompt must be {MAX_PROMPT} characters or fewer.", 400)

    plot = body.get("plot") if isinstance(body.get("plot"), dict) else {}
    plot_with_prompt = {**plot, "prompt": prompt}

    try:
        raw = ai.generate_house_plan(prompt=prompt, plot=plot_with_prompt)
        plan = normalize_plan(raw, plot=plot_with_prompt)
        plan_id = db.save_plan(prompt, plan)
        return jsonify({"id": plan_id, "plan": plan}), 200
    except RuntimeError as exc:
        return err(str(exc), 400)
    except requests.HTTPError as exc:
        detail = exc.response.text[:400] if exc.response is not None else str(exc)
        return err(f"Grok API HTTP error: {detail}", 502)
    except Exception as exc:
        plan = fallback_plan(prompt, plot=plot_with_prompt)
        return jsonify({"id": None, "plan": plan, "warning": str(exc)}), 200


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
