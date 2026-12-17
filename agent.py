# agent.py - my first agent, now callable from the web app
# Run: python3 agent.py my-test-app "Check my Japanese translations"
# Web app:  from agent import run_agent
 
import os
import subprocess
import sys
from pathlib import Path
 
from dotenv import load_dotenv
from google import genai
from google.genai import types
 
load_dotenv(Path(__file__).parent / ".env")   # loads GEMINI_API_KEY
 
MODEL = "gemini-3.8-flash"
MAX_STEPS = 20
 
# Descriptions of the tools, so the LLM knows what it can ask for
TOOL_DESCRIPTIONS = [
    {"name": "load_skill",
     "description": "Read the full SKILL.md of a skill, by the skill's name.",
     "parameters": {"type": "object",
                    "properties": {"name": {"type": "string"}},
                    "required": ["name"]}},
    {"name": "run_command",
     "description": "Run a skill script, for example: python .claude/skills/ja-check/scripts/check.py .",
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
 
 
def run_agent(project_folder, task):
    """Run the agent loop. Returns (steps, final_message)."""
    if not os.getenv("GEMINI_API_KEY"):
        raise RuntimeError("No GEMINI_API_KEY found. Put it in a .env file next to agent.py.")
 
    project = Path(project_folder).resolve()
    skills_dir = project / ".claude" / "skills"
    skill_files = list(skills_dir.glob("*/SKILL.md"))
    if not skill_files:
        raise RuntimeError(f"No skills found in {skills_dir}")
 
    # ---------- 1. Read the name + description of every skill ----------
    skill_list = "\n\n".join(
        f.read_text(encoding="utf-8").split("---")[1].strip() for f in skill_files
    )
 
    # ---------- 2. The tools (the agent's "hands") ----------
    def load_skill(name):
        return (skills_dir / name / "SKILL.md").read_text(encoding="utf-8")
 
    def run_command(command):
        parts = command.split()
        # Safety: only allow "python .claude/skills/..." commands
        if len(parts) < 2 or parts[0] not in ("python", "python3") or not parts[1].startswith(".claude/skills/"):
            return "Not allowed. Only skill scripts can run."
        parts[0] = sys.executable
        result = subprocess.run(parts, cwd=project, capture_output=True, text=True, timeout=60)
        return result.stdout + result.stderr
 
    def safe_path(path):
        full_path = (project / path).resolve()
        # Safety: never touch files outside the project folder
        if not full_path.is_relative_to(project):
            raise ValueError("That file is outside the project.")
        return full_path
 
    def read_file(path):
        return safe_path(path).read_text(encoding="utf-8")
 
    def write_file(path, content):
        safe_path(path).write_text(content, encoding="utf-8")
        return "File saved."
 
    tools = {"load_skill": load_skill, "run_command": run_command,
             "read_file": read_file, "write_file": write_file}
 
    config = types.GenerateContentConfig(
        system_instruction=(
            "You are a coding agent working in a project folder.\n"
            "These skills are available:\n\n" + skill_list + "\n\n"
            "If a skill matches the user's task, call load_skill first, then follow its steps."
        ),
        tools=[types.Tool(function_declarations=TOOL_DESCRIPTIONS)],
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )
    client = genai.Client()
 
    # ---------- 3. The loop ----------
    history = [types.Content(role="user", parts=[types.Part.from_text(text=task)])]
    steps = []
 
    for _ in range(MAX_STEPS):
        response = client.models.generate_content(model=MODEL, contents=history, config=config)
        history.append(response.candidates[0].content)
 
        if not response.function_calls:              # no tool requests = finished
            return steps, response.text or ""
 
        answers = []
        for call in response.function_calls:
            args = dict(call.args or {})
            try:
                result = tools[call.name](**args)   # OUR code does the action
            except Exception as error:
                result = f"Error: {error}"
            steps.append({"tool": call.name, "args": args, "result": str(result)[:1000]})
            answers.append(types.Part.from_function_response(
                name=call.name, response={"result": result}, id=call.id))
 
        history.append(types.Content(role="user", parts=answers))
 
    return steps, f"Stopped after {MAX_STEPS} steps."
 
 
# Still works from the terminal
if __name__ == "__main__":
    steps, final_message = run_agent(sys.argv[1], sys.argv[2])
    for step in steps:
        print(f"-> {step['tool']} {step['args']}")
    print("\nAgent:", final_message)
 