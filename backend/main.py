from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import asyncio
import uuid
import datetime
from agent_core import AutonomousAgent

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

runs = {}

class RunRequest(BaseModel):
    github_url: str
    team_name: str
    team_leader: str

class RunResponse(BaseModel):
    run_id: str
    message: str

def generate_branch_name(team_name: str, team_leader: str) -> str:
    name = f"{team_name}_{team_leader}_AI_Fix".upper()
    return name.replace(" ", "_").replace("__", "_")

async def real_agent_run(run_id: str, req: RunRequest):
    agent = AutonomousAgent(
        github_url=req.github_url,
        team_name=req.team_name,
        team_leader=req.team_leader,
        run_id=run_id,
        state_dict=runs
    )
    await agent.execute()

@app.post("/api/run-agent", response_model=RunResponse)
async def start_run(req: RunRequest):
    run_id = str(uuid.uuid4())
    runs[run_id] = {
        "id": run_id,
        "status": "queued",
        "github_url": req.github_url,
        "team_name": req.team_name,
        "team_leader": req.team_leader,
        "branch_name": generate_branch_name(req.team_name, req.team_leader),
        "start_time": datetime.datetime.now().isoformat(),
        "timeline": [],
        "fixes": [],
        "fixes_applied": 0,
        "commits": 0,
        "score": 0
    }
    
    asyncio.create_task(real_agent_run(run_id, req))
    return {"run_id": run_id, "message": "Agent execution started"}

@app.get("/api/status/{run_id}")
async def get_status(run_id: str):
    if run_id not in runs:
        return {"error": "Run not found"}
    return runs[run_id]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
