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
model = genai.GenerativeModel("gemini-2.0-flash-lite") # Using 2.0-flash-lite which is likely the free tier stable model in 2026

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
    """Calls Gemini to analyze the profile with a permanent Python fallback if API fails."""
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
    
    try:
        # Try Gemini first (using the stable flash-latest alias)
        model_name = "gemini-1.5-flash" # Standard stable name
        model = genai.GenerativeModel(model_name)
        response = model.generate_content(prompt, generation_config={"response_mime_type": "application/json"})
        return json.loads(response.text)
    except Exception as e:
        print(f"Gemini API failed or quota exceeded: {e}. Using professional fallback analyzer.")
        
        # PERMANENT FALLBACK: Heuristic Analysis
        # Determine theme based on languages
        langs = github_data.get("languages", {})
        top_lang = max(langs, key=langs.get) if langs else "Python"
        
        # Simple theme logic
        if any(l in ["C", "C++", "Rust", "Go"] for l in langs):
            theme = "hacker"
        elif any(l in ["TypeScript", "JavaScript", "HTML", "CSS"] for l in langs):
            theme = "builder"
        elif any(l in ["Python", "R", "Julia"] for l in langs):
            theme = "researcher"
        else:
            theme = "open-source-hero"
            
        # Extract skills
        skills = list(langs.keys())[:3]
        if len(skills) < 3:
            skills += ["GitHub", "Git", "Open Source"][:3-len(skills)]
            
        # Generate vibe
        bio = github_data.get("bio") or "A passionate developer contributing to the ecosystem."
        vibe = f"A dedicated {top_lang} developer focused on building impactful solutions."
        
        return {
            "developer_vibe": vibe,
            "top_skills": skills,
            "fun_fact": f"Maintains {github_data.get('public_repos', 0)} repositories and has a strong presence in the {top_lang} community.",
            "card_theme": theme
        }

@mcp.tool()
async def generate_card_html(username: str, github_data: dict, analysis: dict) -> str:
    """Generates a high-end, professional, and visually unique HTML dev card."""
    theme_key = analysis.get("card_theme", "builder")
    
    # Premium Color Palettes
    themes = {
        "hacker": {
            "bg": "linear-gradient(135deg, #0f172a 0%, #1e293b 100%)",
            "accent": "#38bdf8",
            "text": "#f1f5f9",
            "border": "rgba(56, 189, 248, 0.2)",
            "glass": "rgba(15, 23, 42, 0.8)"
        },
        "builder": {
            "bg": "linear-gradient(135deg, #064e3b 0%, #065f46 100%)",
            "accent": "#34d399",
            "text": "#ecfdf5",
            "border": "rgba(52, 211, 153, 0.2)",
            "glass": "rgba(6, 78, 59, 0.8)"
        },
        "researcher": {
            "bg": "linear-gradient(135deg, #312e81 0%, #3730a3 100%)",
            "accent": "#818cf8",
            "text": "#eef2ff",
            "border": "rgba(129, 140, 248, 0.2)",
            "glass": "rgba(49, 46, 129, 0.8)"
        },
        "designer": {
            "bg": "linear-gradient(135deg, #701a75 0%, #86198f 100%)",
            "accent": "#f5d0fe",
            "text": "#fdf4ff",
            "border": "rgba(245, 208, 254, 0.2)",
            "glass": "rgba(112, 26, 117, 0.8)"
        },
        "open-source-hero": {
            "bg": "linear-gradient(135deg, #7c2d12 0%, #9a3412 100%)",
            "accent": "#fb923c",
            "text": "#fff7ed",
            "border": "rgba(251, 146, 60, 0.2)",
            "glass": "rgba(124, 45, 18, 0.8)"
        }
    }
    
    t = themes.get(theme_key, themes["builder"])
    
    # Modern Skill Badges
    skills_html = "".join([
        f"<span style='background: rgba(255,255,255,0.1); border: 1px solid {t['border']}; padding: 4px 12px; border-radius: 20px; margin: 4px; font-size: 0.75rem; font-weight: 600; color: {t['accent']}; display: inline-block;'>{s}</span>" 
        for s in analysis.get("top_skills", [])
    ])
    
    # Refined Repo List
    repos_html = "".join([
        f"""
        <div style='background: rgba(255,255,255,0.03); border: 1px solid {t['border']}; padding: 12px; border-radius: 12px; margin-bottom: 10px;'>
            <div style='display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;'>
                <span style='font-weight: 700; color: {t['accent']}; font-size: 0.9rem;'>{r['name']}</span>
                <span style='font-size: 0.8rem; opacity: 0.8;'>⭐ {r['stars']}</span>
            </div>
            <div style='font-size: 0.75rem; opacity: 0.7; line-height: 1.4; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;'>
                {r['description'] or 'No description provided.'}
            </div>
        </div>
        """
        for r in github_data.get("top_repos", [])[:3]
    ])

    html = f"""
    <div style='width: 420px; background: {t['bg']}; color: {t['text']}; padding: 4px; border-radius: 24px; font-family: "Inter", -apple-system, sans-serif; box-shadow: 0 20px 40px rgba(0,0,0,0.4);'>
        <div style='background: {t['glass']}; backdrop-filter: blur(10px); border-radius: 20px; padding: 24px; position: relative; overflow: hidden;'>
            
            <!-- Glow Effect -->
            <div style='position: absolute; top: -50px; right: -50px; width: 150px; height: 150px; background: {t['accent']}; filter: blur(70px); opacity: 0.2; z-index: 0;'></div>

            <div style='position: relative; z-index: 1;'>
                <!-- Header -->
                <div style='display: flex; align-items: center; margin-bottom: 20px;'>
                    <div style='position: relative;'>
                        <img src='{github_data["avatar_url"]}' style='width: 70px; height: 70px; border-radius: 20px; border: 2px solid {t['accent']}; object-fit: cover;' />
                        <div style='position: absolute; bottom: -5px; right: -5px; background: {t['accent']}; color: {t['bg']}; font-size: 0.6rem; font-weight: 800; padding: 2px 6px; border-radius: 8px; text-transform: uppercase;'>PRO</div>
                    </div>
                    <div style='margin-left: 18px;'>
                        <h2 style='margin: 0; font-size: 1.4rem; font-weight: 800; letter-spacing: -0.5px;'>{github_data["name"]}</h2>
                        <p style='margin: 0; font-size: 0.85rem; opacity: 0.7; font-weight: 500;'>@{username}</p>
                    </div>
                </div>

                <!-- Vibe Section -->
                <div style='margin-bottom: 20px;'>
                    <p style='margin: 0; font-size: 0.95rem; line-height: 1.5; font-weight: 500;'>{analysis["developer_vibe"]}</p>
                </div>

                <!-- Skills -->
                <div style='margin-bottom: 24px; display: flex; flex-wrap: wrap; margin-left: -4px;'>
                    {skills_html}
                </div>

                <!-- Stats Grid -->
                <div style='display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 24px;'>
                    <div style='background: rgba(255,255,255,0.05); padding: 12px; border-radius: 14px; text-align: center;'>
                        <div style='font-size: 1.1rem; font-weight: 800; color: {t['accent']};'>{github_data["public_repos"]}</div>
                        <div style='font-size: 0.65rem; text-transform: uppercase; font-weight: 700; opacity: 0.6;'>Repositories</div>
                    </div>
                    <div style='background: rgba(255,255,255,0.05); padding: 12px; border-radius: 14px; text-align: center;'>
                        <div style='font-size: 1.1rem; font-weight: 800; color: {t['accent']};'>{github_data["followers"]}</div>
                        <div style='font-size: 0.65rem; text-transform: uppercase; font-weight: 700; opacity: 0.6;'>Followers</div>
                    </div>
                </div>

                <!-- Top Projects -->
                <div>
                    <h3 style='margin: 0 0 12px 0; font-size: 0.85rem; text-transform: uppercase; font-weight: 800; color: {t['accent']}; letter-spacing: 1px;'>Featured Projects</h3>
                    {repos_html}
                </div>

                <!-- Footer Fun Fact -->
                <div style='margin-top: 20px; padding-top: 15px; border-top: 1px solid rgba(255,255,255,0.1); display: flex; align-items: flex-start;'>
                    <span style='font-size: 1.2rem; margin-right: 10px;'>💡</span>
                    <p style='margin: 0; font-size: 0.75rem; opacity: 0.8; line-height: 1.4; font-style: italic;'>{analysis["fun_fact"]}</p>
                </div>
            </div>
        </div>
    </div>
    """
    return html

@mcp.tool()
async def save_card(username: str, html: str) -> str:
    """Saves the HTML to a writable directory and returns the relative URL path."""
    # Use /tmp for Cloud Run compatibility, fallback to local static dir
    if os.name == 'posix': # Likely Cloud Run (Linux)
        static_dir = Path("/tmp/cards")
    else:
        static_dir = Path(__file__).parent / "static" / "cards"
        
    static_dir.mkdir(parents=True, exist_ok=True)
    
    file_path = static_dir / f"{username}.html"
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html)
    
    return f"/card/{username}"

if __name__ == "__main__":
    mcp.run()
