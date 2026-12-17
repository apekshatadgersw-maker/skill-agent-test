# app.py - a tiny web server for the agent
# Run: uvicorn app:app --reload   then open http://localhost:8000

import shutil
import tempfile
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

from agent import run_agent

app = FastAPI()


class Files(BaseModel):
    en_json: str
    ja_json: str


@app.get("/")
def home():
    return FileResponse("index.html")          # show the web page


@app.post("/fix")
def fix(files: Files):
    # 1. Make a temporary project folder with the two files and the skill
    folder = Path(tempfile.mkdtemp())
    (folder / "messages").mkdir()
    (folder / "messages" / "en.json").write_text(files.en_json, encoding="utf-8")
    (folder / "messages" / "ja.json").write_text(files.ja_json, encoding="utf-8")
    shutil.copytree(".claude/skills", folder / ".claude" / "skills")

    # 2. Run the agent on that folder
    steps, message = run_agent(folder, "Check my Japanese translations and add any missing keys.")

    # 3. Send back what the agent did and the fixed ja.json
    fixed_ja = (folder / "messages" / "ja.json").read_text(encoding="utf-8")
    return {"steps": steps, "message": message, "fixed_ja": fixed_ja}
