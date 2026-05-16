import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
from pathlib import Path
from dotenv import load_dotenv

from google.adk import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.memory import InMemoryMemoryService
from agent import github_card_agent

load_dotenv()

app = FastAPI(title="GitHub Dev Card Generator API")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Services
session_service = InMemorySessionService()
memory_service = InMemoryMemoryService()

# Create Runner
runner = Runner(
    app_name="github_card_app",
    agent=github_card_agent,
    session_service=session_service,
    memory_service=memory_service
)

class GenerateRequest(BaseModel):
    username: str

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.post("/generate")
async def generate_card(request: GenerateRequest):
    """Triggers the agent to generate a dev card for the given username."""
    username = request.username
    if not username:
        raise HTTPException(status_code=400, detail="Username is required")

    try:
        # Define a session ID based on username
        session_id = f"session_{username}"
        
        # Run the agent
        # The agent is instructed to follow the sequence: scrape -> analyze -> generate -> save
        response = await runner.run(
            input=f"Generate a dev card for {username}",
            session_id=session_id
        )

        # The agent's final response should contain the results or confirmation
        # Since the agent saves the card, we can look for it in the static directory
        card_path = Path(__file__).parent / "static" / "cards" / f"{username}.html"
        
        if card_path.exists():
            with open(card_path, "r", encoding="utf-8") as f:
                html_content = f.read()
            return {
                "username": username,
                "card_url": f"/card/{username}",
                "html": html_content,
                "agent_response": response.text
            }
        else:
            return {
                "username": username,
                "error": "Card generation failed or was incomplete.",
                "agent_response": response.text
            }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/card/{username}", response_class=HTMLResponse)
async def serve_card(username: str):
    """Serves the saved HTML card."""
    card_path = Path(__file__).parent / "static" / "cards" / f"{username}.html"
    if not card_path.exists():
        raise HTTPException(status_code=404, detail="Card not found")
    
    with open(card_path, "r", encoding="utf-8") as f:
        return f.read()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
