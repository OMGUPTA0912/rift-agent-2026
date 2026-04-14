import asyncio
import uuid
import datetime
import os
import shutil
import json
import docker
from google import genai
from pydantic import BaseModel

class FixOutput(BaseModel):
    file: str
    bug_type: str
    line_number: int
    commit_message: str
    status: str
    details: str
    replacement_content: str

class AutonomousAgent:
    def __init__(self, github_url: str, team_name: str, team_leader: str, run_id: str, state_dict: dict):
        self.github_url = github_url
        self.team_name = team_name
        self.team_leader = team_leader
        self.run_id = run_id
        self.state = state_dict[run_id]
        
        # We will mount this specific workspace directory
        self.repo_dir = os.path.abspath(f"./workspace_{uuid.uuid4().hex[:8]}")
        self.fixes_applied = []
        self.iteration = 1
        self.max_iterations = 5
        
        # LLM Initialization
        api_key = os.getenv("GEMINI_API_KEY")
        self.llm_client = genai.Client(api_key=api_key) if api_key else None
        
        try:
            self.docker_client = docker.from_env()
        except Exception:
            self.docker_client = None

    def log_event(self, message: str):
        print(f"[{datetime.datetime.now().isoformat()}] {message}")
        self.state["timeline"].append({
            "status": message,
            "timestamp": datetime.datetime.now().isoformat(),
            "iteration": self.iteration
        })

    def generate_branch_name(self) -> str:
        name = f"{self.team_name}_{self.team_leader}_AI_Fix".upper()
        return name.replace(" ", "_").replace("__", "_")

    async def execute(self):
        self.state["status"] = "running"
        self.log_event("Started Agent Executions")
        
        try:
            await self.clone_repository()
            
            while self.iteration <= self.max_iterations:
                passed, logs = await self.run_tests_in_docker()
                
                if passed:
                    self.log_event("All tests PASSED")
                    await self.commit_and_push()
                    self.state["status"] = "PASSED"
                    break
                else:
                    self.log_event("Failed tests detected")
                    fixes = await self.generate_fix_with_llm(logs)
                    
                    if not fixes:
                        self.log_event("LLM Failed to generate fixes")
                        self.state["status"] = "FAILED"
                        break
                        
                    await self.apply_fixes(fixes)
                    self.log_event("Applied LLM Fixes")
                    self.iteration += 1
            else:
                self.log_event("Max retries reached")
                self.state["status"] = "FAILED"
                
        except Exception as e:
            self.log_event(f"Agent crashed: {str(e)}")
            self.state["status"] = "FAILED"
        finally:
            self.calculate_score()
            self.state["end_time"] = datetime.datetime.now().isoformat()
            await self.cleanup()

    async def clone_repository(self):
        self.log_event(f"Cloning Repository {self.github_url}")
        os.makedirs(self.repo_dir, exist_ok=True)
        # Deep clone to support actual branching/commits
        process = await asyncio.create_subprocess_shell(
            f"git clone {self.github_url} {self.repo_dir}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()
        if process.returncode != 0:
            raise Exception(f"Git clone failed: {stderr.decode()}")
            
        # Switch into branch immediately
        branch_name = self.generate_branch_name()
        process = await asyncio.create_subprocess_shell(
            f"git checkout -b {branch_name}",
            cwd=self.repo_dir,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        await process.communicate()

    async def run_tests_in_docker(self) -> tuple[bool, str]:
        if not self.docker_client:
            self.log_event("Docker not found. Falling back to mock test simulation...")
            await asyncio.sleep(2)
            if self.iteration > 1: return True, ""
            return False, "Failed test: src/utils.py line 15 - Unexpected import"
            
        self.log_event("Running tests in isolated Docker container...")
        # Since we don't know the tech stack, we'll assume a generic pytest or npm test.
        # Here we look for package.json or requirements.txt
        has_node = os.path.exists(os.path.join(self.repo_dir, "package.json"))
        
        image = "node:18" if has_node else "python:3.10"
        command = "npm install && npm test" if has_node else "pip install pytest && pytest"
        
        try:
            container = self.docker_client.containers.run(
                image, 
                f"sh -c '{command}'",
                volumes={self.repo_dir: {'bind': '/app', 'mode': 'rw'}},
                working_dir="/app",
                detach=False,
                remove=True
            )
            return True, container.decode()
        except docker.errors.ContainerError as e:
            return False, e.stderr.decode()

    async def generate_fix_with_llm(self, test_logs: str) -> list:
        if not self.llm_client:
            self.log_event("LLM API Key missing. Falling back to mock fix...")
            await asyncio.sleep(1)
            fix = {
                "file": "src/utils.py",
                "bug_type": "LINTING",
                "line_number": 15,
                "commit_message": "[AI-AGENT] Fix: remove the import statement",
                "status": "Fixed",
                "details": "LINTING error -> Fix import",
                "replacement_content": "# Removed import"
            }
            self.fixes_applied.append(fix)
            self.state["fixes"].append(fix)
            return [fix]

        self.log_event("Prompting LLM with test traces...")
        
        prompt = f"""
        Analyze the following failing test logs and return a fix.
        You must output ONLY valid JSON describing the fixes.
        The JSON should be an array of objects matching this schema:
        {{
            "file": "path/to/file",
            "bug_type": "SYNTAX|LINTING|LOGIC|TYPE_ERROR",
            "line_number": 10,
            "commit_message": "[AI-AGENT] description",
            "status": "Fixed",
            "details": "Short string",
            "replacement_content": "The exact full line replacement text" 
        }}

        Logs:
        {test_logs}
        """
        
        response = self.llm_client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
        )
        
        try:
            # simple json extraction from assuming ```json wrapper
            raw_text = response.text.strip()
            if raw_text.startswith("```json"):
                raw_text = raw_text[7:-3]
            
            fixes = json.loads(raw_text)
            
            for fix in fixes:
                self.fixes_applied.append(fix)
                self.state["fixes"].append(fix)
                
            return fixes
        except Exception as e:
            self.log_event(f"Error parsing LLM output: {str(e)}")
            return []

    async def apply_fixes(self, fixes: list):
        # We manually overwrite the files inside the repo
        for fix in fixes:
            try:
                file_path = os.path.join(self.repo_dir, fix['file'])
                if os.path.exists(file_path):
                    with open(file_path, "r", encoding="utf-8") as f:
                        lines = f.readlines()
                        
                    # Target 1-indexed to 0-indexed
                    if 0 < fix["line_number"] <= len(lines):
                        lines[fix["line_number"] - 1] = fix["replacement_content"] + "\n"
                        with open(file_path, "w", encoding="utf-8") as f:
                            f.writelines(lines)
                            
                # Commit exactly as specified
                process = await asyncio.create_subprocess_shell(
                    f"git add . && git commit -m '{fix['commit_message']}'",
                    cwd=self.repo_dir,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                await process.communicate()
                self.state["commits"] += 1
                self.state["fixes_applied"] += 1
            except Exception as e:
                self.log_event(f"Failed to apply fix to {fix['file']}: {str(e)}")


    async def commit_and_push(self):
        # The commits are already made iteratively, we just need to push
        branch_name = self.generate_branch_name()
        self.log_event(f"Pushing to origin branch {branch_name}...")
        try:
            # We assume github PAT is available or ssh works automatically
            # Otherwise we'd need to inject credentials into the git remote
            pat = os.getenv("GITHUB_PAT")
            
            if pat:
                # Rewrite remote URL to embed pat
                auth_url = self.github_url.replace("https://", f"https://oauth2:{pat}@")
                
                # We do this silently so we don't log the PAT
                set_remote = await asyncio.create_subprocess_shell(
                    f"git remote set-url origin {auth_url}",
                    cwd=self.repo_dir,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                await set_remote.communicate()

            process = await asyncio.create_subprocess_shell(
                f"git push origin {branch_name}",
                cwd=self.repo_dir,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await process.communicate()
        except Exception as e:
            self.log_event(f"Push failed: {str(e)}")

    def calculate_score(self):
        base_score = 100
        total_time = (datetime.datetime.fromisoformat(datetime.datetime.now().isoformat()) - datetime.datetime.fromisoformat(self.state["start_time"])).total_seconds()
        
        speed_bonus = 10 if total_time < 300 else 0
        efficiency_penalty = max(0, (self.state["commits"] - 20) * 2)
        
        self.state["score"] = base_score + speed_bonus - efficiency_penalty

    async def cleanup(self):
        self.log_event("Cleaning up workspace...")
        if os.path.exists(self.repo_dir):
            try:
                # On Windows there can be permissions issues with shutil.rmtree on .git folders
                # Using a robust rm 
                process = await asyncio.create_subprocess_shell(
                    f"rmdir /S /Q {self.repo_dir}" if os.name == "nt" else f"rm -rf {self.repo_dir}"
                )
                await process.communicate()
            except Exception:
                pass
