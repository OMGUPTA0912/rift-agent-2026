# Autonomous CI/CD Healing Agent

A fully autonomous agentic system built for the **RIFT 2026 Hackathon** (AI/ML • DevOps Automation • Agentic Systems Track) that dynamically clones repositories, tests code in a secure sandboxed environment, detects failures, and auto-generates code fixes using LLMs, pushing them back to GitHub automatically.

![Dashboard Preview](./dashboard-preview.png) <!-- Add your screenshot here -->

## 🔗 Project Deliverables

- **Live Deployment**: [Insert Vercel/Netlify URL]
- **LinkedIn Video**: [Insert LinkedIn Video URL]
- **GitHub Repository**: [Insert GitHub URL]

## 🏗️ Architecture

```mermaid
graph TD
    A[React Dashboard] -->|Triggers| B(FastAPI Backend)
    B --> C{Agent Orchestrator}
    C --> D[Git Agent: Clone Code]
    D --> E[Docker Test Agent]
    E -->|Errors Detected| F[LLM Fix Agent]
    F -->|Patches Code| E
    E -->|All Tests Pass| G[Git Agent: Commit & Push]
    G --> B
```

The system is built on a **Multi-Agent Architecture**:
1. **Orchestrator**: Manages the pipeline state and iteration cycle.
2. **Git Agent**: Handles cloning repositories and pushing new branches (`TEAMNAME_LEADERNAME_AI_Fix`).
3. **Execution Agent**: Safely runs tests using a Docker isolation layer.
4. **Fix Agent**: An LLM-powered module that ingests error traces and provides exact file/line bug fixes.

## 🚀 Installation & Environment Setup

### Prerequisites
- Node.js (v18+)
- Python (3.10+)
- Docker Desktop or Engine (required for sandboxing)
- Git CLI authenticated (to clone and push)
- OpenAI / Gemini API Key

### Backend Setup
1. `cd backend`
2. `pip install -r requirements.txt`
3. Set your environment variables in `.env`:
   ```env
   LLM_API_KEY=your_key_here
   GITHUB_PAT=your_github_token_here
   ```
4. `python main.py`

### Frontend Setup
1. `cd frontend`
2. `npm install`
3. `npm run dev`

## 🛠 Usage Examples

1. Open the React Dashboard.
2. Enter your repository URL (e.g., `https://github.com/myuser/failing-tests-repo`).
3. Input the Team Name and Leader Name.
4. Click **Run Agent**.
5. Watch the real-time timeline as the agent clones, analyzes, and patches syntax, linting, or type errors, until it commits a final `[AI-AGENT]` branch!

## 🐛 Supported Bug Types 
- LINTING
- SYNTAX
- LOGIC
- TYPE_ERROR
- IMPORT
- INDENTATION

## 💻 Tech Stack
- **Frontend**: React, Vite, Vanilla CSS
- **Backend**: FastAPI, Pydantic, Python asyncio
- **Agentics/LLM**: Base LLM APIs, multi-agent tool loops.
- **DevOps**: Docker SDK for Python, GitPython.

## ⚠️ Known Limitations
- The Git push functionality requires local authentication context (SSH/PAT).
- Test execution assumes standard `npm test` or `pytest` configurations present at the repo root.
- Very complex architectural bugs spanning 5+ files might challenge the LLM context limits within consecutive iterations.

## 👥 Team Members
- **Leader Name** - Role
- **Member 2 Name** - Role

---
*Built for RIFT 2026 Hackathon!*
