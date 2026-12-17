# 🇯🇵 Japanese Translation Fixer: an AI agent with skills

An AI agent that finds missing Japanese translations in a web app and adds them for you.
I built it from scratch, with no agent framework, to learn how coding agents like Claude Code and Copilot work inside.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688)
![Gemini](https://img.shields.io/badge/LLM-Gemini-orange)
![Agent Skills](https://img.shields.io/badge/Agent-Skills-purple)



---

## ✨ What it does

You paste `en.json` and `ja.json`. Click **Fix with AI**. The agent:

1. Picks the right skill for the task
2. Runs a checker script and finds the missing keys
3. Writes natural Japanese translations into `ja.json`
4. Runs the checker again to confirm nothing is missing

```
Before:  3 missing keys  ❌
After:   0 missing keys  ✅
```

---

## 🧠 How the agent works

An agent is a **loop**. The LLM only *decides* what to do. My Python code *does* it.

```mermaid
flowchart TD
    A[👤 User: Check my Japanese translations] --> B[📚 Agent reads skill descriptions<br/>from .claude/skills]
    B --> C{🤖 Gemini decides:<br/>tool call or done?}
    C -- tool call --> D[🛠️ My Python code runs the tool<br/>load_skill · run_command · read_file · write_file]
    D --> E[📨 Result goes back to Gemini]
    E --> C
    C -- done --> F[✅ Fixed ja.json + list of steps]
```

**In simple words**
- 🧠 **Gemini = the brain.** It reads the task and answers either "run this tool" or "I'm done".
- 🖐️ **My Python code = the hands.** It runs the tool and sends the result back.
- 🔁 **This repeats** until the job is finished (maximum 20 steps).

---

## 📘 Skill vs agent

| | Skill | Agent |
|---|---|---|
| What it is | Instructions + a script (`SKILL.md`, `check.py`) | A program that runs the loop (`agent.py`) |
| Can it run alone? | No | Yes |
| Example | "How to fix Japanese translations" | Claude Code, Copilot, or **my `agent.py`** |

The same skill works in **Claude Code**, **Copilot in VS Code**, and **my own agent**.

---

## 🛡️ Safety rules

The LLM can only *ask*. My code decides what is allowed:

- Only scripts inside `.claude/skills/` can run
- No files outside the project folder can be read or written
- The agent stops after 20 steps

---

## 📁 Project structure

```
.
├── .claude/skills/ja-check/
│   ├── SKILL.md            # when and how to use the skill
│   └── scripts/check.py    # finds missing keys (no AI, exact)
├── agent.py                # the agent loop
├── app.py                  # FastAPI server
├── index.html              # simple web page
├── messages/               # example en.json and ja.json
├── .env.example
└── requirements.txt
```

---

## 🚀 Run it

```bash
pip install -r requirements.txt
cp .env.example .env          # add your GEMINI_API_KEY
```

**From the terminal**
```bash
python3 agent.py . "Check my Japanese translations"
```

**As a web app**
```bash
uvicorn app:app --reload
# open http://localhost:8000
```

---

## 🧰 Tech

Python · FastAPI · Gemini API (function calling) · Agent Skills (`SKILL.md`) · HTML + Tailwind

---

## 🔭 Next steps

- [ ] Find hardcoded English text in React components
- [ ] Check politeness (です/ます vs だ/である)
- [ ] Paste a GitHub URL instead of JSON

---

## 👩‍💻 About me

I'm Apeksha, a full stack developer working in English and Japanese.
I build web apps with Next.js and FastAPI, and I'm exploring how AI agents can solve real localisation problems for teams bringing products to Japan.
