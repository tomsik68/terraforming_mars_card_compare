import asyncio
import json
from bs4 import BeautifulSoup, Tag
from playwright.async_api import async_playwright

# 1. Constants
URL = "https://terraforming-mars.herokuapp.com/cards"

# 2. Helper Functions
def get_text(element: Tag, selector: str) -> str | None:
    el = element.select_one(selector)
    return el.get_text(strip=True) if el else None

def get_specific_class(element: Tag, selector: str, exclude_list: list[str]) -> str | None:
    el = element.select_one(selector)
    if not el:
        return None
    return next((c for c in el.get("class", []) if c not in exclude_list), None)

def get_tags(element: Tag, selector: str, exclude_class: str) -> list[str]:
    tags = element.select(selector)
    return [c for tag in tags for c in tag.get("class", []) if c != exclude_class]

# 3. Scraper Logic
async def fetch_html(url: str) -> str:
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        print(f"Scraping {url}...")
        await page.goto(url)
        await page.wait_for_selector("text=Project Cards")
        
        html = await page.content()
        await browser.close()
        return html

def parse_cards(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    card_boxes = soup.select("div.cardbox")
    data_list = []

    for card in card_boxes:
        data_list.append({
            "card_cost": get_text(card, ".card-cost"),
            "card_title": get_text(card, "div.card-title > div.card-title, div.card-title"),
            # Basic cleanup on tags so they aren't just "tag-earth"
            "card_tags": [t.replace("tag-", "") for t in get_tags(card, ".card-tags .card-tag", "card-tag")],
            "expansion": get_specific_class(card, ".project-icon", ["project-icon"]),
            "card_vp": get_text(card, ".card-points")
        })
    
    return data_list

# 4. Main Execution
async def main():
    html_content = await fetch_html(URL)
    data = parse_cards(html_content)
    
    if not data:
        print("No cards found.")
        return

    # Save to native JSON
    with open("cards_data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"Successfully saved {len(data)} cards to cards_data.json")

if __name__ == "__main__":
    asyncio.run(main())