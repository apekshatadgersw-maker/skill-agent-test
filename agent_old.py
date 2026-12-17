# agent.py - my first agent
# Run: python3 agent.py my-test-app "Check my Japanese translations"

import os
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

# Load GEMINI_API_KEY from the .env file next to this script
load_dotenv(Path(__file__).parent / ".env")
if not os.getenv("GEMINI_API_KEY"):
    sys.exit("No GEMINI_API_KEY found. Put it in a .env file next to agent.py.")

MODEL = "gemini-3.8-flash"
PROJECT = Path(sys.argv[1]).resolve()   # the app folder
TASK = sys.argv[2]                      # what you ask the agent
SKILLS = PROJECT / ".claude" / "skills"

client = genai.Client()                 # uses GEMINI_API_KEY from .env

skill_files = list(SKILLS.glob("*/SKILL.md"))
if not skill_files:
    sys.exit(f"No skills found in {SKILLS}. Check the project folder you passed.")
print(f"Project: {PROJECT}")
print(f"Skills found: {[f.parent.name for f in skill_files]}")


# ---------- 1. Read the name + description of every skill ----------
def list_skills():
    descriptions = []
    for skill_file in skill_files:
        text = skill_file.read_text(encoding="utf-8")
        top_part = text.split("---")[1]          # the part between the two ---
        descriptions.append(top_part.strip())
    return "\n\n".join(descriptions)


# ---------- 2. The tools (the agent's "hands") ----------
def load_skill(name):
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


def run_command(command):
    parts = command.split()
    # Safety: only allow "python .claude/skills/..." commands
    if len(parts) < 2 or parts[0] not in ("python", "python3") or not parts[1].startswith(".claude/skills/"):
        return "Not allowed. Only skill scripts can run."
    parts[0] = sys.executable                    # use the same Python as this script
    result = subprocess.run(parts, cwd=PROJECT, capture_output=True, text=True, timeout=60)
    return result.stdout + result.stderr


def safe_path(path):
    full_path = (PROJECT / path).resolve()
    # Safety: never touch files outside the project folder
    if not full_path.is_relative_to(PROJECT):
        raise ValueError("That file is outside the project.")
    return full_path


def read_file(path):
    return safe_path(path).read_text(encoding="utf-8")


def write_file(path, content):
    safe_path(path).write_text(content, encoding="utf-8")
    return "File saved."


TOOL_FUNCTIONS = {
    "load_skill": load_skill,
    "run_command": run_command,
    "read_file": read_file,
    "write_file": write_file,
}

# Descriptions of the tools, so the LLM knows what it can ask for
TOOL_DESCRIPTIONS = [
    {"name": "load_skill",
     "description": "Read the full SKILL.md of a skill, by the skill's name.",
     "parameters": {"type": "object",
                    "properties": {"name": {"type": "string"}},
                    "required": ["name"]}},
    {"name": "run_command",
     "description": "Run a skill script, for example: python .claude/skills/ja-l10n-check/scripts/check.py .",
     "parameters": {"type": "object",
                    "properties": {"command": {"type": "string"}},
                    "required": ["command"]}},
    {"name": "read_file",
     "description": "Read a file. The path is relative to the project folder.",
     "parameters": {"type": "object",
                    "properties": {"path": {"type": "string"}},
                    "required": ["path"]}},
    {"name": "write_file",
     "description": "Replace the whole content of a file. The path is relative to the project folder.",
     "parameters": {"type": "object",
                    "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
                    "required": ["path", "content"]}},
]

config = types.GenerateContentConfig(
    system_instruction=(
        "You are a coding agent working in a project folder.\n"
        "These skills are available:\n\n" + list_skills() + "\n\n"
        "If a skill matches the user's task, call load_skill first, then follow its steps."
    ),
    tools=[types.Tool(function_declarations=TOOL_DESCRIPTIONS)],
    automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
)


# ---------- 3. The loop (the agent's "brain + hands" working together) ----------
history = [types.Content(role="user", parts=[types.Part.from_text(text=TASK)])]

for step in range(20):                                   # safety: max 20 trips
    print(f"\n[step {step + 1}] asking Gemini...", flush=True)
    response = client.models.generate_content(model=MODEL, contents=history, config=config)
    history.append(response.candidates[0].content)       # remember what the LLM said

    if not response.function_calls:                      # no tool requests = finished
        print("\nAgent:", response.text)
        break

    answers = []
    for call in response.function_calls:                 # the LLM asked for a tool
        args = dict(call.args or {})
        print(f"-> {call.name} {args}")
        try:
            result = TOOL_FUNCTIONS[call.name](**args)   # OUR code does the action
        except Exception as error:
            result = f"Error: {error}"
        answers.append(types.Part.from_function_response(
            name=call.name, response={"result": result}, id=call.id))

    history.append(types.Content(role="user", parts=answers))  # send results back
else:
    print("\nStopped after 20 steps.")

