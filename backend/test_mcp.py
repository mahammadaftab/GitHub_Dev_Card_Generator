import asyncio
import os
import json
from mcp_server import scrape_github, analyze_profile, generate_card_html, save_card

async def test_end_to_end():
    username = "torvalds"
    print(f"--- Testing end-to-end for user: {username} ---")

    # 1. Scrape GitHub
    print("\n1. Calling scrape_github...")
    try:
        github_data = await scrape_github(username)
        print("Success: Scraped GitHub data.")
        # print(json.dumps(github_data, indent=2))
    except Exception as e:
        print(f"FAILED: scrape_github failed with error: {e}")
        return

    # 2. Analyze Profile
    print("\n2. Calling analyze_profile...")
    if not os.getenv("GOOGLE_API_KEY"):
        print("FAILED: GOOGLE_API_KEY is not set. Skipping analyze_profile.")
        # We can't proceed without the analysis for the next steps
        return
    
    try:
        analysis = await analyze_profile(github_data)
        print("Success: Analyzed profile.")
        print(f"Analysis: {json.dumps(analysis, indent=2)}")
    except Exception as e:
        print(f"FAILED: analyze_profile failed with error: {e}")
        return

    # 3. Generate HTML Card
    print("\n3. Calling generate_card_html...")
    try:
        html_card = await generate_card_html(username, github_data, analysis)
        print("Success: Generated HTML card.")
    except Exception as e:
        print(f"FAILED: generate_card_html failed with error: {e}")
        return

    # 4. Save Card
    print("\n4. Calling save_card...")
    try:
        card_url = await save_card(username, html_card)
        print(f"Success: Saved card to {card_url}")
    except Exception as e:
        print(f"FAILED: save_card failed with error: {e}")
        return

    # Final output requested by user
    print("\n--- Final Results ---")
    print(f"Card Theme: {analysis.get('card_theme')}")
    print(f"Developer Vibe: {analysis.get('developer_vibe')}")

if __name__ == "__main__":
    asyncio.run(test_end_to_end())
