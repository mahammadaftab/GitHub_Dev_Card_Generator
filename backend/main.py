import os
import json
import traceback
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from pathlib import Path
from dotenv import load_dotenv

# Import our MCP tools directly for the simplified agent logic
from mcp_server import scrape_github, analyze_profile, generate_card_html, save_card

load_dotenv()

app = FastAPI(title="GitHub Dev Card Generator API")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class GenerateRequest(BaseModel):
    username: str

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.post("/generate")
async def generate_card(request: GenerateRequest):
    """Orchestrates the card generation sequence: scrape -> analyze -> generate -> save."""
    username = request.username
    if not username:
        raise HTTPException(status_code=400, detail="Username is required")

    try:
        print(f"Starting generation for: {username}")
        
        # 1. Scrape GitHub
        try:
            github_data = await scrape_github(username)
        except Exception as e:
            return {"username": username, "error": f"Failed to scrape GitHub: {str(e)}"}

        # 2. Analyze Profile with Gemini
        try:
            analysis = await analyze_profile(github_data)
        except Exception as e:
            return {"username": username, "error": f"Failed to analyze profile: {str(e)}"}

        # 3. Generate HTML
        try:
            html_content = await generate_card_html(username, github_data, analysis)
        except Exception as e:
            return {"username": username, "error": f"Failed to generate card HTML: {str(e)}"}

        # 4. Save Card
        try:
            card_url = await save_card(username, html_content)
        except Exception as e:
            return {"username": username, "error": f"Failed to save card: {str(e)}"}

        return {
            "username": username,
            "card_url": card_url,
            "html": html_content,
            "status": "success"
        }

    except Exception as e:
        print(f"General Error: {e}")
        return {
            "username": username,
            "error": f"Internal Server Error: {str(e)}",
            "traceback": traceback.format_exc()
        }

@app.get("/card/{username}", response_class=HTMLResponse)
async def serve_card(username: str):
    """Serves the saved HTML card."""
    if os.name == 'posix':
        card_path = Path("/tmp/cards") / f"{username}.html"
    else:
        card_path = Path(__file__).parent / "static" / "cards" / f"{username}.html"

    if not card_path.exists():
        raise HTTPException(status_code=404, detail="Card not found")
    
    with open(card_path, "r", encoding="utf-8") as f:
        return f.read()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
