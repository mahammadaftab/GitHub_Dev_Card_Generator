import os
import httpx
import json
import google.generativeai as genai
from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

# Configure Gemini
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
model = genai.GenerativeModel("gemini-1.5-flash") # Using 1.5 flash for stability and quota reliability

# Create an MCP server
mcp = FastMCP("GitHubDevCard")

@mcp.tool()
async def scrape_github(username: str) -> dict:
    """Calls the GitHub REST API to fetch user profile and repo data."""
    headers = {}
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"token {token}"
        
    async with httpx.AsyncClient(headers=headers) as client:
        # User Profile
        user_resp = await client.get(f"https://api.github.com/users/{username}")
        user_resp.raise_for_status()
        u = user_resp.json()

        # Repos
        repos_resp = await client.get(f"https://api.github.com/users/{username}/repos?sort=updated&per_page=30")
        repos_resp.raise_for_status()
        repos = repos_resp.json()

        # Sort and filter repos
        top_repos = sorted(repos, key=lambda x: x.get('stargazers_count', 0), reverse=True)[:6]
        
        repo_data = []
        languages = {}
        for r in top_repos:
            repo_data.append({
                "name": r["name"],
                "stars": r["stargazers_count"],
                "language": r["language"],
                "description": r["description"]
            })
            lang = r["language"]
            if lang:
                languages[lang] = languages.get(lang, 0) + 1

        return {
            "name": u.get("name") or u.get("login"),
            "avatar_url": u.get("avatar_url"),
            "bio": u.get("bio"),
            "location": u.get("location"),
            "public_repos": u.get("public_repos"),
            "followers": u.get("followers"),
            "top_repos": repo_data,
            "languages": languages
        }

@mcp.tool()
async def analyze_profile(github_data: dict) -> dict:
    """Calls Gemini to analyze the profile and return developer vibe and theme."""
    prompt = f"""
    Analyze this GitHub profile data and return a JSON object.
    
    Data: {json.dumps(github_data)}
    
    Return exactly this JSON format:
    {{
      "developer_vibe": "one sentence personality description",
      "top_skills": ["skill1", "skill2", "skill3"],
      "fun_fact": "something clever inferred from their repos",
      "card_theme": "hacker" | "builder" | "researcher" | "designer" | "open-source-hero"
    }}
    """
    response = model.generate_content(prompt, generation_config={"response_mime_type": "application/json"})
    return json.loads(response.text)

@mcp.tool()
async def generate_card_html(username: str, github_data: dict, analysis: dict) -> str:
    """Generates a self-contained HTML string for a beautiful dev card."""
    theme = analysis.get("card_theme", "builder")
    
    themes = {
        "hacker": "background: #0d1117; color: #58a6ff; border: 1px solid #30363d;",
        "builder": "background: #f6f8fa; color: #24292f; border: 1px solid #d0d7de;",
        "researcher": "background: #ffffff; color: #1a7f37; border: 1px solid #bef5cb;",
        "designer": "background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%); color: #6e7781;",
        "open-source-hero": "background: #fff8f2; color: #9a6700; border: 1px solid #ffe1b4;"
    }
    
    style = themes.get(theme, themes["builder"])
    skills_html = "".join([f"<span style='background: rgba(0,0,0,0.1); padding: 2px 8px; border-radius: 12px; margin: 2px; font-size: 0.8rem;'>{s}</span>" for s in analysis["top_skills"]])
    
    repos_html = "".join([
        f"<div style='margin-bottom: 8px;'><strong>{r['name']}</strong> ⭐{r['stars']}<br/><small>{r['description'] or ''}</small></div>"
        for r in github_data["top_repos"][:3]
    ])

    html = f"""
    <div style='width: 400px; padding: 20px; border-radius: 10px; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; {style}'>
        <div style='display: flex; align-items: center; margin-bottom: 15px;'>
            <img src='{github_data["avatar_url"]}' style='width: 60px; height: 60px; border-radius: 50%; margin-right: 15px;' />
            <div>
                <h2 style='margin: 0;'>{github_data["name"]}</h2>
                <p style='margin: 0; font-style: italic; opacity: 0.8;'>@{username}</p>
            </div>
        </div>
        <p><strong>Vibe:</strong> {analysis["developer_vibe"]}</p>
        <div style='margin-bottom: 15px;'>{skills_html}</div>
        <div style='display: flex; gap: 20px; margin-bottom: 15px; font-size: 0.9rem;'>
            <span>📦 {github_data["public_repos"]} Repos</span>
            <span>👥 {github_data["followers"]} Followers</span>
        </div>
        <div style='border-top: 1px solid rgba(0,0,0,0.1); padding-top: 10px;'>
            <h4 style='margin-top: 0;'>Top Projects</h4>
            {repos_html}
        </div>
        <p style='font-size: 0.8rem; opacity: 0.7; margin-top: 15px;'>💡 {analysis["fun_fact"]}</p>
    </div>
    """
    return html

@mcp.tool()
async def save_card(username: str, html: str) -> str:
    """Saves the HTML to static/cards/{username}.html and returns the relative URL path."""
    static_dir = Path(__file__).parent / "static" / "cards"
    static_dir.mkdir(parents=True, exist_ok=True)
    
    file_path = static_dir / f"{username}.html"
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html)
    
    return f"/static/cards/{username}.html"

if __name__ == "__main__":
    mcp.run()
