# 3D Blueprint Generator (Groq + Flask + Render)

## Deploy on Render
1. Push this folder to GitHub (or upload).
2. Create a **Web Service** on Render:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn app:app`
3. In **Environment**, add:
   - `GROQ_API_KEY` = your rotated Groq API key
   - Optional: `GROQ_MODEL` = `openai/gpt-oss-20b`
   - Optional: `DB_PATH` = `/opt/render/project/data/blueprints.db` (if using a Render Disk)
