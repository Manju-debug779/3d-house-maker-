import json
import os
import sqlite3
import uuid
from flask import Flask, jsonify, render_template, request
from groq import Groq

app = Flask(__name__)

DB_PATH = os.environ.get("DB_PATH", "blueprints.db")
GENERATED_DIR = os.path.join("static", "generated")
os.makedirs(GENERATED_DIR, exist_ok=True)
db_dir = os.path.dirname(DB_PATH)
if db_dir:
    os.makedirs(db_dir, exist_ok=True)

GROQ_MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-20b")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS blueprints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                raw_specs TEXT NOT NULL,
                summary_json TEXT NOT NULL,
                renderer_used TEXT NOT NULL,
                asset_path TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def summarize_with_groq(title: str, category: str, view_angle: str, raw_specs: str) -> dict:
    fallback = {
        "normalized_title": title,
        "category": category,
        "view_angle": view_angle,
        "dimensions": {"width_m": 8.0, "depth_m": 6.0, "floors": 2},
        "key_features": [s.strip() for s in raw_specs.split(",") if s.strip()][:6] or [raw_specs],
        "clean_prompt": (
            f"Isometric 3D wireframe blueprint of {title} ({category}, {view_angle}): {raw_specs}. "
            "Glowing cyan lines on dark navy grid."
        ),
        "source": "local_fallback",
    }

    api_key = os.environ.get("GROQ_API_KEY", "").strip()
    if not api_key:
        return fallback

    try:
        client = Groq(api_key=api_key)
        completion = client.chat.completions.create(
            model=GROQ_MODEL,
            temperature=0.2,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Normalize messy user blueprint input into strict JSON with keys: "
                        "normalized_title (string), category (string), view_angle (string), "
                        "dimensions (object with width_m, depth_m, floors numbers), "
                        "key_features (array of short strings), clean_prompt (string)."
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "title": title,
                            "category": category,
                            "view_angle": view_angle,
                            "raw_specs": raw_specs,
                        }
                    ),
                },
            ],
        )
        content = completion.choices[0].message.content or "{}"
        parsed = json.loads(content)
        dims = parsed.get("dimensions") or {}
        return {
            "normalized_title": str(parsed.get("normalized_title") or title),
            "category": str(parsed.get("category") or category),
            "view_angle": str(parsed.get("view_angle") or view_angle),
            "dimensions": {
                "width_m": float(dims.get("width_m") or 8.0),
                "depth_m": float(dims.get("depth_m") or 6.0),
                "floors": max(1, int(dims.get("floors") or 1)),
            },
            "key_features": list(parsed.get("key_features") or fallback["key_features"])[:6],
            "clean_prompt": str(parsed.get("clean_prompt") or fallback["clean_prompt"]),
            "source": "groq",
        }
    except Exception:
        return fallback


def escape_xml(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def build_wireframe_svg(summary: dict) -> str:
    dims = summary["dimensions"]
    floors = min(max(int(dims["floors"]), 1), 4)
    features = summary["key_features"]

    layers = []
    for f in range(floors):
        y_off = 390 - f * 88
        layers.append(
            f'<polygon points="600,{y_off-120} 920,{y_off-25} 600,{y_off+70} 280,{y_off-25}" '
            'fill="rgba(14,165,233,0.08)" stroke="#7dd3fc" stroke-width="2.5"/>'
        )
        layers.append(
            f'<polyline points="280,{y_off-25} 280,{y_off+45} 600,{y_off+140} 920,{y_off+45} 920,{y_off-25}" '
            'fill="none" stroke="#38bdf8" stroke-width="1.8" opacity="0.85"/>'
        )
        for i in range(1, 4):
            t = i / 4.0
            x1 = 600 + (280 - 600) * t
            y1 = (y_off - 120) + ((y_off - 25) - (y_off - 120)) * t
            x2 = 920 + (600 - 920) * t
            y2 = (y_off - 25) + ((y_off + 70) - (y_off - 25)) * t
            layers.append(
                f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                'stroke="#38bdf8" stroke-width="0.9" opacity="0.45"/>'
            )

    top_y = 390 - (floors - 1) * 88 - 120
    layers.append(
        f'<polyline points="280,{top_y+95} 600,{top_y-75} 920,{top_y+95}" '
        'fill="none" stroke="#bae6fd" stroke-width="2.2"/>'
    )
    layers.append(
        f'<line x1="600" y1="{top_y-75}" x2="600" y2="{top_y+190}" '
        'stroke="#7dd3fc" stroke-width="1.2" stroke-dasharray="6 6" opacity="0.7"/>'
    )

    feature_pills = "".join(
        f'<text x="36" y="{120 + idx * 26}" fill="#bae6fd" font-size="14" font-family="monospace">'
        f'+ {escape_xml(str(feat)[:42])}</text>'
        for idx, feat in enumerate(features)
    )

    title_esc = escape_xml(summary["normalized_title"][:48])
    cat_esc = escape_xml(summary["category"].upper())
    angle_esc = escape_xml(summary["view_angle"])

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 675" width="1200" height="675">
  <defs>
    <pattern id="grid" width="30" height="30" patternUnits="userSpaceOnUse">
      <path d="M 30 0 L 0 0 0 30" fill="none" stroke="#163252" stroke-width="1"/>
    </pattern>
  </defs>
  <rect width="1200" height="675" fill="#061224"/>
  <rect width="1200" height="675" fill="url(#grid)"/>
  <text x="36" y="48" fill="#7dd3fc" font-size="22" font-family="monospace" font-weight="bold">
    {title_esc}
  </text>
  <text x="36" y="76" fill="#38bdf8" font-size="14" font-family="monospace">
    {cat_esc} | {dims["width_m"]}m x {dims["depth_m"]}m | {floors}F | {angle_esc}
  </text>
  {"".join(layers)}
  {feature_pills}
</svg>
"""


init_db()


@app.route("/health")
def health():
    return jsonify(
        {
            "status": "ok",
            "groq_configured": bool(os.environ.get("GROQ_API_KEY", "").strip()),
            "model": GROQ_MODEL,
        }
    )


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/blueprints", methods=["GET"])
def list_blueprints():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM blueprints ORDER BY id DESC").fetchall()
    return jsonify([dict(row) for row in rows])


@app.route("/api/generate", methods=["POST"])
def generate_blueprint():
    data = request.get_json(force=True)
    title = (data.get("title") or "").strip()
    category = (data.get("category") or "architectural").strip().lower()
    view_angle = (data.get("view_angle") or "isometric 3/4 cutaway").strip()
    raw_specs = (data.get("specs") or "").strip()

    if not title or not raw_specs:
        return jsonify({"error": "Title and specs are required."}), 400

    summary = summarize_with_groq(title, category, view_angle, raw_specs)
    svg_content = build_wireframe_svg(summary)

    filename = f"{uuid.uuid4().hex}.svg"
    rel_path = f"/static/generated/{filename}"
    with open(os.path.join(GENERATED_DIR, filename), "w", encoding="utf-8") as f:
        f.write(svg_content)

    summary_json = json.dumps(summary)
    renderer_used = f"{summary['source']}+svg_wireframe"

    with get_db() as conn:
        cursor = conn.execute(
            """
            INSERT INTO blueprints
                (title, category, raw_specs, summary_json, renderer_used, asset_path)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (title, category, raw_specs, summary_json, renderer_used, rel_path),
        )
        row = conn.execute(
            "SELECT * FROM blueprints WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()

    result = dict(row)
    result["summary"] = summary
    return jsonify(result), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
