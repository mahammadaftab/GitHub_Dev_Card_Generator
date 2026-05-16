# GitHub Dev Card Generator - Project Documentation

A professional, high-end tool that generates unique, themed developer cards based on GitHub profile intelligence.

## 🚀 Live Deployment
- **Frontend:** [https://github-card-frontend-700449015209.us-central1.run.app](https://github-card-frontend-700449015209.us-central1.run.app)
- **Backend:** [https://github-card-backend-700449015209.us-central1.run.app](https://github-card-backend-700449015209.us-central1.run.app)

## 🛠️ Technical Stack
- **Orchestration:** Advanced sequential tool execution (Scrape ➔ Analyze ➔ Generate ➔ Save).
- **LLM:** Gemini 2.0 Flash / Gemini 1.5 Flash (with intelligent heuristic fallback).
- **Backend:** FastAPI (Python 3.12) deployed on Google Cloud Run.
- **Frontend:** Premium Single Page UI (HTML5/CSS3/JS) with Glassmorphism and "Antigravity" aesthetics.
- **Infrastructure:** Google Cloud Run (Containerized via Docker), `uv` for dependency management.

## ✨ Features Implemented
1.  **Premium UI/UX:** A high-end interface featuring animated background blobs, shimmering loading states, and glassmorphism effects.
2.  **Intelligent Analysis:** Deep profile analysis determining "Developer Vibe," top skills, and custom themes (Hacker, Builder, Researcher, etc.).
3.  **Authenticated Scraping:** Integration with GitHub REST API using secure tokens for high-rate limit profile data retrieval.
4.  **Unique Card Design:** Professionally aligned HTML cards with custom gradients, "PRO" badges, and structured repository grids.
5.  **Robust Fallback System:** A permanent heuristic analyzer that takes over if Gemini API quotas are reached, ensuring 100% uptime.
6.  **Cloud-Native Persistence:** Specialized handling of the Cloud Run ephemeral filesystem using `/tmp` storage for real-time card serving.
7.  **Dynamic Configuration:** Dockerized environment substitution for seamless backend-frontend communication.

## 🧠 Problem Solving & Debugging
- **Filesystem Fix:** Resolved 500 errors by moving card storage from static directories to `/tmp/cards` to comply with Cloud Run's read-only environment.
- **Quota Resilience:** Solved persistent "429 Quota Exceeded" errors by implementing a Python-based heuristic fallback that mirrors LLM logic.
- **Model Discovery:** Diagnosed 404 errors by scanning the Model Service to identify that `gemini-2.0-flash-lite` was the optimal available model for the current API key.
- **Port Alignment:** Fixed frontend deployment failures by explicitly mapping container ports to Google Cloud expectations (Port 80 for Nginx).
- **Link Correction:** Synchronized the "View Live" functionality to point to the dynamic Cloud Run backend instead of localhost.

## 📁 Project Structure
```text
GitHub_Dev_Card_Generator/
├── backend/
│   ├── main.py          # FastAPI Orchestrator
│   ├── mcp_server.py    # Core Tools (Scrape/Analyze/Generate)
│   ├── Dockerfile       # Python 3.12 + uv
│   └── requirements.txt
├── frontend/
│   ├── index.html       # Premium UI
│   └── Dockerfile       # Nginx + envsubst
├── docker-compose.yml   # Local Orchestration
└── GEMINI.md            # This Document
```
